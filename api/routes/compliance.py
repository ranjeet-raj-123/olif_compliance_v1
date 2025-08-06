"""
API routes for compliance checklist generation and management.
"""
import io
import logging
import os
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from models.compliance import (
    GenerateRequest, GenerateResponse, UpdateItemRequest, UpdateItemResponse,
    ExportRequest, ExportResponse, ComplianceChecklist, SimplifiedGenerateRequest
)
from services.bedrock_service import BedrockService
from services.enhanced_response_parser import EnhancedComplianceResponseParser
from services.session_manager import SessionManager
from services.pdf_export import PDFExportService
from services.product_extractor import ProductDetailsExtractor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/compliance", tags=["compliance"])

# Global instances (in production, consider dependency injection)
session_manager = SessionManager()
response_parser = EnhancedComplianceResponseParser()
pdf_export_service = PDFExportService()
product_extractor = ProductDetailsExtractor()


def get_bedrock_service() -> BedrockService:
    """Dependency to get Bedrock service instance."""
    aws_access_key_id = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret_access_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    aws_region = os.getenv("AWS_REGION", "us-east-1")
    
    if not aws_access_key_id or not aws_secret_access_key:
        raise HTTPException(
            status_code=500,
            detail="AWS credentials not configured. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables."
        )
    
    try:
        return BedrockService(
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region=aws_region
        )
    except Exception as e:
        logger.error(f"Failed to initialize Bedrock service: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initialize AWS Bedrock service: {str(e)}"
        )


@router.post("/generate", response_model=GenerateResponse)
async def generate_compliance_checklist(
    request: GenerateRequest,
    bedrock_service: BedrockService = Depends(get_bedrock_service)
) -> GenerateResponse:
    """
    Generate a comprehensive FSANZ compliance checklist for a food product.
    
    Args:
        request: Product details for compliance analysis
        bedrock_service: AWS Bedrock service instance
        
    Returns:
        GenerateResponse with the generated compliance checklist
    """
    try:
        logger.info(f"Generating compliance checklist for product: {request.product_details.product_name}")
        
        # Generate compliance checklist using Bedrock Claude 4
        bedrock_response = await bedrock_service.generate_compliance_checklist(request.product_details)
        
        if not bedrock_response["success"]:
            logger.error(f"Bedrock generation failed: {bedrock_response.get('error', 'Unknown error')}")
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to generate compliance checklist",
                error_details=bedrock_response.get("error", "Unknown error")
            )
        
        # Save response for debugging
        try:
            with open('bedrock_raw_response.txt', 'w') as f:
                f.write(bedrock_response["content"])
            logger.info("💾 Saved raw Bedrock response for debugging")
        except Exception as e:
            logger.warning(f"Could not save raw response: {e}")
        
        # Parse the AI response into structured data
        try:
            logger.info(f"📄 Starting to parse response of {len(bedrock_response['content'])} characters")
            checklist = response_parser.parse_compliance_response(
                response_content=bedrock_response["content"],
                product_name=request.product_details.product_name
            )
        except ValueError as e:
            logger.error(f"Failed to parse AI response: {str(e)}")
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to parse compliance checklist",
                error_details=f"Response parsing error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Unexpected parsing error: {str(e)}")
            import traceback
            traceback.print_exc()
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to parse compliance checklist",
                error_details=f"Unexpected parsing error: {str(e)}"
            )
        
        # Store the checklist in session manager (validation is done internally by enhanced parser)
        session_manager.store_checklist(checklist.session_id, checklist)
        
        logger.info(f"Successfully generated checklist with {len(checklist.sections)} sections and {sum(len(s.items) for s in checklist.sections)} items")
        
        return GenerateResponse(
            success=True,
            session_id=checklist.session_id,
            checklist=checklist,
            message=f"Successfully generated compliance checklist with {sum(len(s.items) for s in checklist.sections)} requirements"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in generate_compliance_checklist: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@router.post("/generate-simple", response_model=GenerateResponse)
async def generate_simple_compliance_checklist(
    request: SimplifiedGenerateRequest,
    bedrock_service: BedrockService = Depends(get_bedrock_service)
) -> GenerateResponse:
    """
    Generate a comprehensive FSANZ compliance checklist from simplified product description.
    
    Args:
        request: Simplified product description for compliance analysis
        bedrock_service: AWS Bedrock service instance
        
    Returns:
        GenerateResponse with the generated compliance checklist
    """
    print("========================")
    try:
        logger.info(f"Generating compliance checklist from simplified description: {request.product_description[:100]}...")
        
        # Extract structured product details from description
        try:
            extraction_result = product_extractor.extract_from_description(request.product_description)
            logger.info(f"Extracted product details with confidence: {extraction_result.confidence_score}")
            
            if extraction_result.assumptions_made:
                logger.info(f"Assumptions made: {extraction_result.assumptions_made}")
            
            if extraction_result.missing_critical_info:
                logger.warning(f"Missing critical info: {extraction_result.missing_critical_info}")
                
        except Exception as e:
            logger.error(f"Product extraction failed: {str(e)}")
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to extract product details from description",
                error_details=f"Extraction error: {str(e)}"
            )
        
        # Generate compliance checklist using extracted details
        bedrock_response = await bedrock_service.generate_compliance_checklist(request.product_description)
        print(f"Bedrock response: {bedrock_response.get('content', '')}")  # Log first 100 chars for brevity
        if not bedrock_response["success"]:
            logger.error(f"Bedrock generation failed: {bedrock_response.get('error', 'Unknown error')}")
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to generate compliance checklist",
                error_details=bedrock_response.get("error", "Unknown error")
            )
        
        # Save response for debugging
        try:
            with open('bedrock_raw_response_simplified.txt', 'w', encoding='utf-8') as f:
                f.write(bedrock_response["content"])
            logger.info("💾 Saved raw Bedrock response for debugging (simplified input)")
        except Exception as e:
            logger.warning(f"Could not save raw response: {e}")

        
        # Parse the AI response into structured data
        try:
            logger.info(f"📄 Starting to parse response of {len(bedrock_response['content'])} characters")
            checklist = response_parser.parse_compliance_response(
                response_content=bedrock_response["content"],
                product_name=extraction_result.extracted_details.product_name
            )
        except ValueError as e:
            logger.error(f"Failed to parse AI response: {str(e)}")
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to parse compliance checklist",
                error_details=f"Response parsing error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Unexpected parsing error: {str(e)}")
            import traceback
            traceback.print_exc()
            return GenerateResponse(
                success=False,
                session_id="",
                message="Failed to parse compliance checklist",
                error_details=f"Unexpected parsing error: {str(e)}"
            )
        
        # Store the checklist in session manager
        session_manager.store_checklist(checklist.session_id, checklist)
        
        # Create success message with extraction info
        success_message = f"Successfully generated compliance checklist with {sum(len(s.items) for s in checklist.sections)} requirements"
        if extraction_result.assumptions_made:
            success_message += f" (made {len(extraction_result.assumptions_made)} assumptions)"
        
        logger.info(f"Successfully generated checklist from simplified input with {len(checklist.sections)} sections")
        
        return GenerateResponse(
            success=True,
            session_id=checklist.session_id,
            checklist=checklist,
            message=success_message
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in generate_simple_compliance_checklist: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@router.get("/checklist/{session_id}")
async def get_compliance_checklist(session_id: str) -> Dict[str, Any]:
    """
    Retrieve a previously generated compliance checklist.
    
    Args:
        session_id: Session ID of the checklist to retrieve
        
    Returns:
        Dict containing the compliance checklist data
    """
    try:
        checklist = session_manager.get_checklist(session_id)
        
        if not checklist:
            raise HTTPException(
                status_code=404,
                detail=f"Compliance checklist not found for session: {session_id}"
            )
        
        return {
            "success": True,
            "checklist": checklist.dict(),
            "message": "Checklist retrieved successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving checklist {session_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve checklist: {str(e)}"
        )


@router.put("/item/update", response_model=UpdateItemResponse)
async def update_compliance_item(request: UpdateItemRequest) -> UpdateItemResponse:
    """
    Update the completion status of a compliance item.
    
    Args:
        request: Update request with session ID, item ID, and new status
        
    Returns:
        UpdateItemResponse with updated section and overall completion
    """
    try:
        checklist = session_manager.get_checklist(request.session_id)
        
        if not checklist:
            raise HTTPException(
                status_code=404,
                detail=f"Compliance checklist not found for session: {request.session_id}"
            )
        
        # Find and update the item
        item_found = False
        updated_section = None
        
        for section in checklist.sections:
            for item in section.items:
                if item.id == request.item_id:
                    item.completed = request.completed
                    item_found = True
                    
                    # Recalculate section completion percentage
                    completed_count = sum(1 for i in section.items if i.completed)
                    section.completion_percentage = (completed_count / len(section.items)) * 100
                    updated_section = section
                    break
            if item_found:
                break
        
        if not item_found:
            raise HTTPException(
                status_code=404,
                detail=f"Compliance item not found: {request.item_id}"
            )
        
        # Recalculate overall completion percentage
        total_items = sum(len(section.items) for section in checklist.sections)
        completed_items = sum(
            sum(1 for item in section.items if item.completed) 
            for section in checklist.sections
        )
        checklist.overall_completion = (completed_items / total_items) * 100 if total_items > 0 else 0
        
        # Update the stored checklist
        session_manager.store_checklist(request.session_id, checklist)
        
        logger.info(f"Updated item {request.item_id} to completed={request.completed}")
        
        return UpdateItemResponse(
            success=True,
            updated_section=updated_section,
            overall_completion=checklist.overall_completion,
            message=f"Item {'completed' if request.completed else 'marked incomplete'} successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating compliance item: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update compliance item: {str(e)}"
        )


@router.get("/sessions")
async def list_active_sessions() -> Dict[str, Any]:
    """
    List all active compliance checklist sessions.
    
    Returns:
        Dict containing list of active sessions with basic info
    """
    try:
        sessions = session_manager.list_sessions()
        
        session_info = []
        for session_id, checklist in sessions.items():
            session_info.append({
                "session_id": session_id,
                "product_name": checklist.product_name,
                "generated_at": checklist.generated_at.isoformat(),
                "overall_completion": checklist.overall_completion,
                "total_items": sum(len(section.items) for section in checklist.sections)
            })
        
        return {
            "success": True,
            "sessions": session_info,
            "total_sessions": len(session_info)
        }
        
    except Exception as e:
        logger.error(f"Error listing sessions: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list sessions: {str(e)}"
        )


@router.delete("/session/{session_id}")
async def delete_compliance_session(session_id: str) -> Dict[str, Any]:
    """
    Delete a compliance checklist session.
    
    Args:
        session_id: Session ID to delete
        
    Returns:
        Dict with deletion confirmation
    """
    try:
        success = session_manager.delete_checklist(session_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Session not found: {session_id}"
            )
        
        return {
            "success": True,
            "message": f"Session {session_id} deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete session: {str(e)}"
        )


@router.post("/export", response_model=ExportResponse)
async def export_compliance_checklist(request: ExportRequest) -> ExportResponse:
    """
    Export compliance checklist to PDF format.
    
    Args:
        request: Export request with session ID and format
        
    Returns:
        ExportResponse with download information
    """
    try:
        # Get the checklist
        checklist = session_manager.get_checklist(request.session_id)
        
        if not checklist:
            raise HTTPException(
                status_code=404,
                detail=f"Compliance checklist not found for session: {request.session_id}"
            )
        
        if request.format.lower() != "pdf":
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported export format: {request.format}. Only 'pdf' is currently supported."
            )
        
        # Generate PDF
        try:
            pdf_buffer = pdf_export_service.export_checklist_to_pdf(checklist)
            filename = pdf_export_service.get_filename(checklist)
            
            logger.info(f"Successfully generated PDF export for session: {request.session_id}")
            
            return ExportResponse(
                success=True,
                download_url=f"/api/compliance/download/{request.session_id}",
                filename=filename,
                message="PDF export generated successfully"
            )
            
        except Exception as e:
            logger.error(f"PDF generation failed: {str(e)}")
            return ExportResponse(
                success=False,
                message=f"PDF generation failed: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Export failed: {str(e)}"
        )


@router.get("/download/{session_id}")
async def download_compliance_pdf(session_id: str):
    """
    Download PDF export of compliance checklist.
    
    Args:
        session_id: Session ID of the checklist to download
        
    Returns:
        StreamingResponse with PDF file
    """
    try:
        # Get the checklist
        checklist = session_manager.get_checklist(session_id)
        
        if not checklist:
            raise HTTPException(
                status_code=404,
                detail=f"Compliance checklist not found for session: {session_id}"
            )
        
        # Generate PDF
        pdf_buffer = pdf_export_service.export_checklist_to_pdf(checklist)
        filename = pdf_export_service.get_filename(checklist)
        
        # Return as streaming response
        return StreamingResponse(
            io.BytesIO(pdf_buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Download error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Download failed: {str(e)}"
        )


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint for the compliance API.
    
    Returns:
        Dict with health status and service information
    """
    try:
        # Test Bedrock connection if credentials are available
        bedrock_status = "not_configured"
        if os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY"):
            try:
                bedrock_service = get_bedrock_service()
                connection_test = bedrock_service.test_connection()
                bedrock_status = "healthy" if connection_test["success"] else "unhealthy"
            except Exception:
                bedrock_status = "unhealthy"
        
        return {
            "status": "healthy",
            "service": "compliance-api",
            "bedrock_status": bedrock_status,
            "active_sessions": len(session_manager.list_sessions()),
            "parser_sections": len(response_parser.config.section_config.expected_sections)
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }