"""
Enhanced data models for the improved compliance response parser.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum


class Priority(Enum):
    """Priority levels for compliance items."""
    CRITICAL = "critical"
    IMPORTANT = "important"
    STANDARD = "standard"


class ResponseFormat(Enum):
    """Detected response formats from AI."""
    MARKDOWN = "markdown"
    PLAIN_TEXT = "plain_text"
    MIXED = "mixed"
    UNKNOWN = "unknown"


@dataclass
class CleanedContent:
    """Represents cleaned and normalized response content."""
    content: str
    quality_score: float
    detected_format: ResponseFormat
    preprocessing_notes: List[str] = field(default_factory=list)
    original_length: int = 0
    cleaned_length: int = 0


@dataclass
class SectionData:
    """Represents extracted section data with metadata."""
    title: str
    content: str
    confidence_score: float
    extraction_method: str
    boundary_markers: Tuple[int, int]
    section_number: int
    is_complete: bool = True


@dataclass
class ParsedItem:
    """Represents a parsed compliance item with enhanced metadata."""
    raw_text: str
    structured_text: str
    details: List[str] = field(default_factory=list)
    standard_references: List[str] = field(default_factory=list)
    confidence_score: float = 0.0
    extraction_method: str = "default"
    has_limits: bool = False
    has_dates: bool = False
    has_testing_info: bool = False


@dataclass
class PriorityAnalysis:
    """Represents priority analysis results for a compliance item."""
    level: Priority
    score: float
    reasoning: List[str] = field(default_factory=list)
    keywords_matched: List[str] = field(default_factory=list)
    confidence: float = 0.0
    context_factors: Dict[str, float] = field(default_factory=dict)


@dataclass
class ValidationResult:
    """Represents validation results for parsed content."""
    is_valid: bool
    quality_score: float
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    recovery_attempted: bool = False
    statistics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SectionConfig:
    """Configuration for section extraction."""
    expected_sections: List[str] = field(default_factory=list)
    pattern_variants: Dict[str, List[str]] = field(default_factory=dict)
    fallback_strategies: List[str] = field(default_factory=list)
    confidence_thresholds: Dict[str, float] = field(default_factory=dict)
    section_aliases: Dict[str, List[str]] = field(default_factory=dict)


@dataclass
class PriorityRules:
    """Configuration for priority analysis."""
    critical_keywords: List[str] = field(default_factory=list)
    important_keywords: List[str] = field(default_factory=list)
    keyword_weights: Dict[str, float] = field(default_factory=dict)
    context_modifiers: Dict[str, float] = field(default_factory=dict)
    regulatory_importance: Dict[str, float] = field(default_factory=dict)
    priority_thresholds: Dict[str, float] = field(default_factory=dict)


@dataclass
class ParserConfig:
    """Main configuration for the enhanced parser."""
    section_config: SectionConfig = field(default_factory=SectionConfig)
    priority_rules: PriorityRules = field(default_factory=PriorityRules)
    quality_thresholds: Dict[str, float] = field(default_factory=dict)
    timeout_settings: Dict[str, int] = field(default_factory=dict)
    logging_config: Dict[str, Any] = field(default_factory=dict)
    enable_recovery: bool = True
    enable_caching: bool = True


@dataclass
class ParsingMetrics:
    """Metrics for parser performance monitoring."""
    total_processing_time: float = 0.0
    section_extraction_time: float = 0.0
    item_parsing_time: float = 0.0
    priority_analysis_time: float = 0.0
    validation_time: float = 0.0
    memory_usage_mb: float = 0.0
    sections_found: int = 0
    items_parsed: int = 0
    errors_encountered: int = 0
    recovery_attempts: int = 0


@dataclass
class ParsingContext:
    """Context information for parsing operations."""
    product_name: str
    session_id: str
    original_content_length: int
    parsing_start_time: float
    config: ParserConfig
    metrics: ParsingMetrics = field(default_factory=ParsingMetrics)
    debug_mode: bool = False


# Default configurations
DEFAULT_SECTION_CONFIG = SectionConfig(
    expected_sections=[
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
    ],
    confidence_thresholds={
        "high": 0.9,
        "medium": 0.7,
        "low": 0.5
    },
    fallback_strategies=[
        "fuzzy_matching",
        "keyword_search",
        "content_analysis"
    ]
)

DEFAULT_PRIORITY_RULES = PriorityRules(
    critical_keywords=[
        'critical', 'mandatory', 'required', 'must', 'shall', 'essential',
        'immediate', 'urgent', 'safety', 'hazard', 'risk', 'contamination',
        'pathogen', 'allergen', 'toxic', 'compliance checkpoint', 'legal requirement',
        'pregnancy warning', 'microbiological limit', 'maximum residue limit',
        'food act 2014', 'mpi requirement'
    ],
    important_keywords=[
        'important', 'significant', 'deadline', 'before production',
        'prior to', 'validation', 'verification', 'testing', 'analysis',
        'documentation', 'certification', 'approval', 'implementation date',
        'third-party', 'accredited laboratory', 'traceability', 'record keeping',
        'energy labelling', 'additive schedule', 'compositional requirement'
    ],
    keyword_weights={
        'mandatory': 1.0,
        'required': 0.9,
        'must': 0.9,
        'shall': 0.9,
        'critical': 1.0,
        'safety': 0.8,
        'legal': 0.9
    },
    priority_thresholds={
        'critical': 0.8,
        'important': 0.6,
        'standard': 0.0
    }
)

DEFAULT_PARSER_CONFIG = ParserConfig(
    section_config=DEFAULT_SECTION_CONFIG,
    priority_rules=DEFAULT_PRIORITY_RULES,
    quality_thresholds={
        "minimum_sections": 8,
        "minimum_items": 20,
        "minimum_standards_coverage": 0.3,
        "minimum_quality_score": 0.6
    },
    timeout_settings={
        "section_extraction": 30,
        "item_parsing": 60,
        "priority_analysis": 30,
        "validation": 15
    }
)