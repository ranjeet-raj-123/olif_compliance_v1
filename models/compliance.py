"""
Pydantic models for compliance data structures.
"""
from datetime import datetime
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field, validator


class ProductDetails(BaseModel):
    """Model for product details input from user."""
    product_name: str = Field(..., min_length=1, max_length=200, description="Name of the food product")
    product_category: str = Field(..., min_length=1, max_length=100, description="Category (e.g., beverage, dairy, meat)")
    ingredients: List[str] = Field(..., min_items=1, description="List of ingredients in descending order by weight")
    intended_use: str = Field(..., min_length=1, max_length=500, description="How the product will be used/consumed")
    target_market: str = Field(..., min_length=1, max_length=200, description="Target consumer market")
    manufacturing_process: str = Field(..., min_length=1, max_length=1000, description="Brief description of manufacturing process")
    packaging_type: str = Field(..., min_length=1, max_length=200, description="Type of packaging (e.g., glass bottle, plastic container)")
    shelf_life: str = Field(..., min_length=1, max_length=100, description="Expected shelf life")
    storage_conditions: str = Field(..., min_length=1, max_length=200, description="Required storage conditions")
    additional_notes: Optional[str] = Field(None, max_length=1000, description="Any additional relevant information")
    
    # New fields for simplified input support
    source_description: Optional[str] = Field(None, description="Original simplified description if extracted")
    extraction_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score for extracted data")
    auto_generated_fields: Optional[List[str]] = Field(None, description="Fields that were auto-generated from description")

    @validator('ingredients')
    def validate_ingredients(cls, v):
        if not v or len(v) == 0:
            raise ValueError('At least one ingredient must be provided')
        # Remove empty strings and strip whitespace
        cleaned = [ingredient.strip() for ingredient in v if ingredient.strip()]
        if not cleaned:
            raise ValueError('At least one non-empty ingredient must be provided')
        return cleaned

    @validator('product_name', 'product_category', 'intended_use', 'target_market', 
              'manufacturing_process', 'packaging_type', 'shelf_life', 'storage_conditions')
    def validate_non_empty_strings(cls, v):
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()


from enum import Enum

class PriorityLevel(str, Enum):
    """Priority levels for compliance items."""
    CRITICAL = "critical"      # Red - Immediate attention required
    IMPORTANT = "important"    # Amber - High priority with deadlines
    STANDARD = "standard"      # Gray - Regular compliance items
    COMPLETED = "completed"    # Green - Successfully completed

class ComplianceItem(BaseModel):
    """Individual compliance requirement item."""
    id: str = Field(..., description="Unique identifier for the compliance item")
    standard_number: str = Field(..., description="FSANZ standard number (e.g., 2.6.2)")
    requirement: str = Field(..., description="Brief description of the requirement")
    description: str = Field(..., description="Detailed description of what needs to be done")
    limits: Optional[str] = Field(None, description="Specific limits or values if applicable")
    testing_method: Optional[str] = Field(None, description="Required testing method if applicable")
    implementation_date: Optional[str] = Field(None, description="When this requirement must be implemented")
    is_critical: bool = Field(False, description="Whether this is a critical compliance item")
    priority: PriorityLevel = Field(PriorityLevel.STANDARD, description="Priority level of the compliance item")
    completed: bool = Field(False, description="Whether this item has been completed")
    
    @validator('priority')
    def set_priority_based_on_critical(cls, v, values):
        """Automatically set priority based on is_critical flag and completion status."""
        if values.get('completed', False):
            return PriorityLevel.COMPLETED
        elif values.get('is_critical', False):
            return PriorityLevel.CRITICAL
        else:
            return v or PriorityLevel.STANDARD

    @validator('standard_number')
    def validate_standard_number(cls, v):
        if not v or not v.strip():
            raise ValueError('Standard number cannot be empty')
        return v.strip()

    @validator('requirement', 'description')
    def validate_required_fields(cls, v):
        if not v or not v.strip():
            raise ValueError('Required field cannot be empty')
        return v.strip()


class ComplianceSection(BaseModel):
    """A section of the compliance checklist (e.g., Labelling Requirements)."""
    section_id: str = Field(..., description="Unique identifier for the section")
    title: str = Field(..., description="Section title")
    items: List[ComplianceItem] = Field(default_factory=list, description="List of compliance items in this section")
    completion_percentage: float = Field(0.0, ge=0.0, le=100.0, description="Percentage of items completed in this section")

    @validator('completion_percentage')
    def calculate_completion_percentage(cls, v, values):
        if 'items' in values and values['items']:
            completed_count = sum(1 for item in values['items'] if item.completed)
            return (completed_count / len(values['items'])) * 100
        return 0.0


class ComplianceChecklist(BaseModel):
    """Complete compliance checklist for a product."""
    session_id: str = Field(..., description="Unique session identifier")
    product_name: str = Field(..., description="Name of the product this checklist is for")
    generated_at: datetime = Field(default_factory=datetime.now, description="When the checklist was generated")
    sections: List[ComplianceSection] = Field(default_factory=list, description="List of compliance sections")
    overall_completion: float = Field(0.0, ge=0.0, le=100.0, description="Overall completion percentage")

    @validator('overall_completion')
    def calculate_overall_completion(cls, v, values):
        if 'sections' in values and values['sections']:
            total_items = sum(len(section.items) for section in values['sections'])
            if total_items > 0:
                completed_items = sum(
                    sum(1 for item in section.items if item.completed) 
                    for section in values['sections']
                )
                return (completed_items / total_items) * 100
        return 0.0


class GenerateRequest(BaseModel):
    """Request model for generating compliance checklist."""
    product_details: ProductDetails


class GenerateResponse(BaseModel):
    """Response model for compliance checklist generation."""
    success: bool = Field(..., description="Whether the generation was successful")
    session_id: str = Field(..., description="Session ID for tracking this checklist")
    checklist: Optional[ComplianceChecklist] = Field(None, description="Generated compliance checklist")
    message: Optional[str] = Field(None, description="Success or error message")
    error_details: Optional[str] = Field(None, description="Detailed error information if generation failed")


class ExportRequest(BaseModel):
    """Request model for exporting compliance checklist."""
    session_id: str = Field(..., description="Session ID of the checklist to export")
    format: str = Field("pdf", description="Export format (pdf, html)")

    @validator('format')
    def validate_format(cls, v):
        allowed_formats = ['pdf', 'html']
        if v.lower() not in allowed_formats:
            raise ValueError(f'Format must be one of: {", ".join(allowed_formats)}')
        return v.lower()


class ExportResponse(BaseModel):
    """Response model for checklist export."""
    success: bool = Field(..., description="Whether the export was successful")
    download_url: Optional[str] = Field(None, description="URL to download the exported file")
    filename: Optional[str] = Field(None, description="Name of the exported file")
    expires_at: Optional[datetime] = Field(None, description="When the download link expires")
    message: Optional[str] = Field(None, description="Success or error message")


class UpdateItemRequest(BaseModel):
    """Request model for updating a compliance item status."""
    session_id: str = Field(..., description="Session ID of the checklist")
    item_id: str = Field(..., description="ID of the item to update")
    completed: bool = Field(..., description="New completion status")


class UpdateItemResponse(BaseModel):
    """Response model for item update."""
    success: bool = Field(..., description="Whether the update was successful")
    updated_section: Optional[ComplianceSection] = Field(None, description="Updated section with new completion percentage")
    overall_completion: Optional[float] = Field(None, description="Updated overall completion percentage")
    message: Optional[str] = Field(None, description="Success or error message")


class SimplifiedGenerateRequest(BaseModel):
    """Request model for generating compliance checklist from simplified product description."""
    product_description: str = Field(..., min_length=10, max_length=2000, description="Free-form product description")
    enhancement_level: str = Field(default="standard", pattern="^(basic|standard|comprehensive)$", description="Level of analysis detail")
    include_assumptions: bool = Field(default=True, description="Whether to include assumptions made during processing")

    @validator('product_description')
    def validate_description(cls, v):
        if not v or not v.strip():
            raise ValueError('Product description cannot be empty')
        return v.strip()


class ProductExtractionResult(BaseModel):
    """Result of extracting product details from simplified description."""
    extracted_details: ProductDetails
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence in extraction accuracy")
    assumptions_made: List[str] = Field(default_factory=list, description="List of assumptions made during extraction")
    missing_critical_info: List[str] = Field(default_factory=list, description="Critical information that couldn't be extracted")
    enhancement_suggestions: List[str] = Field(default_factory=list, description="Suggestions for improving the input")