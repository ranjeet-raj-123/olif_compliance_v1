"""
Enhanced content preprocessor for compliance response parsing.
"""
import re
import unicodedata
from typing import List, Dict, Any, Tuple
from models.parser_models import CleanedContent, ResponseFormat
from utils.parser_logger import parser_logger, time_operation


class ContentPreprocessor:
    """Enhanced preprocessor for cleaning and normalizing AI responses."""
    
    def __init__(self):
        """Initialize the content preprocessor."""
        self.markdown_patterns = self._compile_markdown_patterns()
        self.quality_indicators = self._compile_quality_indicators()
        self.noise_patterns = self._compile_noise_patterns()
    
    def clean_response(self, content: str) -> CleanedContent:
        """
        Clean and normalize response content with multiple strategies.
        
        Args:
            content: Raw response content from AI
            
        Returns:
            CleanedContent with cleaned text and metadata
        """
        with time_operation("content_preprocessing"):
            original_length = len(content)
            preprocessing_notes = []
            
            # Detect format first
            detected_format = self._detect_format(content)
            preprocessing_notes.append(f"Detected format: {detected_format.value}")
            
            # Apply cleaning strategies based on format
            cleaned_content = content
            
            # 1. Remove unwanted sections
            cleaned_content, removed_sections = self._remove_unwanted_sections(cleaned_content)
            if removed_sections:
                preprocessing_notes.extend([f"Removed: {section}" for section in removed_sections])
            
            # 2. Normalize encoding and characters
            cleaned_content = self._normalize_encoding(cleaned_content)
            
            # 3. Clean markdown formatting
            if detected_format in [ResponseFormat.MARKDOWN, ResponseFormat.MIXED]:
                cleaned_content = self._clean_markdown(cleaned_content)
                preprocessing_notes.append("Applied markdown cleaning")
            
            # 4. Normalize whitespace and line endings
            cleaned_content = self._normalize_whitespace(cleaned_content)
            
            # 5. Remove noise patterns
            cleaned_content, noise_removed = self._remove_noise_patterns(cleaned_content)
            if noise_removed:
                preprocessing_notes.append(f"Removed {noise_removed} noise patterns")
            
            # 6. Validate and repair structure
            cleaned_content = self._repair_structure(cleaned_content)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(cleaned_content, original_length)
            
            cleaned_length = len(cleaned_content)
            
            parser_logger.log_content_preprocessing(
                original_length, cleaned_length, quality_score, 
                detected_format.value, preprocessing_notes
            )
            
            return CleanedContent(
                content=cleaned_content,
                quality_score=quality_score,
                detected_format=detected_format,
                preprocessing_notes=preprocessing_notes,
                original_length=original_length,
                cleaned_length=cleaned_length
            )
    
    def assess_quality(self, content: str) -> Dict[str, Any]:
        """
        Assess the quality and completeness of response content.
        
        Args:
            content: Content to assess
            
        Returns:
            Dictionary with quality metrics
        """
        metrics = {
            "length_score": self._assess_length(content),
            "structure_score": self._assess_structure(content),
            "completeness_score": self._assess_completeness(content),
            "clarity_score": self._assess_clarity(content),
            "overall_score": 0.0
        }
        
        # Calculate weighted overall score
        weights = {
            "length_score": 0.2,
            "structure_score": 0.3,
            "completeness_score": 0.3,
            "clarity_score": 0.2
        }
        
        metrics["overall_score"] = sum(
            metrics[key] * weight for key, weight in weights.items()
        )
        
        return metrics
    
    def _detect_format(self, content: str) -> ResponseFormat:
        """Detect the format of the response content."""
        markdown_indicators = 0
        plain_text_indicators = 0
        
        # Check for markdown patterns
        if re.search(r'^#{1,6}\s+', content, re.MULTILINE):
            markdown_indicators += 2
        if re.search(r'\*\*.*?\*\*', content):
            markdown_indicators += 1
        if re.search(r'^\s*[-*+]\s+', content, re.MULTILINE):
            markdown_indicators += 1
        if re.search(r'^\s*\d+\.\s+', content, re.MULTILINE):
            markdown_indicators += 1
        
        # Check for plain text patterns
        if re.search(r'^\d+\.\s+[A-Z]', content, re.MULTILINE):
            plain_text_indicators += 1
        if not re.search(r'[#*_`]', content):
            plain_text_indicators += 1
        
        if markdown_indicators > plain_text_indicators:
            return ResponseFormat.MARKDOWN
        elif plain_text_indicators > markdown_indicators:
            return ResponseFormat.PLAIN_TEXT
        elif markdown_indicators > 0 and plain_text_indicators > 0:
            return ResponseFormat.MIXED
        else:
            return ResponseFormat.UNKNOWN
    
    def _remove_unwanted_sections(self, content: str) -> Tuple[str, List[str]]:
        """Remove unwanted sections from the content."""
        removed_sections = []
        
        # Remove regulatory assessment sections
        pattern = r'<regulatory_assessment>.*?</regulatory_assessment>'
        if re.search(pattern, content, re.DOTALL):
            content = re.sub(pattern, '', content, flags=re.DOTALL)
            removed_sections.append("regulatory_assessment")
        
        # Remove XML-like tags
        pattern = r'<[^>]+>.*?</[^>]+>'
        matches = re.findall(pattern, content, re.DOTALL)
        if matches:
            content = re.sub(pattern, '', content, flags=re.DOTALL)
            removed_sections.append(f"{len(matches)} XML sections")
        
        # Remove disclaimer sections
        disclaimer_patterns = [
            r'(?i)disclaimer:.*?(?=\n\n|\n#|\nSection|\Z)',
            r'(?i)note:.*?(?=\n\n|\n#|\nSection|\Z)',
            r'(?i)important:.*?this is not legal advice.*?(?=\n\n|\n#|\nSection|\Z)'
        ]
        
        for pattern in disclaimer_patterns:
            if re.search(pattern, content, re.DOTALL):
                content = re.sub(pattern, '', content, flags=re.DOTALL)
                removed_sections.append("disclaimer")
        
        return content, removed_sections
    
    def _normalize_encoding(self, content: str) -> str:
        """Normalize encoding and special characters."""
        # Normalize unicode characters
        content = unicodedata.normalize('NFKC', content)
        
        # Replace common problematic characters
        replacements = {
            '"': '"',
            '"': '"',
            ''': "'",
            ''': "'",
            '–': '-',
            '—': '-',
            '…': '...',
            '°': ' degrees',
            '±': '+/-'
        }
        
        for old, new in replacements.items():
            content = content.replace(old, new)
        
        return content
    
    def _clean_markdown(self, content: str) -> str:
        """Clean and normalize markdown formatting."""
        # Normalize header levels (convert ### to ##)
        content = re.sub(r'^#{4,6}\s+', '## ', content, flags=re.MULTILINE)
        
        # Clean up bold/italic formatting
        content = re.sub(r'\*\*\*(.+?)\*\*\*', r'**\1**', content)  # Triple to double
        content = re.sub(r'__(.+?)__', r'**\1**', content)  # Underscore to asterisk
        
        # Normalize list formatting
        content = re.sub(r'^\s*[*+-]\s+', '- ', content, flags=re.MULTILINE)
        
        # Clean up code blocks
        content = re.sub(r'```[a-zA-Z]*\n(.*?)\n```', r'\1', content, flags=re.DOTALL)
        content = re.sub(r'`([^`]+)`', r'\1', content)
        
        return content
    
    def _normalize_whitespace(self, content: str) -> str:
        """Normalize whitespace and line endings."""
        # Convert all line endings to \n
        content = re.sub(r'\r\n|\r', '\n', content)
        
        # Remove trailing whitespace from lines
        content = re.sub(r'[ \t]+$', '', content, flags=re.MULTILINE)
        
        # Normalize multiple blank lines to maximum 2
        content = re.sub(r'\n\s*\n\s*\n+', '\n\n', content)
        
        # Remove leading/trailing whitespace
        content = content.strip()
        
        return content
    
    def _remove_noise_patterns(self, content: str) -> Tuple[str, int]:
        """Remove noise patterns from content."""
        noise_count = 0
        
        # Remove repeated characters (more than 3 in a row)
        pattern = r'(.)\1{3,}'
        matches = len(re.findall(pattern, content))
        if matches:
            content = re.sub(pattern, r'\1\1\1', content)
            noise_count += matches
        
        # Remove excessive punctuation
        pattern = r'[!?]{3,}'
        matches = len(re.findall(pattern, content))
        if matches:
            content = re.sub(pattern, '!', content)
            noise_count += matches
        
        # Remove placeholder text
        placeholders = [
            r'\[.*?placeholder.*?\]',
            r'\[.*?insert.*?\]',
            r'\[.*?add.*?\]',
            r'\[.*?fill.*?\]'
        ]
        
        for pattern in placeholders:
            matches = len(re.findall(pattern, content, re.IGNORECASE))
            if matches:
                content = re.sub(pattern, '', content, flags=re.IGNORECASE)
                noise_count += matches
        
        return content, noise_count
    
    def _repair_structure(self, content: str) -> str:
        """Repair structural issues in the content."""
        # Ensure sections have proper spacing
        content = re.sub(r'(^##?\s+.+)(\n)([^\n#])', r'\1\n\n\3', content, flags=re.MULTILINE)
        
        # Fix checkbox formatting
        content = re.sub(r'^\s*\[\s*\]\s*', '[ ] ', content, flags=re.MULTILINE)
        content = re.sub(r'^\s*\[x\]\s*', '[x] ', content, flags=re.MULTILINE)
        
        # Ensure numbered lists have consistent formatting
        content = re.sub(r'^\s*(\d+)\.\s+', r'\1. ', content, flags=re.MULTILINE)
        
        return content
    
    def _calculate_quality_score(self, content: str, original_length: int) -> float:
        """Calculate overall quality score for the cleaned content."""
        scores = []
        
        # Length preservation score (penalize excessive reduction)
        length_ratio = len(content) / max(original_length, 1)
        length_score = min(1.0, length_ratio) if length_ratio > 0.5 else length_ratio * 2
        scores.append(length_score * 0.2)
        
        # Structure score
        structure_score = self._assess_structure(content)
        scores.append(structure_score * 0.3)
        
        # Completeness score
        completeness_score = self._assess_completeness(content)
        scores.append(completeness_score * 0.3)
        
        # Clarity score
        clarity_score = self._assess_clarity(content)
        scores.append(clarity_score * 0.2)
        
        return sum(scores)
    
    def _assess_length(self, content: str) -> float:
        """Assess content length appropriateness."""
        length = len(content)
        
        if length < 1000:
            return 0.3  # Too short
        elif length < 3000:
            return 0.7  # Adequate
        elif length < 8000:
            return 1.0  # Good
        elif length < 15000:
            return 0.9  # Very good but getting long
        else:
            return 0.7  # Too long
    
    def _assess_structure(self, content: str) -> float:
        """Assess structural quality of content."""
        score = 0.0
        
        # Check for section headers
        section_headers = len(re.findall(r'^##?\s+\d+\.', content, re.MULTILINE))
        if section_headers >= 8:
            score += 0.3
        elif section_headers >= 5:
            score += 0.2
        elif section_headers >= 3:
            score += 0.1
        
        # Check for list items
        list_items = len(re.findall(r'^\s*[-*+]\s+|\[\s*\]\s+', content, re.MULTILINE))
        if list_items >= 20:
            score += 0.3
        elif list_items >= 10:
            score += 0.2
        elif list_items >= 5:
            score += 0.1
        
        # Check for numbered items
        numbered_items = len(re.findall(r'^\s*\d+\.\s+', content, re.MULTILINE))
        if numbered_items >= 10:
            score += 0.2
        elif numbered_items >= 5:
            score += 0.1
        
        # Check for consistent formatting
        if re.search(r'^\s*\[\s*\]\s+', content, re.MULTILINE):
            score += 0.2  # Has checkboxes
        
        return min(1.0, score)
    
    def _assess_completeness(self, content: str) -> float:
        """Assess completeness of content."""
        score = 0.0
        
        # Check for expected section keywords
        expected_keywords = [
            'fsanz', 'standard', 'requirement', 'compliance', 'labelling',
            'safety', 'manufacturing', 'testing', 'verification', 'record'
        ]
        
        found_keywords = sum(1 for keyword in expected_keywords 
                           if re.search(keyword, content, re.IGNORECASE))
        score += (found_keywords / len(expected_keywords)) * 0.4
        
        # Check for specific compliance elements
        compliance_elements = [
            r'standard\s+\d+\.\d+',  # FSANZ standards
            r'limit[:\s]',           # Limits
            r'test[ing]*[:\s]',      # Testing
            r'deadline[:\s]',        # Deadlines
            r'implement[ation]*[:\s]' # Implementation
        ]
        
        found_elements = sum(1 for pattern in compliance_elements 
                           if re.search(pattern, content, re.IGNORECASE))
        score += (found_elements / len(compliance_elements)) * 0.3
        
        # Check for detailed descriptions
        detailed_items = len(re.findall(r'[-*]\s+.{50,}', content))
        if detailed_items >= 15:
            score += 0.3
        elif detailed_items >= 10:
            score += 0.2
        elif detailed_items >= 5:
            score += 0.1
        
        return min(1.0, score)
    
    def _assess_clarity(self, content: str) -> float:
        """Assess clarity and readability of content."""
        score = 0.0
        
        # Check average sentence length (shorter is clearer)
        sentences = re.split(r'[.!?]+', content)
        if sentences:
            avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
            if avg_sentence_length < 15:
                score += 0.3
            elif avg_sentence_length < 25:
                score += 0.2
            elif avg_sentence_length < 35:
                score += 0.1
        
        # Check for clear action items
        action_patterns = [
            r'must\s+\w+', r'shall\s+\w+', r'required\s+to',
            r'ensure\s+\w+', r'verify\s+\w+', r'test\s+\w+'
        ]
        
        action_items = sum(len(re.findall(pattern, content, re.IGNORECASE)) 
                          for pattern in action_patterns)
        if action_items >= 10:
            score += 0.3
        elif action_items >= 5:
            score += 0.2
        elif action_items >= 2:
            score += 0.1
        
        # Check for specific details (numbers, dates, references)
        specific_details = len(re.findall(r'\d+(?:\.\d+)?(?:\s*%|mg/kg|ppm|°C)', content))
        if specific_details >= 5:
            score += 0.2
        elif specific_details >= 2:
            score += 0.1
        
        # Penalize excessive jargon or complexity
        complex_words = len(re.findall(r'\w{12,}', content))
        total_words = len(content.split())
        if total_words > 0:
            complexity_ratio = complex_words / total_words
            if complexity_ratio < 0.05:
                score += 0.2
            elif complexity_ratio < 0.1:
                score += 0.1
        
        return min(1.0, score)
    
    def _compile_markdown_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for markdown detection."""
        return {
            'headers': re.compile(r'^#{1,6}\s+', re.MULTILINE),
            'bold': re.compile(r'\*\*.*?\*\*'),
            'italic': re.compile(r'\*.*?\*'),
            'lists': re.compile(r'^\s*[-*+]\s+', re.MULTILINE),
            'numbered': re.compile(r'^\s*\d+\.\s+', re.MULTILINE),
            'code': re.compile(r'`.*?`'),
            'links': re.compile(r'\[.*?\]\(.*?\)')
        }
    
    def _compile_quality_indicators(self) -> Dict[str, List[str]]:
        """Compile quality indicator patterns."""
        return {
            'high_quality': [
                'specific', 'detailed', 'comprehensive', 'thorough',
                'standard', 'requirement', 'compliance', 'verification'
            ],
            'low_quality': [
                'placeholder', 'example', 'sample', 'template',
                'insert', 'add', 'fill', 'replace'
            ]
        }
    
    def _compile_noise_patterns(self) -> List[re.Pattern]:
        """Compile patterns for noise detection."""
        return [
            re.compile(r'(.)\1{3,}'),  # Repeated characters
            re.compile(r'[!?]{3,}'),   # Excessive punctuation
            re.compile(r'\[.*?placeholder.*?\]', re.IGNORECASE),
            re.compile(r'\[.*?insert.*?\]', re.IGNORECASE),
            re.compile(r'\[.*?add.*?\]', re.IGNORECASE),
            re.compile(r'\[.*?fill.*?\]', re.IGNORECASE)
        ]