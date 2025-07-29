"""
Comprehensive logging infrastructure for the enhanced compliance parser.
"""
import logging
import time
import json
import traceback
import psutil
import os
from typing import Dict, Any, List, Optional
from contextlib import contextmanager
from models.parser_models import (
    ParsingContext, ParsingMetrics, ValidationResult, 
    PriorityAnalysis, SectionData, ParsedItem
)


class ParserLogger:
    """Enhanced logger for compliance parser operations."""
    
    def __init__(self, logger_name: str = "compliance_parser", log_level: str = "INFO"):
        """Initialize the parser logger."""
        self.logger = logging.getLogger(logger_name)
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Create formatter for structured logging
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        if not self.logger.handlers:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)
        
        self.start_times: Dict[str, float] = {}
        self.metrics_cache: Dict[str, Any] = {}
    
    def log_parsing_start(self, context: ParsingContext) -> None:
        """Log the start of parsing operation."""
        self.logger.info(
            f"🚀 Starting compliance parsing for '{context.product_name}' "
            f"(Session: {context.session_id[:8]}..., Content: {context.original_content_length} chars)"
        )
        
        if context.debug_mode:
            self.logger.debug(f"Parser configuration: {self._serialize_config(context.config)}")
    
    def log_content_preprocessing(self, original_length: int, cleaned_length: int, 
                                quality_score: float, detected_format: str, 
                                notes: List[str]) -> None:
        """Log content preprocessing results."""
        self.logger.info(
            f"📝 Content preprocessed: {original_length} → {cleaned_length} chars "
            f"(Quality: {quality_score:.2f}, Format: {detected_format})"
        )
        
        if notes:
            self.logger.debug(f"Preprocessing notes: {', '.join(notes)}")
    
    def log_section_extraction(self, sections_found: List[str], 
                             confidence_scores: Dict[str, float],
                             extraction_time: float) -> None:
        """Log section extraction results."""
        avg_confidence = sum(confidence_scores.values()) / len(confidence_scores) if confidence_scores else 0
        
        self.logger.info(
            f"📋 Extracted {len(sections_found)} sections in {extraction_time:.2f}s "
            f"(Avg confidence: {avg_confidence:.2f})"
        )
        
        # Log individual section confidence scores
        for section, confidence in confidence_scores.items():
            confidence_icon = "🟢" if confidence > 0.8 else "🟡" if confidence > 0.6 else "🔴"
            self.logger.debug(f"  {confidence_icon} {section}: {confidence:.2f}")
    
    def log_item_parsing(self, section: str, items_found: int, 
                        parsing_method: str, parsing_time: float) -> None:
        """Log item parsing results for a section."""
        self.logger.info(
            f"📄 Parsed {items_found} items from '{section}' "
            f"using {parsing_method} in {parsing_time:.2f}s"
        )
    
    def log_priority_analysis(self, item_id: str, priority: PriorityAnalysis) -> None:
        """Log priority analysis results."""
        priority_icon = "🔴" if priority.level.value == "critical" else "🟡" if priority.level.value == "important" else "⚪"
        
        self.logger.debug(
            f"{priority_icon} Item {item_id}: {priority.level.value} "
            f"(Score: {priority.score:.2f}, Confidence: {priority.confidence:.2f})"
        )
        
        if priority.keywords_matched:
            self.logger.debug(f"  Keywords: {', '.join(priority.keywords_matched[:3])}")
    
    def log_validation_results(self, results: ValidationResult) -> None:
        """Log validation results."""
        status_icon = "✅" if results.is_valid else "❌"
        
        self.logger.info(
            f"{status_icon} Validation complete: Quality {results.quality_score:.2f} "
            f"({len(results.warnings)} warnings, {len(results.errors)} errors)"
        )
        
        # Log warnings
        for warning in results.warnings:
            self.logger.warning(f"⚠️  {warning}")
        
        # Log errors
        for error in results.errors:
            self.logger.error(f"❌ {error}")
        
        # Log suggestions
        for suggestion in results.suggestions:
            self.logger.info(f"💡 {suggestion}")
    
    def log_error_recovery(self, error_type: str, recovery_method: str, 
                          success: bool, details: Optional[str] = None) -> None:
        """Log error recovery attempts."""
        status_icon = "🔧" if success else "💥"
        
        self.logger.warning(
            f"{status_icon} Recovery attempt for {error_type} using {recovery_method}: "
            f"{'Success' if success else 'Failed'}"
        )
        
        if details:
            self.logger.debug(f"Recovery details: {details}")
    
    def log_performance_metrics(self, metrics: ParsingMetrics) -> None:
        """Log performance metrics."""
        self.logger.info(
            f"📊 Performance: Total {metrics.total_processing_time:.2f}s "
            f"(Extract: {metrics.section_extraction_time:.2f}s, "
            f"Parse: {metrics.item_parsing_time:.2f}s, "
            f"Analyze: {metrics.priority_analysis_time:.2f}s)"
        )
        
        self.logger.info(
            f"📈 Results: {metrics.sections_found} sections, {metrics.items_parsed} items, "
            f"{metrics.errors_encountered} errors, {metrics.recovery_attempts} recoveries"
        )
        
        if metrics.memory_usage_mb > 0:
            self.logger.debug(f"💾 Memory usage: {metrics.memory_usage_mb:.1f} MB")
    
    def log_parsing_complete(self, context: ParsingContext, success: bool) -> None:
        """Log completion of parsing operation."""
        status_icon = "🎉" if success else "💥"
        
        self.logger.info(
            f"{status_icon} Parsing {'completed' if success else 'failed'} for "
            f"'{context.product_name}' in {context.metrics.total_processing_time:.2f}s"
        )
    
    def log_exception(self, operation: str, exception: Exception, 
                     context: Optional[Dict[str, Any]] = None) -> None:
        """Log exceptions with context."""
        self.logger.error(
            f"💥 Exception in {operation}: {type(exception).__name__}: {str(exception)}"
        )
        
        if context:
            self.logger.error(f"Context: {json.dumps(context, indent=2)}")
        
        # Log full traceback in debug mode
        self.logger.debug(f"Full traceback:\n{traceback.format_exc()}")
    
    @contextmanager
    def time_operation(self, operation_name: str):
        """Context manager for timing operations."""
        start_time = time.time()
        self.start_times[operation_name] = start_time
        
        try:
            yield
        finally:
            end_time = time.time()
            duration = end_time - start_time
            self.logger.debug(f"⏱️  {operation_name} took {duration:.3f}s")
            
            # Store timing for metrics
            self.metrics_cache[f"{operation_name}_time"] = duration
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        try:
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / 1024 / 1024
        except Exception:
            return 0.0
    
    def create_debug_dump(self, context: ParsingContext, 
                         additional_data: Optional[Dict[str, Any]] = None) -> str:
        """Create a debug dump for troubleshooting."""
        debug_data = {
            "timestamp": time.time(),
            "product_name": context.product_name,
            "session_id": context.session_id,
            "content_length": context.original_content_length,
            "config": self._serialize_config(context.config),
            "metrics": self._serialize_metrics(context.metrics),
            "memory_usage_mb": self.get_memory_usage()
        }
        
        if additional_data:
            debug_data.update(additional_data)
        
        debug_filename = f"parser_debug_{context.session_id[:8]}_{int(time.time())}.json"
        
        try:
            with open(debug_filename, 'w') as f:
                json.dump(debug_data, f, indent=2, default=str)
            
            self.logger.info(f"🐛 Debug dump created: {debug_filename}")
            return debug_filename
        except Exception as e:
            self.logger.error(f"Failed to create debug dump: {e}")
            return ""
    
    def _serialize_config(self, config) -> Dict[str, Any]:
        """Serialize parser config for logging."""
        return {
            "quality_thresholds": config.quality_thresholds,
            "timeout_settings": config.timeout_settings,
            "enable_recovery": config.enable_recovery,
            "enable_caching": config.enable_caching,
            "expected_sections": len(config.section_config.expected_sections),
            "critical_keywords": len(config.priority_rules.critical_keywords),
            "important_keywords": len(config.priority_rules.important_keywords)
        }
    
    def _serialize_metrics(self, metrics: ParsingMetrics) -> Dict[str, Any]:
        """Serialize metrics for logging."""
        return {
            "total_processing_time": metrics.total_processing_time,
            "section_extraction_time": metrics.section_extraction_time,
            "item_parsing_time": metrics.item_parsing_time,
            "priority_analysis_time": metrics.priority_analysis_time,
            "validation_time": metrics.validation_time,
            "memory_usage_mb": metrics.memory_usage_mb,
            "sections_found": metrics.sections_found,
            "items_parsed": metrics.items_parsed,
            "errors_encountered": metrics.errors_encountered,
            "recovery_attempts": metrics.recovery_attempts
        }


# Global logger instance
parser_logger = ParserLogger()


# Convenience functions
def log_parsing_start(context: ParsingContext) -> None:
    """Log parsing start."""
    parser_logger.log_parsing_start(context)


def log_parsing_complete(context: ParsingContext, success: bool) -> None:
    """Log parsing completion."""
    parser_logger.log_parsing_complete(context, success)


def log_exception(operation: str, exception: Exception, 
                 context: Optional[Dict[str, Any]] = None) -> None:
    """Log exception."""
    parser_logger.log_exception(operation, exception, context)


def time_operation(operation_name: str):
    """Time an operation."""
    return parser_logger.time_operation(operation_name)