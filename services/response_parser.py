"""
Parser for AI-generated compliance checklist responses.
"""
import re
import logging
import uuid
from typing import List, Dict, Any, Optional, Tuple
from models.compliance import ComplianceItem, ComplianceSection, ComplianceChecklist

logger = logging.getLogger(__name__)


class ComplianceResponseParser:
    """Parser for converting Claude 4 responses into structured compliance data."""
    
    # Expected section titles for FSANZ compliance
    EXPECTED_SECTIONS = [
        "Applicable FSANZ Food Standards Code",
        "Compositional Requirements", 
        "Labelling Requirements",
        "Food Additive Schedules",
        "Safety Standards",
        "Manufacturing Requirements",
        "Packaging Compliance",
        "New Zealand-specific Requirements",
        "Testing and Verification",
        "Record Keeping and Traceability"
    ]
    
    def __init__(self):
        """Initialize the parser."""
        self.section_patterns = self._compile_section_patterns()
        self.checkbox_pattern = re.compile(r'^\s*\[\s*\]\s*(.+)', re.MULTILINE)
        self.standard_pattern = re.compile(r'Standard\s+(\d+\.\d+(?:\.\d+)?)', re.IGNORECASE)
        
    def _compile_section_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for section detection."""
        patterns = []
        for i, section in enumerate(self.EXPECTED_SECTIONS, 1):
            # Match multiple possible formats and variations in section titles
            section_variations = [
                section,
                # Handle variations that might appear in the new prompt format
                section.replace("Applicable FSANZ Food Standards Code", "All specific FSANZ Food Standards Code standards"),
                section.replace("Compositional Requirements", "Compositional requirements and restrictions"),
                section.replace("Labelling Requirements", "Complete mandatory labelling requirements"),
                section.replace("Food Additive Schedules", "Food additive schedules with specific codes"),
                section.replace("Safety Standards", "Microbiological and chemical safety standards"),
                section.replace("Manufacturing Requirements", "Manufacturing and processing requirements"),
                section.replace("Packaging Compliance", "Packaging and container compliance requirements"),
                section.replace("New Zealand-specific Requirements", "New Zealand-specific MPI requirements"),
                section.replace("Testing and Verification", "Testing and verification obligations"),
                section.replace("Record Keeping and Traceability", "Record keeping and traceability requirements")
            ]
            
            for variation in section_variations:
                # Match: "## 1. Section Title" or "1. Section Title" (with flexible ending)
                pattern = re.compile(
                    rf'^\s*#{{0,3}}\s*{i}\.?\s*{re.escape(variation)}.*$',
                    re.MULTILINE | re.IGNORECASE
                )
                patterns.append(pattern)
        return patterns
    
    def parse_compliance_response(self, response_content: str, product_name: str, session_id: Optional[str] = None) -> ComplianceChecklist:
        """
        Parse Claude 4 response into structured compliance checklist.
        
        Args:
            response_content: Raw response from Claude 4
            product_name: Name of the product
            session_id: Optional session ID, will generate if not provided
            
        Returns:
            ComplianceChecklist object with parsed data
            
        Raises:
            ValueError: If parsing fails or required sections are missing
        """
        if not session_id:
            session_id = str(uuid.uuid4())
            
        logger.info(f"Parsing compliance response for product: {product_name}")
        
        try:
            logger.info(f"Starting to parse response of length: {len(response_content)}")
            
            # Save raw response for debugging
            try:
                with open('debug_response.txt', 'w') as f:
                    f.write(response_content)
                logger.info("Saved debug response to file")
            except Exception as e:
                logger.warning(f"Could not save debug response: {e}")
            
            # Clean the response content
            cleaned_content = self._clean_response_content(response_content)
            logger.info(f"Cleaned content length: {len(cleaned_content)}")
            
            # Extract sections from the response
            sections_data = self._extract_sections(cleaned_content)
            logger.info(f"Extracted {len(sections_data)} sections: {list(sections_data.keys())}")
            
            # Validate that we have all expected sections
            self._validate_sections(sections_data)
            
            # Parse each section into ComplianceSection objects
            parsed_sections = []
            for i, section_title in enumerate(self.EXPECTED_SECTIONS):
                section_content = sections_data.get(section_title, "")
                if section_content:
                    logger.info(f"Parsing section {i+1}: {section_title}")
                    parsed_section = self._parse_section(
                        section_id=f"section_{i+1}",
                        title=section_title,
                        content=section_content
                    )
                    parsed_sections.append(parsed_section)
                    logger.info(f"Section {i+1} parsed with {len(parsed_section.items)} items")
                else:
                    logger.warning(f"No content found for section: {section_title}")
                    # Create empty section
                    parsed_sections.append(ComplianceSection(
                        section_id=f"section_{i+1}",
                        title=section_title,
                        items=[]
                    ))
            
            # Create the complete checklist
            checklist = ComplianceChecklist(
                session_id=session_id,
                product_name=product_name,
                sections=parsed_sections
            )
            
            logger.info(f"Successfully parsed {len(parsed_sections)} sections with {sum(len(s.items) for s in parsed_sections)} total items")
            return checklist
            
        except Exception as e:
            logger.error(f"Failed to parse compliance response: {str(e)}")
            raise ValueError(f"Failed to parse compliance response: {str(e)}")
    
    def _clean_response_content(self, content: str) -> str:
        """Clean and normalize the response content."""
        # Remove regulatory assessment section if present
        content = re.sub(r'<regulatory_assessment>.*?</regulatory_assessment>', '', content, flags=re.DOTALL)
        
        # Remove extra whitespace and normalize line endings
        content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
        content = content.strip()
        
        return content
    
    def _extract_sections(self, content: str) -> Dict[str, str]:
        """Extract sections from the cleaned content."""
        sections = {}
        lines = content.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            # Check if this line is a section header
            section_found = None
            for i, pattern in enumerate(self.section_patterns):
                if pattern.match(line.strip()):
                    section_found = self.EXPECTED_SECTIONS[i]
                    break
            
            if section_found:
                # Save previous section if exists
                if current_section and current_content:
                    sections[current_section] = '\n'.join(current_content).strip()
                
                # Start new section
                current_section = section_found
                current_content = []
            elif current_section:
                # Add line to current section
                current_content.append(line)
        
        # Don't forget the last section
        if current_section and current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections
    
    def _validate_sections(self, sections_data: Dict[str, str]) -> None:
        """Validate that all expected sections are present."""
        missing_sections = []
        for section in self.EXPECTED_SECTIONS:
            if section not in sections_data or not sections_data[section].strip():
                missing_sections.append(section)
        
        if missing_sections:
            logger.warning(f"Missing or empty sections: {missing_sections}")
            # Don't raise error, just log warning - we'll create empty sections
    
    def _parse_section(self, section_id: str, title: str, content: str) -> ComplianceSection:
        """Parse a single section into ComplianceSection object."""
        items = self._extract_compliance_items(content, section_id)
        
        return ComplianceSection(
            section_id=section_id,
            title=title,
            items=items
        )
    
    def _extract_compliance_items(self, content: str, section_id: str) -> List[ComplianceItem]:
        """Extract compliance items from section content."""
        items = []
        lines = content.split('\n')
        current_item = None
        current_details = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if this is a checkbox item
            checkbox_match = self.checkbox_pattern.match(line)
            if checkbox_match:
                # Save previous item if exists
                if current_item:
                    item = self._create_compliance_item(
                        current_item, 
                        current_details, 
                        section_id, 
                        len(items)
                    )
                    if item:
                        items.append(item)
                
                # Start new item
                current_item = checkbox_match.group(1).strip()
                current_details = []
            elif current_item and line.startswith('-'):
                # This is a detail line for the current item
                current_details.append(line[1:].strip())
            elif current_item:
                # This might be a continuation of the item description
                if not line.startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '10.')):
                    current_details.append(line)
        
        # Don't forget the last item
        if current_item:
            item = self._create_compliance_item(
                current_item, 
                current_details, 
                section_id, 
                len(items)
            )
            if item:
                items.append(item)
        
        return items
    
    def _create_compliance_item(self, item_text: str, details: List[str], section_id: str, item_index: int) -> Optional[ComplianceItem]:
        """Create a ComplianceItem from parsed text."""
        if not item_text:
            return None
        
        # Extract standard number if present
        standard_match = self.standard_pattern.search(item_text)
        standard_number = standard_match.group(1) if standard_match else "N/A"
        
        # Determine if this is a critical item
        is_critical = any(keyword in item_text.lower() for keyword in [
            'critical', 'mandatory', 'required', 'must', 'shall'
        ])
        
        # Determine priority level based on content analysis
        priority = self._determine_item_priority(item_text, details, is_critical)
        
        # Extract limits, testing methods, and implementation dates from details
        limits = None
        testing_method = None
        implementation_date = None
        
        for detail in details:
            detail_lower = detail.lower()
            if 'limit:' in detail_lower or 'maximum:' in detail_lower or 'minimum:' in detail_lower:
                limits = detail
            elif 'testing' in detail_lower or 'method:' in detail_lower:
                testing_method = detail
            elif 'date:' in detail_lower or 'before' in detail_lower or 'by' in detail_lower:
                implementation_date = detail
        
        # Create description from item text and details
        description_parts = [item_text]
        if details:
            description_parts.extend(details)
        description = '\n'.join(description_parts)
        
        return ComplianceItem(
            id=f"{section_id}_item_{item_index + 1}",
            standard_number=standard_number,
            requirement=item_text,
            description=description,
            limits=limits,
            testing_method=testing_method,
            implementation_date=implementation_date,
            is_critical=is_critical,
            priority=priority,
            completed=False
        )
    
    def _determine_item_priority(self, item_text: str, details: List[str], is_critical: bool) -> str:
        """Determine the priority level of a compliance item based on its content."""
        text_lower = item_text.lower()
        details_text = ' '.join(details).lower()
        combined_text = f"{text_lower} {details_text}"
        
        # Critical priority indicators (enhanced for new format)
        critical_keywords = [
            'critical', 'mandatory', 'required', 'must', 'shall', 'essential',
            'immediate', 'urgent', 'safety', 'hazard', 'risk', 'contamination',
            'pathogen', 'allergen', 'toxic', 'compliance checkpoint', 'legal requirement',
            'pregnancy warning', 'microbiological limit', 'maximum residue limit',
            'food act 2014', 'mpi requirement'
        ]
        
        # Important priority indicators (enhanced for new format)
        important_keywords = [
            'important', 'significant', 'deadline', 'before production',
            'prior to', 'validation', 'verification', 'testing', 'analysis',
            'documentation', 'certification', 'approval', 'implementation date',
            'third-party', 'accredited laboratory', 'traceability', 'record keeping',
            'energy labelling', 'additive schedule', 'compositional requirement'
        ]
        
        # Check for specific limits or dates which indicate importance
        has_specific_limits = any(keyword in combined_text for keyword in [
            'limit:', 'maximum:', 'minimum:', 'mg/kg', 'ppm', '%', 'deadline:',
            'implementation:', 'by [date]', 'before [date]'
        ])
        
        if is_critical or any(keyword in combined_text for keyword in critical_keywords):
            return 'critical'
        elif any(keyword in combined_text for keyword in important_keywords) or has_specific_limits:
            return 'important'
        else:
            return 'standard'
    
    def validate_parsed_checklist(self, checklist: ComplianceChecklist) -> Dict[str, Any]:
        """
        Validate the parsed checklist for completeness and quality.
        
        Args:
            checklist: The parsed compliance checklist
            
        Returns:
            Dict with validation results
        """
        validation_results = {
            "is_valid": True,
            "warnings": [],
            "errors": [],
            "statistics": {
                "total_sections": len(checklist.sections),
                "total_items": sum(len(section.items) for section in checklist.sections),
                "sections_with_items": sum(1 for section in checklist.sections if section.items),
                "critical_items": sum(
                    sum(1 for item in section.items if item.is_critical) 
                    for section in checklist.sections
                ),
                "items_with_standards": sum(
                    sum(1 for item in section.items if item.standard_number != "N/A") 
                    for section in checklist.sections
                )
            }
        }
        
        # Check if we have all expected sections
        section_titles = [section.title for section in checklist.sections]
        for expected_section in self.EXPECTED_SECTIONS:
            if expected_section not in section_titles:
                validation_results["warnings"].append(f"Missing section: {expected_section}")
        
        # Check for empty sections
        empty_sections = [section.title for section in checklist.sections if not section.items]
        if empty_sections:
            validation_results["warnings"].append(f"Empty sections: {', '.join(empty_sections)}")
        
        # Check for sections with very few items (might indicate parsing issues)
        sparse_sections = [
            section.title for section in checklist.sections 
            if len(section.items) == 1 and len(section.items[0].description) < 50
        ]
        if sparse_sections:
            validation_results["warnings"].append(f"Potentially under-parsed sections: {', '.join(sparse_sections)}")
        
        # Overall quality check
        total_items = validation_results["statistics"]["total_items"]
        if total_items < 20:
            validation_results["warnings"].append("Low total item count - checklist may be incomplete")
        
        if validation_results["statistics"]["items_with_standards"] / max(total_items, 1) < 0.3:
            validation_results["warnings"].append("Low percentage of items with FSANZ standard references")
        
        # Set overall validity
        validation_results["is_valid"] = len(validation_results["errors"]) == 0
        
        return validation_results