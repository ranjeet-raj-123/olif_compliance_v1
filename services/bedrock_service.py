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
        print(f"Building compliance prompt for product: {product_details}")
    
        prompt = f"""You are an experienced NPD (New Product Development) food regulatory specialist in New Zealand with extensive knowledge of FSANZ (Food Standards Australia New Zealand) regulations. Your task is to create a comprehensive compliance checklist for a new food product development project.
 
        First, carefully review the following product details:
        
        <product_details>
        {product_details}
        </product_details>
        
        Before creating the checklist, analyze the product details and consider which FSANZ regulations and standards are most relevant. Conduct your regulatory assessment inside <regulatory_assessment> tags in your thinking block:
        
        1. List all potentially relevant FSANZ standards based on the product details.
        2. For each standard, briefly explain why it's relevant or not relevant to this specific product.
        3. Identify any potential areas of concern or ambiguity in the regulations as applied to this product.
        
        It's OK for this section to be quite long.
        
        After your regulatory assessment, create a detailed compliance checklist covering all applicable FSANZ regulations for the product. Structure your response as a comprehensive checklist with checkboxes (use [ ] for empty checkboxes) and include the following sections:
        
        1. Applicable FSANZ Food Standards Code
        2. Compositional Requirements
        3. Labelling Requirements
        4. Food Additive Schedules
        5. Safety Standards
        6. Manufacturing Requirements
        7. Packaging Compliance
        8. New Zealand-specific Requirements
        9. Testing and Verification
        10. Record Keeping and Traceability
        
        For each section, provide:
        - Specific FSANZ standard numbers (e.g., 2.7.1, 1.3.1)
        - Detailed requirements and restrictions
        - Specific limits and values where applicable
        - Mandatory implementation dates
        - Critical compliance checkpoints
        
        Be extremely detailed and actionable. Focus on practical compliance steps an NPD developer would need to implement during product development and manufacturing planning.
        
        Here's an example of how to structure your response:
        
        Compliance Checklist for [Product Name]:
        
        1. Applicable FSANZ Food Standards Code
        [ ] Standard X.X.X: [Brief description]
            - Requirement 1
            - Requirement 2
        [ ] Standard Y.Y.Y: [Brief description]
            - Requirement 1
            - Requirement 2
        
        2. Compositional Requirements
        [ ] [Specific requirement]
            - Limit: [value]
            - Testing method: [method]
        
        [Continue with all 10 sections]
        
        Remember to tailor the checklist to the specific product details provided, and include only relevant standards and requirements.
        
        Your final output should consist only of the compliance checklist and should not duplicate or rehash any of the work you did in the regulatory assessment section."""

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
            }
        except Exception as e:
            logger.error(f"Failed to generate compliance checklist: {str(e)}")
            return {
                "success": False,
                "error": str(e),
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