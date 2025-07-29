"""
PDF export service for compliance checklists.
"""
import io
import logging
from datetime import datetime
from typing import BinaryIO, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, 
    PageBreak, KeepTogether
)
from reportlab.platypus.flowables import HRFlowable
from models.compliance import ComplianceChecklist, ComplianceSection, ComplianceItem

logger = logging.getLogger(__name__)


class PDFExportService:
    """Service for exporting compliance checklists to PDF format."""
    
    def __init__(self):
        """Initialize PDF export service."""
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
        
    def _setup_custom_styles(self):
        """Set up custom paragraph styles for the PDF."""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=20,
            spaceAfter=30,
            textColor=colors.HexColor('#2563eb'),
            alignment=1  # Center alignment
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading1'],
            fontSize=14,
            spaceBefore=20,
            spaceAfter=12,
            textColor=colors.HexColor('#1e293b'),
            borderWidth=1,
            borderColor=colors.HexColor('#e2e8f0'),
            borderPadding=8,
            backColor=colors.HexColor('#f8fafc')
        ))
        
        # Item header style
        self.styles.add(ParagraphStyle(
            name='ItemHeader',
            parent=self.styles['Heading2'],
            fontSize=11,
            spaceBefore=10,
            spaceAfter=6,
            textColor=colors.HexColor('#374151'),
            fontName='Helvetica-Bold'
        ))
        
        # Item detail style
        self.styles.add(ParagraphStyle(
            name='ItemDetail',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceBefore=3,
            spaceAfter=3,
            leftIndent=20,
            textColor=colors.HexColor('#6b7280')
        ))
        
        # Critical item style
        self.styles.add(ParagraphStyle(
            name='CriticalItem',
            parent=self.styles['ItemHeader'],
            textColor=colors.HexColor('#dc2626'),
            borderWidth=1,
            borderColor=colors.HexColor('#fecaca'),
            borderPadding=4,
            backColor=colors.HexColor('#fef2f2')
        ))
        
        # Footer style
        self.styles.add(ParagraphStyle(
            name='Footer',
            parent=self.styles['Normal'],
            fontSize=8,
            textColor=colors.HexColor('#9ca3af'),
            alignment=1  # Center alignment
        ))

    def export_checklist_to_pdf(self, checklist: ComplianceChecklist) -> BinaryIO:
        """
        Export compliance checklist to PDF format.
        
        Args:
            checklist: ComplianceChecklist to export
            
        Returns:
            BinaryIO: PDF file as bytes buffer
        """
        logger.info(f"Exporting checklist to PDF for product: {checklist.product_name}")
        
        # Create PDF buffer
        buffer = io.BytesIO()
        
        # Create PDF document
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # Build PDF content
        story = []
        
        # Add header
        story.extend(self._create_header(checklist))
        
        # Add summary table
        story.extend(self._create_summary_table(checklist))
        
        # Add sections
        for section in checklist.sections:
            story.extend(self._create_section_content(section))
        
        # Add footer
        story.extend(self._create_footer())
        
        # Build PDF
        try:
            doc.build(story)
            buffer.seek(0)
            logger.info("PDF export completed successfully")
            return buffer
        except Exception as e:
            logger.error(f"Failed to build PDF: {str(e)}")
            raise Exception(f"PDF generation failed: {str(e)}")

    def _create_header(self, checklist: ComplianceChecklist) -> list:
        """Create PDF header with title and product information."""
        content = []
        
        # Main title
        title = Paragraph(
            f"FSANZ Compliance Checklist<br/>{checklist.product_name}",
            self.styles['CustomTitle']
        )
        content.append(title)
        content.append(Spacer(1, 20))
        
        # Product information table
        product_info = [
            ['Product Name:', checklist.product_name],
            ['Generated:', checklist.generated_at.strftime('%Y-%m-%d %H:%M:%S')],
            ['Session ID:', checklist.session_id],
            ['Overall Completion:', f"{checklist.overall_completion:.1f}%"]
        ]
        
        info_table = Table(product_info, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#374151')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb')),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#f9fafb')])
        ]))
        
        content.append(info_table)
        content.append(Spacer(1, 30))
        
        return content

    def _create_summary_table(self, checklist: ComplianceChecklist) -> list:
        """Create summary table showing section completion status."""
        content = []
        
        # Summary title
        summary_title = Paragraph("Compliance Summary", self.styles['SectionHeader'])
        content.append(summary_title)
        
        # Create summary data
        summary_data = [['Section', 'Items', 'Completed', 'Progress']]
        
        for section in checklist.sections:
            total_items = len(section.items)
            completed_items = sum(1 for item in section.items if item.completed)
            progress = f"{section.completion_percentage:.1f}%"
            
            summary_data.append([
                section.title,
                str(total_items),
                f"{completed_items}/{total_items}",
                progress
            ])
        
        # Add total row
        total_items = sum(len(section.items) for section in checklist.sections)
        total_completed = sum(
            sum(1 for item in section.items if item.completed) 
            for section in checklist.sections
        )
        
        summary_data.append([
            'TOTAL',
            str(total_items),
            f"{total_completed}/{total_items}",
            f"{checklist.overall_completion:.1f}%"
        ])
        
        # Create table
        summary_table = Table(summary_data, colWidths=[3*inch, 0.8*inch, 1*inch, 1*inch])
        summary_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            
            # Data rows
            ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -2), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f9fafb')]),
            
            # Total row
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f3f4f6')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 10),
            
            # General styling
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb'))
        ]))
        
        content.append(summary_table)
        content.append(Spacer(1, 30))
        content.append(PageBreak())
        
        return content

    def _create_section_content(self, section: ComplianceSection) -> list:
        """Create content for a single compliance section."""
        content = []
        
        # Section header
        section_title = f"{section.title} ({len(section.items)} items, {section.completion_percentage:.1f}% complete)"
        header = Paragraph(section_title, self.styles['SectionHeader'])
        content.append(header)
        
        if not section.items:
            no_items = Paragraph("No compliance items in this section.", self.styles['Normal'])
            content.append(no_items)
            content.append(Spacer(1, 20))
            return content
        
        # Section items
        for item in section.items:
            item_content = self._create_item_content(item)
            # Use KeepTogether to avoid breaking items across pages
            content.append(KeepTogether(item_content))
        
        content.append(Spacer(1, 20))
        return content

    def _create_item_content(self, item: ComplianceItem) -> list:
        """Create content for a single compliance item."""
        content = []
        
        # Checkbox and requirement
        checkbox = "☑" if item.completed else "☐"
        style = self.styles['CriticalItem'] if item.is_critical else self.styles['ItemHeader']
        
        requirement_text = f"{checkbox} {item.requirement}"
        if item.standard_number != "N/A":
            requirement_text = f"{checkbox} <b>Standard {item.standard_number}:</b> {item.requirement}"
        
        requirement = Paragraph(requirement_text, style)
        content.append(requirement)
        
        # Description (if different from requirement)
        if item.description and item.description.strip() != item.requirement.strip():
            # Split description into lines and format
            desc_lines = item.description.split('\n')
            for line in desc_lines[1:]:  # Skip first line as it's usually the requirement
                if line.strip():
                    desc_para = Paragraph(f"• {line.strip()}", self.styles['ItemDetail'])
                    content.append(desc_para)
        
        # Additional details
        details = []
        if item.limits:
            details.append(f"<b>Limits:</b> {item.limits}")
        if item.testing_method:
            details.append(f"<b>Testing Method:</b> {item.testing_method}")
        if item.implementation_date:
            details.append(f"<b>Implementation:</b> {item.implementation_date}")
        
        for detail in details:
            detail_para = Paragraph(detail, self.styles['ItemDetail'])
            content.append(detail_para)
        
        content.append(Spacer(1, 8))
        return content

    def _create_footer(self) -> list:
        """Create PDF footer."""
        content = []
        
        # Horizontal line
        content.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e5e7eb')))
        content.append(Spacer(1, 10))
        
        # Footer text
        footer_text = f"""
        Generated by olif.ai Compliance Module on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
        This checklist is based on FSANZ (Food Standards Australia New Zealand) regulations.<br/>
        Please consult with regulatory experts for final compliance verification.
        """
        
        footer = Paragraph(footer_text, self.styles['Footer'])
        content.append(footer)
        
        return content

    def get_filename(self, checklist: ComplianceChecklist) -> str:
        """
        Generate appropriate filename for the PDF export.
        
        Args:
            checklist: ComplianceChecklist to generate filename for
            
        Returns:
            String filename for the PDF
        """
        # Clean product name for filename
        clean_name = "".join(c for c in checklist.product_name if c.isalnum() or c in (' ', '-', '_')).strip()
        clean_name = clean_name.replace(' ', '_')
        
        # Add timestamp
        timestamp = checklist.generated_at.strftime('%Y%m%d_%H%M%S')
        
        return f"FSANZ_Compliance_{clean_name}_{timestamp}.pdf"