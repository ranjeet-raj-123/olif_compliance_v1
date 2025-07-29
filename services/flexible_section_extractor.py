"""
Flexible section extractor with configuration-driven pattern matching.
"""
import re
import difflib
from typing import List, Dict, Any, Tuple, Optional
from models.parser_models import SectionData, SectionConfig, DEFAULT_SECTION_CONFIG
from utils.parser_logger import parser_logger, time_operation


class FlexibleSectionExtractor:
    """Enhanced section extractor with flexible pattern matching."""
    
    def __init__(self, config: SectionConfig = None):
        """Initialize the section extractor with configuration."""
        self.config = config or DEFAULT_SECTION_CONFIG
        self.compiled_patterns = self._compile_patterns()
        self.fuzzy_threshold = 0.6  # Minimum similarity for fuzzy matching
    
    def extract_sections(self, content: str) -> Dict[str, SectionData]:
        """
        Extract sections using flexible matching strategies.
        
        Args:
            content: Cleaned content to extract sections from
            
        Returns:
            Dictionary mapping section titles to SectionData objects
        """
        with time_operation("section_extraction"):
            sections = {}
            confidence_scores = {}
            
            # Try primary pattern matching first
            sections, confidence_scores = self._extract_with_patterns(content)
            
            # If we're missing sections, try fallback strategies
            missing_sections = [
                section for section in self.config.expected_sections 
                if section not in sections
            ]
            
            if missing_sections:
                parser_logger.logger.debug(f"Missing sections: {missing_sections}")
                
                # Try fuzzy matching for missing sections
                fuzzy_sections = self._extract_with_fuzzy_matching(content, missing_sections)
                sections.update(fuzzy_sections)
                
                # Update confidence scores
                for section_title, section_data in fuzzy_sections.items():
                    confidence_scores[section_title] = section_data.confidence_score
            
            # Final attempt: keyword-based extraction for still missing sections
            still_missing = [
                section for section in self.config.expected_sections 
                if section not in sections
            ]
            
            if still_missing:
                keyword_sections = self._extract_with_keywords(content, still_missing)
                sections.update(keyword_sections)
                
                for section_title, section_data in keyword_sections.items():
                    confidence_scores[section_title] = section_data.confidence_score
            
            # Log extraction results
            parser_logger.log_section_extraction(
                list(sections.keys()), 
                confidence_scores,
                0.0  # Time will be logged by time_operation
            )
            
            return sections
    
    def add_pattern_variant(self, section: str, pattern: str) -> None:
        """Add a new pattern variant for a section."""
        if section not in self.config.pattern_variants:
            self.config.pattern_variants[section] = []
        
        self.config.pattern_variants[section].append(pattern)
        
        # Recompile patterns
        self.compiled_patterns = self._compile_patterns()
    
    def _extract_with_patterns(self, content: str) -> Tuple[Dict[str, SectionData], Dict[str, float]]:
        """Extract sections using compiled regex patterns."""
        sections = {}
        confidence_scores = {}
        lines = content.split('\n')
        
        current_section = None
        current_content = []
        current_start = 0
        
        for line_num, line in enumerate(lines):
            line_stripped = line.strip()
            if not line_stripped:
                if current_section:
                    current_content.append(line)
                continue
            
            # Check if this line matches any section pattern
            matched_section, confidence, method = self._match_section_patterns(line_stripped)
            
            if matched_section:
                # Save previous section if exists
                if current_section and current_content:
                    section_content = '\n'.join(current_content).strip()
                    if section_content:  # Only add non-empty sections
                        sections[current_section] = SectionData(
                            title=current_section,
                            content=section_content,
                            confidence_score=confidence_scores.get(current_section, 0.8),
                            extraction_method="pattern_matching",
                            boundary_markers=(current_start, line_num),
                            section_number=self._get_section_number(current_section),
                            is_complete=True
                        )
                
                # Start new section
                current_section = matched_section
                current_content = []
                current_start = line_num
                confidence_scores[matched_section] = confidence
                
                parser_logger.logger.debug(
                    f"Found section '{matched_section}' at line {line_num} "
                    f"(confidence: {confidence:.2f}, method: {method})"
                )
            
            elif current_section:
                # Add line to current section
                current_content.append(line)
        
        # Don't forget the last section
        if current_section and current_content:
            section_content = '\n'.join(current_content).strip()
            if section_content:
                sections[current_section] = SectionData(
                    title=current_section,
                    content=section_content,
                    confidence_score=confidence_scores.get(current_section, 0.8),
                    extraction_method="pattern_matching",
                    boundary_markers=(current_start, len(lines)),
                    section_number=self._get_section_number(current_section),
                    is_complete=True
                )
        
        return sections, confidence_scores
    
    def _extract_with_fuzzy_matching(self, content: str, missing_sections: List[str]) -> Dict[str, SectionData]:
        """Extract missing sections using fuzzy string matching."""
        sections = {}
        lines = content.split('\n')
        
        for section_title in missing_sections:
            best_match = None
            best_score = 0.0
            best_line_num = -1
            
            # Look for fuzzy matches in lines that look like headers
            for line_num, line in enumerate(lines):
                line_stripped = line.strip()
                
                # Skip lines that don't look like headers
                if not self._looks_like_header(line_stripped):
                    continue
                
                # Clean the line for comparison
                clean_line = self._clean_for_comparison(line_stripped)
                clean_section = self._clean_for_comparison(section_title)
                
                # Calculate similarity
                similarity = difflib.SequenceMatcher(None, clean_line, clean_section).ratio()
                
                if similarity > best_score and similarity >= self.fuzzy_threshold:
                    best_match = line_stripped
                    best_score = similarity
                    best_line_num = line_num
            
            if best_match and best_line_num >= 0:
                # Extract content for this section
                section_content = self._extract_section_content(lines, best_line_num)
                
                if section_content.strip():
                    sections[section_title] = SectionData(
                        title=section_title,
                        content=section_content,
                        confidence_score=best_score,
                        extraction_method="fuzzy_matching",
                        boundary_markers=(best_line_num, best_line_num + len(section_content.split('\n'))),
                        section_number=self._get_section_number(section_title),
                        is_complete=best_score > 0.8
                    )
                    
                    parser_logger.logger.debug(
                        f"Fuzzy matched '{section_title}' with '{best_match}' "
                        f"(similarity: {best_score:.2f})"
                    )
        
        return sections
    
    def _extract_with_keywords(self, content: str, missing_sections: List[str]) -> Dict[str, SectionData]:
        """Extract missing sections using keyword-based search."""
        sections = {}
        
        for section_title in missing_sections:
            keywords = self._get_section_keywords(section_title)
            
            if not keywords:
                continue
            
            # Find content blocks that contain multiple keywords
            content_blocks = self._find_keyword_blocks(content, keywords)
            
            if content_blocks:
                # Use the best matching block
                best_block = max(content_blocks, key=lambda x: x['score'])
                
                if best_block['score'] >= 0.3:  # Minimum keyword match threshold
                    sections[section_title] = SectionData(
                        title=section_title,
                        content=best_block['content'],
                        confidence_score=best_block['score'],
                        extraction_method="keyword_matching",
                        boundary_markers=best_block['boundaries'],
                        section_number=self._get_section_number(section_title),
                        is_complete=best_block['score'] > 0.6
                    )
                    
                    parser_logger.logger.debug(
                        f"Keyword matched '{section_title}' "
                        f"(score: {best_block['score']:.2f})"
                    )
        
        return sections
    
    def _match_section_patterns(self, line: str) -> Tuple[Optional[str], float, str]:
        """Match a line against section patterns."""
        best_match = None
        best_confidence = 0.0
        best_method = "none"
        
        # Try exact pattern matches first
        for section_idx, section_title in enumerate(self.config.expected_sections):
            section_number = section_idx + 1
            
            # Try different pattern formats
            patterns_to_try = [
                rf'^\s*#{{0,3}}\s*{section_number}\.?\s*{re.escape(section_title)}.*$',
                rf'^\s*{section_number}\.?\s*{re.escape(section_title)}.*$',
                rf'^\s*#{{1,3}}\s*{re.escape(section_title)}.*$'
            ]
            
            # Add pattern variants if configured
            if section_title in self.config.pattern_variants:
                for variant in self.config.pattern_variants[section_title]:
                    patterns_to_try.extend([
                        rf'^\s*#{{0,3}}\s*{section_number}\.?\s*{re.escape(variant)}.*$',
                        rf'^\s*{section_number}\.?\s*{re.escape(variant)}.*$',
                        rf'^\s*#{{1,3}}\s*{re.escape(variant)}.*$'
                    ])
            
            for pattern in patterns_to_try:
                try:
                    if re.match(pattern, line, re.IGNORECASE):
                        confidence = 0.95 if str(section_number) in line else 0.85
                        if confidence > best_confidence:
                            best_match = section_title
                            best_confidence = confidence
                            best_method = "exact_pattern"
                except re.error:
                    continue
        
        return best_match, best_confidence, best_method
    
    def _looks_like_header(self, line: str) -> bool:
        """Check if a line looks like a section header."""
        # Check for common header patterns
        header_patterns = [
            r'^\s*#{1,6}\s+',           # Markdown headers
            r'^\s*\d+\.?\s+[A-Z]',      # Numbered headers
            r'^[A-Z][A-Za-z\s-]+:?\s*$', # Title case headers
            r'^\s*[A-Z\s-]{10,}\s*$'    # All caps headers
        ]
        
        return any(re.match(pattern, line) for pattern in header_patterns)
    
    def _clean_for_comparison(self, text: str) -> str:
        """Clean text for fuzzy comparison."""
        # Remove common prefixes and formatting
        text = re.sub(r'^\s*#{1,6}\s*', '', text)
        text = re.sub(r'^\s*\d+\.?\s*', '', text)
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.lower().strip()
    
    def _extract_section_content(self, lines: List[str], start_line: int) -> str:
        """Extract content for a section starting at the given line."""
        content_lines = []
        
        # Start from the line after the header
        for i in range(start_line + 1, len(lines)):
            line = lines[i]
            
            # Stop if we hit another section header
            if self._looks_like_header(line.strip()) and self._match_section_patterns(line.strip())[0]:
                break
            
            content_lines.append(line)
        
        return '\n'.join(content_lines)
    
    def _get_section_keywords(self, section_title: str) -> List[str]:
        """Get keywords for a section based on its title."""
        keyword_map = {
            "Applicable FSANZ Food Standards Code": ["fsanz", "standard", "code", "applicable"],
            "Compositional Requirements": ["compositional", "composition", "ingredient", "formulation"],
            "Labelling Requirements": ["labelling", "labeling", "label", "declaration"],
            "Food Additive Schedules": ["additive", "schedule", "permitted", "e-number"],
            "Safety Standards": ["safety", "microbiological", "chemical", "contamination"],
            "Manufacturing Requirements": ["manufacturing", "processing", "production", "haccp"],
            "Packaging Compliance": ["packaging", "container", "material", "migration"],
            "New Zealand-specific Requirements": ["new zealand", "mpi", "nz", "zealand"],
            "Testing and Verification": ["testing", "verification", "analysis", "laboratory"],
            "Record Keeping and Traceability": ["record", "traceability", "documentation", "keeping"]
        }
        
        return keyword_map.get(section_title, [])
    
    def _find_keyword_blocks(self, content: str, keywords: List[str]) -> List[Dict[str, Any]]:
        """Find content blocks that contain multiple keywords."""
        lines = content.split('\n')
        blocks = []
        
        # Look for blocks of text that contain multiple keywords
        for i in range(len(lines)):
            # Consider blocks of 10-50 lines
            for block_size in [10, 20, 30, 50]:
                if i + block_size > len(lines):
                    continue
                
                block_content = '\n'.join(lines[i:i + block_size])
                block_lower = block_content.lower()
                
                # Count keyword matches
                keyword_matches = sum(1 for keyword in keywords if keyword.lower() in block_lower)
                
                if keyword_matches >= 2:  # At least 2 keywords
                    score = keyword_matches / len(keywords)
                    blocks.append({
                        'content': block_content,
                        'score': score,
                        'boundaries': (i, i + block_size),
                        'keyword_matches': keyword_matches
                    })
        
        return blocks
    
    def _get_section_number(self, section_title: str) -> int:
        """Get the section number for a given section title."""
        try:
            return self.config.expected_sections.index(section_title) + 1
        except ValueError:
            return 0
    
    def _compile_patterns(self) -> Dict[str, List[re.Pattern]]:
        """Compile regex patterns for all sections."""
        patterns = {}
        
        for section_title in self.config.expected_sections:
            section_patterns = []
            section_number = self._get_section_number(section_title)
            
            # Base patterns
            base_patterns = [
                rf'^\s*#{{0,3}}\s*{section_number}\.?\s*{re.escape(section_title)}.*$',
                rf'^\s*{section_number}\.?\s*{re.escape(section_title)}.*$',
                rf'^\s*#{{1,3}}\s*{re.escape(section_title)}.*$'
            ]
            
            for pattern_str in base_patterns:
                try:
                    section_patterns.append(re.compile(pattern_str, re.IGNORECASE))
                except re.error:
                    continue
            
            # Add variant patterns
            if section_title in self.config.pattern_variants:
                for variant in self.config.pattern_variants[section_title]:
                    variant_patterns = [
                        rf'^\s*#{{0,3}}\s*{section_number}\.?\s*{re.escape(variant)}.*$',
                        rf'^\s*{section_number}\.?\s*{re.escape(variant)}.*$',
                        rf'^\s*#{{1,3}}\s*{re.escape(variant)}.*$'
                    ]
                    
                    for pattern_str in variant_patterns:
                        try:
                            section_patterns.append(re.compile(pattern_str, re.IGNORECASE))
                        except re.error:
                            continue
            
            patterns[section_title] = section_patterns
        
        return patterns