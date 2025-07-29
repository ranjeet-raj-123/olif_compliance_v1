"""
AWS Bedrock integration service for Claude 4 API communication.
"""
import json
import logging
import asyncio
import os
from typing import Dict, Any, Optional
import boto3
from botocore.exceptions import ClientError, BotoCoreError
from models.compliance import ProductDetails

logger = logging.getLogger(__name__)


class BedrockService:
    """Service for interacting with AWS Bedrock Claude 4 API."""
    
    def __init__(self, aws_access_key_id: str, aws_secret_access_key: str, region: str = "us-east-1"):
        """Initialize Bedrock service with AWS credentials."""
        self.region = region
        self.aws_access_key_id = aws_access_key_id
        self.aws_secret_access_key = aws_secret_access_key
        self.model_id = os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0")  # Claude 4 model ID
        
        try:
            # Configure client with timeout settings
            config = boto3.session.Config(
                read_timeout=120,  # 2 minutes read timeout
                connect_timeout=30,  # 30 seconds connect timeout
                retries={'max_attempts': 3}
            )
            
            self.bedrock_client = boto3.client(
                'bedrock-runtime',
                aws_access_key_id=aws_access_key_id,
                aws_secret_access_key=aws_secret_access_key,
                region_name=region,
                config=config
            )
            logger.info(f"Bedrock client initialized for region: {region} with timeout config")
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock client: {str(e)}")
            raise

    def _build_compliance_prompt(self, product_details: ProductDetails) -> str:
        """Build the compliance prompt with product details injection."""
        
        # Format product details for the prompt
        product_info = f"""
Product Name: {product_details.product_name}
Category: {product_details.product_category}
Ingredients: {', '.join(product_details.ingredients)}
Intended Use: {product_details.intended_use}
Target Market: {product_details.target_market}
Manufacturing Process: {product_details.manufacturing_process}
Packaging: {product_details.packaging_type}
Shelf Life: {product_details.shelf_life}
Storage Conditions: {product_details.storage_conditions}
"""
        
        if product_details.additional_notes:
            product_info += f"Additional Notes: {product_details.additional_notes}\n"
        
        prompt = f"""You are an experienced NPD (New Product Development) food regulatory specialist in New Zealand with extensive knowledge of FSANZ (Food Standards Australia New Zealand) regulations. I need to develop a {product_details.product_name} using standard ingredients only.

Please provide a comprehensive, detailed compliance checklist in list format (not prose) covering ALL applicable FSANZ regulations I need to plan for. Structure your response as a detailed checklist with checkboxes and include:

1. All specific FSANZ Food Standards Code standards and schedules that apply (include standard numbers like 2.7.1, 1.3.1, etc.)
2. Compositional requirements and restrictions for all product components
3. Complete mandatory labelling requirements including recent changes (pregnancy warnings, energy labelling timeline)
4. Food additive schedules with specific codes and limits
5. Microbiological and chemical safety standards with testing requirements
6. Manufacturing and processing requirements under Chapter 3
7. Packaging and container compliance requirements
8. New Zealand-specific MPI requirements beyond FSANZ (Food Act 2014, import requirements, business registration)
9. Testing and verification obligations including third-party requirements
10. Record keeping and traceability requirements with specific documentation needs

Product Details:
{product_info.strip()}

Be extremely detailed and actionable - include specific limits, mandatory implementation dates, and critical compliance checkpoints. Focus on practical compliance steps an NPD developer would need to implement during product development and manufacturing planning.

Format as a comprehensive checklist with clear sections, subsections, and checkbox items that can be used as a working compliance document.

Use this exact format:

# Compliance Checklist for {product_details.product_name}

## 1. Applicable FSANZ Food Standards Code

[ ] Standard X.X.X: [Brief description]
- Specific requirement with limits/values
- Implementation deadline: [date]
- Testing method: [method]

[ ] Standard Y.Y.Y: [Brief description]
- Specific requirement with limits/values
- Critical compliance checkpoint

## 2. Compositional Requirements

[ ] [Specific compositional requirement]
- Limit: [specific value with units]
- Testing method: [specific method]
- Documentation required: [specific documents]

[Continue with all 10 sections using the same detailed format]

Your final output should consist only of the compliance checklist with no additional commentary or assessment sections."""

        return prompt

    async def generate_compliance_checklist(self, product_details: ProductDetails) -> Dict[str, Any]:
        """
        Generate compliance checklist using Claude 4.
        
        Args:
            product_details: Product information for compliance analysis
            
        Returns:
            Dict containing the generated compliance checklist response
            
        Raises:
            Exception: If API call fails after retries
        """
        prompt = self._build_compliance_prompt(product_details)
        
        # Prepare the request body for Claude 4
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 8000,
            "temperature": 0.1,  # Low temperature for consistent, factual responses
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
        
        try:
            response = await self._make_bedrock_request(request_body)
            return {
                "success": True,
                "content": response,
                "product_name": product_details.product_name
            }
        except Exception as e:
            logger.error(f"Failed to generate compliance checklist: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "product_name": product_details.product_name
            }

    async def _make_bedrock_request(self, request_body: Dict[str, Any], max_retries: int = 3) -> str:
        """
        Make request to Bedrock API with retry logic.
        
        Args:
            request_body: The request payload for Bedrock
            max_retries: Maximum number of retry attempts
            
        Returns:
            The response content from Claude 4
            
        Raises:
            Exception: If all retry attempts fail
        """
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Making Bedrock API request (attempt {attempt + 1}/{max_retries})")
                
                response = self.bedrock_client.invoke_model(
                    modelId=self.model_id,
                    body=json.dumps(request_body),
                    contentType='application/json',
                    accept='application/json'
                )
                
                # Parse the response
                response_body = json.loads(response['body'].read())
                
                if 'content' in response_body and len(response_body['content']) > 0:
                    content = response_body['content'][0].get('text', '')
                    if content:
                        logger.info("Successfully received response from Bedrock")
                        return content
                    else:
                        raise ValueError("Empty content in response")
                else:
                    raise ValueError("Invalid response format from Bedrock")
                    
            except ClientError as e:
                error_code = e.response['Error']['Code']
                error_message = e.response['Error']['Message']
                logger.warning(f"Bedrock ClientError (attempt {attempt + 1}): {error_code} - {error_message}")
                
                # Handle specific error types
                if error_code == 'ThrottlingException':
                    # Exponential backoff for throttling
                    wait_time = (2 ** attempt) * 1
                    logger.info(f"Throttling detected, waiting {wait_time} seconds before retry")
                    await asyncio.sleep(wait_time)
                    last_exception = e
                    continue
                elif error_code in ['ValidationException', 'AccessDeniedException']:
                    # Don't retry for these errors
                    logger.error(f"Non-retryable error: {error_code} - {error_message}")
                    raise e
                else:
                    # Retry for other client errors
                    last_exception = e
                    if attempt < max_retries - 1:
                        await asyncio.sleep(1)
                        continue
                        
            except BotoCoreError as e:
                logger.warning(f"Bedrock BotoCoreError (attempt {attempt + 1}): {str(e)}")
                last_exception = e
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)
                    continue
                    
            except Exception as e:
                logger.warning(f"Unexpected error (attempt {attempt + 1}): {str(e)}")
                last_exception = e
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)
                    continue
        
        # If we get here, all retries failed
        error_msg = f"Failed to get response from Bedrock after {max_retries} attempts"
        if last_exception:
            error_msg += f". Last error: {str(last_exception)}"
        logger.error(error_msg)
        raise Exception(error_msg)

    def test_connection(self) -> Dict[str, Any]:
        """
        Test the Bedrock connection and credentials.
        
        Returns:
            Dict with connection test results
        """
        try:
            # Create a separate client for listing models
            bedrock_list_client = boto3.client(
                'bedrock',
                aws_access_key_id=self.aws_access_key_id,
                aws_secret_access_key=self.aws_secret_access_key,
                region_name=self.region
            )
            
            # Try to list available models to test connection
            response = bedrock_list_client.list_foundation_models()
            
            # Check if our target model is available
            available_models = [model['modelId'] for model in response.get('modelSummaries', [])]
            model_available = self.model_id in available_models
            
            return {
                "success": True,
                "message": "Connection successful",
                "region": self.region,
                "model_available": model_available,
                "available_models_count": len(available_models)
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            return {
                "success": False,
                "error": f"AWS ClientError: {error_code} - {error_message}",
                "region": self.region
            }
            
        except Exception as e:
            # Try a simpler test - just test if we can create the client
            try:
                # Test with a simple invoke call (will fail but should authenticate)
                test_body = {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "test"}]
                }
                
                self.bedrock_client.invoke_model(
                    modelId=self.model_id,
                    body=json.dumps(test_body),
                    contentType='application/json',
                    accept='application/json'
                )
                
                return {
                    "success": True,
                    "message": "Connection successful (basic test)",
                    "region": self.region,
                    "model_available": True
                }
                
            except ClientError as ce:
                # If we get a validation error, it means we connected successfully
                if ce.response['Error']['Code'] in ['ValidationException', 'ThrottlingException']:
                    return {
                        "success": True,
                        "message": "Connection successful (authenticated)",
                        "region": self.region,
                        "model_available": True
                    }
                else:
                    return {
                        "success": False,
                        "error": f"AWS ClientError: {ce.response['Error']['Code']} - {ce.response['Error']['Message']}",
                        "region": self.region
                    }
            except Exception as inner_e:
                return {
                    "success": False,
                    "error": f"Connection failed: {str(inner_e)}",
                    "region": self.region
                }