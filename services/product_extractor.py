"""
Service for extracting structured product details from simplified descriptions.
"""
import re
import logging
from typing import List, Dict, Any, Tuple
from models.compliance import ProductDetails, ProductExtractionResult

logger = logging.getLogger(__name__)


class ProductDetailsExtractor:
    """Extracts structured product details from free-form descriptions."""
    
    def __init__(self):
        self.category_keywords = {
            'Beverage': ['drink', 'beverage', 'juice', 'water', 'soda', 'tea', 'coffee', 'smoothie', 'cocktail', 'gin', 'tonic', 'beer', 'wine', 'spirits'],
            'Dairy': ['milk', 'cheese', 'yogurt', 'butter', 'cream', 'dairy', 'lactose'],
            'Meat': ['meat', 'beef', 'chicken', 'pork', 'lamb', 'sausage', 'bacon', 'ham'],
            'Seafood': ['fish', 'salmon', 'tuna', 'seafood', 'shrimp', 'crab', 'lobster'],
            'Bakery': ['bread', 'cake', 'cookie', 'pastry', 'muffin', 'croissant', 'bakery'],
            'Confectionery': ['candy', 'chocolate', 'sweet', 'confectionery', 'gum', 'lollipop'],
            'Snacks': ['chips', 'crackers', 'nuts', 'snack', 'popcorn', 'pretzel'],
            'Supplements': ['supplement', 'vitamin', 'protein', 'probiotic', 'mineral']
        }
        
        self.packaging_keywords = {
            'glass bottle': ['glass bottle', 'bottle'],
            'plastic container': ['plastic container', 'plastic bottle', 'container'],
            'can': ['can', 'aluminum can', 'tin can'],
            'tetra pack': ['tetra pack', 'carton'],
            'pouch': ['pouch', 'flexible packaging'],
            'jar': ['jar', 'glass jar']
        }
        
        self.storage_keywords = {
            'refrigerated': ['refrigerat', 'cold', 'chill', 'fridge'],
            'frozen': ['frozen', 'freeze'],
            'ambient': ['room temperature', 'ambient', 'shelf stable'],
            'dry': ['dry', 'cool dry place']
        }

    def extract_from_description(self, description: str) -> ProductExtractionResult:
        """
        Extract structured product details from a free-form description.
        
        Args:
            description: Free-form product description
            
        Returns:
            ProductExtractionResult with extracted details and metadata
        """
        logger.info(f"Extracting product details from description: {description[:100]}...")
        
        # Initialize extraction results
        assumptions_made = []
        missing_critical_info = []
        enhancement_suggestions = []
        auto_generated_fields = []
        
        # Extract product name
        product_name = self._extract_product_name(description)
        if not product_name:
            product_name = "Product from description"
            assumptions_made.append("Product name was not clearly specified, using generic name")
            auto_generated_fields.append("product_name")
        
        # Extract category
        category = self._extract_category(description)
        if not category:
            category = "Other"
            assumptions_made.append("Product category could not be determined, defaulting to 'Other'")
            missing_critical_info.append("Product category")
            auto_generated_fields.append("product_category")
        
        # Extract ingredients
        ingredients = self._extract_ingredients(description)
        if not ingredients:
            ingredients = ["Standard ingredients (please specify)"]
            assumptions_made.append("Specific ingredients not provided, using placeholder")
            missing_critical_info.append("Ingredient list")
            enhancement_suggestions.append("Please provide a detailed ingredient list in descending order by weight")
            auto_generated_fields.append("ingredients")
        
        # Extract other details with defaults
        intended_use = self._extract_intended_use(description, category)
        target_market = self._extract_target_market(description)
        manufacturing_process = self._extract_manufacturing_process(description, category)
        packaging_type = self._extract_packaging_type(description)
        shelf_life = self._extract_shelf_life(description)
        storage_conditions = self._extract_storage_conditions(description)
        
        # Track auto-generated fields
        if intended_use.startswith("Ready-to-consume"):
            auto_generated_fields.append("intended_use")
            assumptions_made.append("Intended use inferred from product category")
        
        if target_market == "General consumers":
            auto_generated_fields.append("target_market")
            assumptions_made.append("Target market not specified, assuming general consumers")
        
        if manufacturing_process.startswith("Standard"):
            auto_generated_fields.append("manufacturing_process")
            assumptions_made.append("Manufacturing process not specified, using category-based default")
        
        if packaging_type == "Standard packaging":
            auto_generated_fields.append("packaging_type")
            assumptions_made.append("Packaging type not specified, using generic default")
            missing_critical_info.append("Packaging specifications")
        
        if shelf_life == "Standard shelf life":
            auto_generated_fields.append("shelf_life")
            assumptions_made.append("Shelf life not specified, using generic default")
            missing_critical_info.append("Shelf life requirements")
        
        if storage_conditions == "Standard storage conditions":
            auto_generated_fields.append("storage_conditions")
            assumptions_made.append("Storage conditions not specified, using generic default")
            missing_critical_info.append("Storage requirements")
        
        # Calculate confidence score
        confidence_score = self._calculate_confidence_score(
            description, len(auto_generated_fields), len(missing_critical_info)
        )
        
        # Create ProductDetails
        product_details = ProductDetails(
            product_name=product_name,
            product_category=category,
            ingredients=ingredients,
            intended_use=intended_use,
            target_market=target_market,
            manufacturing_process=manufacturing_process,
            packaging_type=packaging_type,
            shelf_life=shelf_life,
            storage_conditions=storage_conditions,
            additional_notes=f"Generated from simplified description: {description[:200]}...",
            source_description=description,
            extraction_confidence=confidence_score,
            auto_generated_fields=auto_generated_fields
        )
        
        return ProductExtractionResult(
            extracted_details=product_details,
            confidence_score=confidence_score,
            assumptions_made=assumptions_made,
            missing_critical_info=missing_critical_info,
            enhancement_suggestions=enhancement_suggestions
        )

    def _extract_product_name(self, description: str) -> str:
        """Extract product name from description."""
        # Look for patterns like "gin and tonic", "probiotic smoothie", etc.
        description_lower = description.lower()
        
        # Try to find product name patterns
        patterns = [
            r'^([a-zA-Z\s&]+(?:drink|beverage|product|bar|supplement))',
            r'((?:organic|natural|premium|fresh)\s+[a-zA-Z\s&]+)',
            r'^([a-zA-Z\s&]{2,30})',  # First few words as product name
        ]
        
        for pattern in patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                if len(name) > 3:  # Ensure it's not too short
                    return name.title()
        
        return ""

    def _extract_category(self, description: str) -> str:
        """Extract product category from description."""
        description_lower = description.lower()
        
        for category, keywords in self.category_keywords.items():
            for keyword in keywords:
                if keyword in description_lower:
                    return category
        
        return ""

    def _extract_ingredients(self, description: str) -> List[str]:
        """Extract ingredients from description."""
        # Look for ingredient patterns
        ingredients = []
        
        # Common ingredient patterns
        ingredient_patterns = [
            r'ingredients?[:\s]+([^.]+)',
            r'contains?[:\s]+([^.]+)',
            r'made with[:\s]+([^.]+)',
        ]
        
        for pattern in ingredient_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                ingredient_text = match.group(1)
                # Split by common separators
                ingredients = [ing.strip() for ing in re.split(r'[,;]', ingredient_text) if ing.strip()]
                break
        
        return ingredients

    def _extract_intended_use(self, description: str, category: str) -> str:
        """Extract or infer intended use."""
        description_lower = description.lower()
        
        # Look for explicit use statements
        use_patterns = [
            r'(?:for|used for|intended for)[:\s]+([^.]+)',
            r'(?:to be|will be)[:\s]+([^.]+)',
        ]
        
        for pattern in use_patterns:
            match = re.search(pattern, description_lower)
            if match:
                return match.group(1).strip().capitalize()
        
        # Default based on category
        category_defaults = {
            'Beverage': 'Ready-to-consume beverage for daily consumption',
            'Dairy': 'Ready-to-consume dairy product',
            'Meat': 'Ready-to-cook meat product',
            'Seafood': 'Ready-to-cook seafood product',
            'Bakery': 'Ready-to-eat bakery product',
            'Confectionery': 'Ready-to-eat confectionery product',
            'Snacks': 'Ready-to-eat snack food',
            'Supplements': 'Dietary supplement for daily consumption'
        }
        
        return category_defaults.get(category, 'Ready-to-consume food product')

    def _extract_target_market(self, description: str) -> str:
        """Extract target market from description."""
        description_lower = description.lower()
        
        # Look for target market indicators
        market_patterns = [
            r'(?:for|targeting|aimed at)[:\s]+([^.]+)',
            r'(?:adults?|children|kids|seniors|athletes)',
        ]
        
        for pattern in market_patterns:
            match = re.search(pattern, description_lower)
            if match:
                return match.group(0).strip().capitalize()
        
        return "General consumers"

    def _extract_manufacturing_process(self, description: str, category: str) -> str:
        """Extract or infer manufacturing process."""
        description_lower = description.lower()
        
        # Look for process keywords
        process_keywords = {
            'pasteurized': 'Pasteurization process',
            'fermented': 'Fermentation process',
            'cold-pressed': 'Cold-pressing process',
            'freeze-dried': 'Freeze-drying process',
            'sterilized': 'Sterilization process'
        }
        
        for keyword, process in process_keywords.items():
            if keyword in description_lower:
                return f"{process} with standard food safety protocols"
        
        # Category-based defaults
        category_defaults = {
            'Beverage': 'Standard beverage production with pasteurization and quality control',
            'Dairy': 'Standard dairy processing with pasteurization and cold chain management',
            'Meat': 'Standard meat processing with HACCP protocols',
            'Seafood': 'Standard seafood processing with cold chain management',
            'Bakery': 'Standard baking process with quality control',
            'Confectionery': 'Standard confectionery production with quality control',
            'Snacks': 'Standard snack food production with quality control',
            'Supplements': 'Standard supplement manufacturing with GMP protocols'
        }
        
        return category_defaults.get(category, 'Standard food manufacturing process')

    def _extract_packaging_type(self, description: str) -> str:
        """Extract packaging type from description."""
        description_lower = description.lower()
        
        for packaging, keywords in self.packaging_keywords.items():
            for keyword in keywords:
                if keyword in description_lower:
                    return packaging.title()
        
        return "Standard packaging"

    def _extract_shelf_life(self, description: str) -> str:
        """Extract shelf life from description."""
        # Look for shelf life patterns
        shelf_patterns = [
            r'(\d+)\s*(?:days?|weeks?|months?|years?)',
            r'shelf[- ]?life[:\s]+([^.]+)',
        ]
        
        for pattern in shelf_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                return match.group(0).strip()
        
        return "Standard shelf life"

    def _extract_storage_conditions(self, description: str) -> str:
        """Extract storage conditions from description."""
        description_lower = description.lower()
        
        for condition, keywords in self.storage_keywords.items():
            for keyword in keywords:
                if keyword in description_lower:
                    if condition == 'refrigerated':
                        return "Keep refrigerated at 2-4°C"
                    elif condition == 'frozen':
                        return "Keep frozen at -18°C or below"
                    elif condition == 'ambient':
                        return "Store at room temperature in cool, dry place"
                    elif condition == 'dry':
                        return "Store in cool, dry place away from direct sunlight"
        
        return "Standard storage conditions"

    def _calculate_confidence_score(self, description: str, auto_generated_count: int, missing_critical_count: int) -> float:
        """Calculate confidence score based on extraction quality."""
        base_score = 1.0
        
        # Reduce score for auto-generated fields
        auto_generated_penalty = auto_generated_count * 0.1
        
        # Reduce score for missing critical info
        missing_critical_penalty = missing_critical_count * 0.15
        
        # Reduce score for very short descriptions
        if len(description) < 50:
            base_score -= 0.2
        elif len(description) < 100:
            base_score -= 0.1
        
        # Calculate final score
        final_score = max(0.1, base_score - auto_generated_penalty - missing_critical_penalty)
        
        return round(final_score, 2)

    def enhance_with_defaults(self, partial_details: ProductDetails) -> ProductDetails:
        """Enhance partial product details with intelligent defaults."""
        # This method can be used to further enhance extracted details
        # For now, it returns the details as-is
        return partial_details

    def identify_missing_critical_info(self, details: ProductDetails) -> List[str]:
        """Identify critical information that's missing or auto-generated."""
        missing_info = []
        
        if details.auto_generated_fields:
            for field in details.auto_generated_fields:
                if field in ['ingredients', 'packaging_type', 'shelf_life', 'storage_conditions']:
                    missing_info.append(field.replace('_', ' ').title())
        
        return missing_info