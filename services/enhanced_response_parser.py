"""
Enhanced compliance response parser with improved robustness and error handling.
"""
import time
import uuid
from typing import List, Dict, Any, Optional
from models.compliance import ComplianceItem, ComplianceSection, ComplianceChecklist
from models.parser_models import (
    ParsingContext, ParsingMetrics, ParserConfig, DEFAULT_PARSER_CONFIG,
    Priority, ValidationResult, PriorityAnalysis
)
from services.content_preprocessor import ContentPreprocessor
from services.flexible_section_extractor import FlexibleSectionExtractor
from utils.parser_logger import parser_logger, log_parsing_start, log_parsing_complete, log_exception


class EnhancedComplianceResponseParser:
    """Enhanced parser with improved robustness, error handling, and flexibility."""
    
    def __init__(self, config: ParserConfig = None):
        """Initialize the enhanced parser."""
        self.config = config or DEFAULT_PARSER_CONFIG
        self.preprocessor = ContentPreprocessor()
        self.section_extractor = FlexibleSectionExtractor(self.config.section_config)
        
        # Initialize metrics
        self.metrics = ParsingMetrics()
    
    def parse_compliance_response(self, response_content: str, product_name: str, 
                                session_id: Optional[str] = None) -> ComplianceChecklist:
        """
        Parse Claude 4 response into structured compliance checklist with enhanced error handling.
        
        Args:
            response_content: Raw response from Claude 4
            product_name: Name of the product
            session_id: Optional session ID, will generate if not provided
            
        Returns:
            ComplianceChecklist object with parsed data
            
        Raises:
            ValueError: If parsing fails completely and recovery is not possible
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Create parsing context
        context = ParsingContext(
            product_name=product_name,
            session_id=session_id,
            original_content_length=len(response_content),
            parsing_start_time=time.time(),
            config=self.config,
            metrics=ParsingMetrics()
        )
        
        log_parsing_start(context)
        
        try:
            # Phase 1: Content Preprocessing
            with parser_logger.time_operation("content_preprocessing"):
                cleaned_content = self.preprocessor.clean_response(response_content)
                context.metrics.section_extraction_time = parser_logger.metrics_cache.get("content_preprocessing_time", 0.0)
            
            # Check if content quality is acceptable
            if cleaned_content.quality_score < self.config.quality_thresholds.get("minimum_quality_score", 0.6):
                parser_logger.logger.warning(
                    f"Low content quality score: {cleaned_content.quality_score:.2f}"
                )
                
                if not self.config.enable_recovery:
                    raise ValueError(f"Content quality too low: {cleaned_content.quality_score:.2f}")
            
            # Phase 2: Section Extraction
            with parser_logger.time_operation("section_extraction"):
                sections_data = self.section_extractor.extract_sections(cleaned_content.content)
                context.metrics.section_extraction_time = parser_logger.metrics_cache.get("section_extraction_time", 0.0)
                context.metrics.sections_found = len(sections_data)
            
            # Phase 3: Item Parsing and Priority Analysis
            parsed_sections = []
            total_items = 0
            
            with parser_logger.time_operation("item_parsing_and_priority"):
                for i, section_title in enumerate(self.config.section_config.expected_sections):
                    section_data = sections_data.get(section_title)
                    
                    if section_data and section_data.content.strip():
                        try:
                            parsed_section = self._parse_section_enhanced(
                                section_id=f"section_{i+1}",
                                title=section_title,
                                section_data=section_data,
                                context=context
                            )
                            parsed_sections.append(parsed_section)
                            total_items += len(parsed_section.items)
                            
                        except Exception as e:
                            log_exception(f"section_parsing_{section_title}", e, {
                                "section_title": section_title,
                                "content_length": len(section_data.content)
                            })
                            
                            if self.config.enable_recovery:
                                # Create empty section as fallback
                                parsed_sections.append(ComplianceSection(
                                    section_id=f"section_{i+1}",
                                    title=section_title,
                                    items=[]
                                ))
                                context.metrics.recovery_attempts += 1
                            else:
                                raise
                    else:
                        # Create empty section for missing content
                        parsed_sections.append(ComplianceSection(
                            section_id=f"section_{i+1}",
                            title=section_title,
                            items=[]
                        ))
                
                parsing_time = parser_logger.metrics_cache.get("item_parsing_and_priority_time", 0.0)
                context.metrics.item_parsing_time = parsing_time * 0.7  # Estimate split
                context.metrics.priority_analysis_time = parsing_time * 0.3
                context.metrics.items_parsed = total_items
            
            # Phase 4: Create and Validate Checklist
            checklist = ComplianceChecklist(
                session_id=session_id,
                product_name=product_name,
                sections=parsed_sections
            )
            
            # Phase 5: Quality Validation
            with parser_logger.time_operation("validation"):
                validation_result = self._validate_checklist_enhanced(checklist, cleaned_content)
                context.metrics.validation_time = parser_logger.metrics_cache.get("validation_time", 0.0)
            
            # Log validation results
            parser_logger.log_validation_results(validation_result)
            
            # Attempt recovery if validation fails and recovery is enabled
            if not validation_result.is_valid and self.config.enable_recovery:
                parser_logger.logger.info("Attempting checklist recovery...")
                checklist = self._attempt_recovery(checklist, response_content, context)
                context.metrics.recovery_attempts += 1
            
            # Update final metrics
            context.metrics.total_processing_time = time.time() - context.parsing_start_time
            context.metrics.memory_usage_mb = parser_logger.get_memory_usage()
            
            # Log performance metrics
            parser_logger.log_performance_metrics(context.metrics)
            
            log_parsing_complete(context, True)
            return checklist
            
        except Exception as e:
            context.metrics.errors_encountered += 1
            context.metrics.total_processing_time = time.time() - context.parsing_start_time
            
            log_exception("parse_compliance_response", e, {
                "product_name": product_name,
                "session_id": session_id,
                "content_length": len(response_content)
            })
            
            log_parsing_complete(context, False)
            
            # Create debug dump for troubleshooting
            if context.debug_mode:
                parser_logger.create_debug_dump(context, {
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "original_content": response_content[:1000] + "..." if len(response_content) > 1000 else response_content
                })
            
            raise ValueError(f"Failed to parse compliance response: {str(e)}")
    
    def _parse_section_enhanced(self, section_id: str, title: str, section_data, context: ParsingContext) -> ComplianceSection:
        """Parse a single section with enhanced error handling."""
        try:
            items = self._extract_compliance_items_enhanced(section_data.content, section_id, context)
            
            parser_logger.log_item_parsing(
                title, len(items), section_data.extraction_method, 0.0
            )
            
            return ComplianceSection(
                section_id=section_id,
                title=title,
                items=items
            )
            
        except Exception as e:
            log_exception(f"parse_section_{title}", e)
            
            if context.config.enable_recovery:
                # Return empty section as fallback
                return ComplianceSection(
                    section_id=section_id,
                    title=title,
                    items=[]
                )
            else:
                raise
    
    def _extract_compliance_items_enhanced(self, content: str, section_id: str, context: ParsingContext) -> List[ComplianceItem]:
        """Extract compliance items with enhanced parsing and priority analysis."""
        items = []
        lines = content.split('\n')
        current_item = None
        current_details = []
        
        # Enhanced patterns for item detection
        checkbox_patterns = [
            r'^\s*\[\s*\]\s*(.+)',      # [ ] item
            r'^\s*\[x\]\s*(.+)',        # [x] item
            r'^\s*[-*+]\s*(.+)',        # - item
            r'^\s*\d+\.\s*(.+)'         # 1. item
        ]
        
        compiled_patterns = [re.compile(pattern, re.MULTILINE) for pattern in checkbox_patterns]
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this is an item line
            item_match = None
            for pattern in compiled_patterns:
                match = pattern.match(line)
                if match:
                    item_match = match
                    break
            
            if item_match:
                # Save previous item if exists
                if current_item:
                    item = self._create_compliance_item_enhanced(
                        current_item, current_details, section_id, len(items), context
                    )
                    if item:
                        items.append(item)
                
                # Start new item
                current_item = item_match.group(1).strip()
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
            item = self._create_compliance_item_enhanced(
                current_item, current_details, section_id, len(items), context
            )
            if item:
                items.append(item)
        
        return items
    
    def _create_compliance_item_enhanced(self, item_text: str, details: List[str], 
                                       section_id: str, item_index: int, 
                                       context: ParsingContext) -> Optional[ComplianceItem]:
        """Create a ComplianceItem with enhanced priority analysis."""
        if not item_text:
            return None
        
        try:
            # Enhanced standard number extraction
            standard_patterns = [
                r'Standard\s+(\d+\.\d+(?:\.\d+)?)',
                r'FSANZ\s+(\d+\.\d+(?:\.\d+)?)',
                r'Code\s+(\d+\.\d+(?:\.\d+)?)',
                r'(\d+\.\d+(?:\.\d+)?)\s*[-–]'
            ]
            
            standard_number = "N/A"
            for pattern in standard_patterns:
                match = re.search(pattern, item_text, re.IGNORECASE)
                if match:
                    standard_number = match.group(1)
                    break
            
            # Enhanced priority analysis
            priority_analysis = self._analyze_priority_enhanced(item_text, details, context)
            
            # Log priority analysis
            item_id = f"{section_id}_item_{item_index + 1}"
            parser_logger.log_priority_analysis(item_id, priority_analysis)
            
            # Extract structured information from details
            limits = None
            testing_method = None
            implementation_date = None
            
            for detail in details:
                detail_lower = detail.lower()
                if any(keyword in detail_lower for keyword in ['limit:', 'maximum:', 'minimum:', 'mg/kg', 'ppm', '%']):
                    limits = detail
                elif any(keyword in detail_lower for keyword in ['testing', 'method:', 'analysis', 'laboratory']):
                    testing_method = detail
                elif any(keyword in detail_lower for keyword in ['date:', 'before', 'by', 'deadline', 'implementation']):
                    implementation_date = detail
            
            # Create comprehensive description
            description_parts = [item_text]
            if details:
                description_parts.extend(details)
            description = '\n'.join(description_parts)
            
            return ComplianceItem(
                id=item_id,
                standard_number=standard_number,
                requirement=item_text,
                description=description,
                limits=limits,
                testing_method=testing_method,
                implementation_date=implementation_date,
                is_critical=priority_analysis.level == Priority.CRITICAL,
                priority=priority_analysis.level.value,
                completed=False
            )
            
        except Exception as e:
            log_exception(f"create_compliance_item_{item_index}", e)
            context.metrics.errors_encountered += 1
            return None
    
    def _analyze_priority_enhanced(self, item_text: str, details: List[str], context: ParsingContext) -> PriorityAnalysis:
        """Enhanced priority analysis with configurable rules."""
        text_lower = item_text.lower()
        details_text = ' '.join(details).lower()
        combined_text = f"{text_lower} {details_text}"
        
        score = 0.0
        keywords_matched = []
        reasoning = []
        context_factors = {}
        
        # Check critical keywords
        for keyword in context.config.priority_rules.critical_keywords:
            if keyword.lower() in combined_text:
                weight = context.config.priority_rules.keyword_weights.get(keyword, 1.0)
                score += weight
                keywords_matched.append(keyword)
                reasoning.append(f"Critical keyword: {keyword}")
        
        # Check important keywords
        for keyword in context.config.priority_rules.important_keywords:
            if keyword.lower() in combined_text:
                weight = context.config.priority_rules.keyword_weights.get(keyword, 0.5)
                score += weight * 0.7  # Important keywords have less weight
                keywords_matched.append(keyword)
                reasoning.append(f"Important keyword: {keyword}")
        
        # Context modifiers
        if re.search(r'\d+(?:\.\d+)?\s*(?:mg/kg|ppm|%)', combined_text):
            score += 0.3
            context_factors['has_limits'] = 0.3
            reasoning.append("Contains specific limits")
        
        if re.search(r'deadline|before|by\s+\d+|implementation', combined_text):
            score += 0.2
            context_factors['has_deadline'] = 0.2
            reasoning.append("Contains deadline information")
        
        if re.search(r'standard\s+\d+\.\d+', combined_text):
            score += 0.2
            context_factors['has_standard'] = 0.2
            reasoning.append("References FSANZ standard")
        
        # Determine priority level
        critical_threshold = context.config.priority_rules.priority_thresholds.get('critical', 0.8)
        important_threshold = context.config.priority_rules.priority_thresholds.get('important', 0.6)
        
        if score >= critical_threshold:
            priority_level = Priority.CRITICAL
        elif score >= important_threshold:
            priority_level = Priority.IMPORTANT
        else:
            priority_level = Priority.STANDARD
        
        # Calculate confidence based on number of indicators
        confidence = min(1.0, (len(keywords_matched) + len(context_factors)) / 5.0)
        
        return PriorityAnalysis(
            level=priority_level,
            score=score,
            reasoning=reasoning,
            keywords_matched=keywords_matched,
            confidence=confidence,
            context_factors=context_factors
        )
    
    def _validate_checklist_enhanced(self, checklist: ComplianceChecklist, cleaned_content) -> ValidationResult:
        """Enhanced validation with detailed analysis and suggestions."""
        warnings = []
        errors = []
        suggestions = []
        
        # Basic statistics
        total_sections = len(checklist.sections)
        total_items = sum(len(section.items) for section in checklist.sections)
        sections_with_items = sum(1 for section in checklist.sections if section.items)
        critical_items = sum(
            sum(1 for item in section.items if item.is_critical) 
            for section in checklist.sections
        )
        items_with_standards = sum(
            sum(1 for item in section.items if item.standard_number != "N/A") 
            for section in checklist.sections
        )
        
        # Validation checks
        expected_sections = len(self.config.section_config.expected_sections)
        if total_sections < expected_sections:
            missing_count = expected_sections - total_sections
            errors.append(f"Missing {missing_count} expected sections")
        
        min_items = self.config.quality_thresholds.get("minimum_items", 20)
        if total_items < min_items:
            warnings.append(f"Low total item count: {total_items} (expected: ≥{min_items})")
            suggestions.append("Consider regenerating with more detailed prompt")
        
        min_standards_coverage = self.config.quality_thresholds.get("minimum_standards_coverage", 0.3)
        standards_coverage = items_with_standards / max(total_items, 1)
        if standards_coverage < min_standards_coverage:
            warnings.append(f"Low FSANZ standard coverage: {standards_coverage:.1%} (expected: ≥{min_standards_coverage:.1%})")
            suggestions.append("Ensure prompt specifically requests FSANZ standard numbers")
        
        # Check for empty sections
        empty_sections = [section.title for section in checklist.sections if not section.items]
        if empty_sections:
            warnings.append(f"Empty sections: {', '.join(empty_sections[:3])}")
            if len(empty_sections) > 3:
                warnings.append(f"... and {len(empty_sections) - 3} more")
        
        # Quality score calculation
        quality_factors = {
            "section_completeness": min(1.0, total_sections / expected_sections),
            "item_density": min(1.0, total_items / min_items),
            "standards_coverage": standards_coverage,
            "critical_item_ratio": min(1.0, critical_items / max(total_items, 1) * 2)  # Expect ~50% critical
        }
        
        quality_score = sum(quality_factors.values()) / len(quality_factors)
        
        # Overall validity
        is_valid = len(errors) == 0 and quality_score >= self.config.quality_thresholds.get("minimum_quality_score", 0.6)
        
        return ValidationResult(
            is_valid=is_valid,
            quality_score=quality_score,
            warnings=warnings,
            errors=errors,
            suggestions=suggestions,
            recovery_attempted=False,
            statistics={
                "total_sections": total_sections,
                "total_items": total_items,
                "sections_with_items": sections_with_items,
                "critical_items": critical_items,
                "items_with_standards": items_with_standards,
                "quality_factors": quality_factors
            }
        )
    
    def _attempt_recovery(self, checklist: ComplianceChecklist, original_content: str, context: ParsingContext) -> ComplianceChecklist:
        """Attempt to recover from parsing failures."""
        parser_logger.logger.info("Attempting checklist recovery...")
        
        try:
            # Strategy 1: Re-parse with more lenient settings
            # This is a simplified recovery - in practice, you might implement more sophisticated strategies
            
            # For now, just ensure we have all expected sections (even if empty)
            expected_sections = self.config.section_config.expected_sections
            existing_titles = [section.title for section in checklist.sections]
            
            for i, expected_title in enumerate(expected_sections):
                if expected_title not in existing_titles:
                    # Add empty section
                    checklist.sections.append(ComplianceSection(
                        section_id=f"section_{i+1}",
                        title=expected_title,
                        items=[]
                    ))
            
            parser_logger.log_error_recovery("missing_sections", "add_empty_sections", True)
            return checklist
            
        except Exception as e:
            parser_logger.log_error_recovery("checklist_recovery", "general_recovery", False, str(e))
            return checklist


# Import required modules at the top
import re