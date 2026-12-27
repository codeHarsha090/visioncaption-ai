"""
Export Service - JSON and PDF report generation.

This service generates downloadable reports for analysis results with
proper XML escaping and readable, print-friendly PDF typography.
"""

import json
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage


def _safe_text(value) -> str:
    """Escape text safely for ReportLab Paragraph XML markup."""
    if value is None:
        return ''
    return xml_escape(str(value)).replace('\n', '<br/>')


class ExportService:
    """
    Service for exporting analysis results as JSON or PDF.
    """

    def export_json(self, analysis):
        """Export analysis as a structured JSON-serializable dict."""
        upload = analysis.upload

        color_palette = [
            {
                'hex': color.hex_code,
                'rgb': {'r': color.rgb_red, 'g': color.rgb_green, 'b': color.rgb_blue},
                'name': color.color_name,
                'percentage': round(color.percentage, 2),
                'hsl': {'h': color.hsl_hue, 's': color.hsl_saturation, 'l': color.hsl_lightness},
            }
            for color in analysis.color_palette.all().order_by('-percentage')
        ]

        layout_zones = [
            {
                'type': zone.zone_type,
                'label': zone.zone_label,
                'description': zone.description,
                'dominant_objects': zone.dominant_objects,
                'confidence': round(zone.confidence, 3),
                'edge_density': round(zone.edge_density, 2),
            }
            for zone in analysis.layout_zones.all()
        ]

        return {
            'upload_id': str(upload.id),
            'image': {
                'original_name': upload.original_name,
                'resolution': f"{upload.width}x{upload.height}",
                'file_size': upload.file_size,
                'mime_type': upload.mime_type,
                'uploaded_at': upload.uploaded_at.isoformat(),
            },
            'caption': analysis.caption,
            'short_caption': analysis.short_caption,
            'detailed_caption': analysis.detailed_caption,
            'scene_summary': analysis.scene_summary,
            'scene_type': analysis.scene_type,
            'clarity': {
                'score': round(analysis.clarity_score, 3),
                'resolution': f"{upload.width}x{upload.height}",
                'quality_label': analysis.clarity_label,
                'blur_estimate': analysis.blur_estimate,
                'brightness_level': analysis.brightness_level,
                'contrast_quality': analysis.contrast_quality,
                'reliability_note': analysis.reliability_note,
            },
            'objects': [
                {
                    'label': obj.label,
                    'confidence': round(obj.confidence, 4),
                    'bbox': [obj.bbox_x, obj.bbox_y, obj.bbox_w, obj.bbox_h],
                    'quantity': obj.quantity,
                }
                for obj in analysis.detected_objects.all()
            ],
            'activities': [
                {
                    'activity_name': act.activity_name,
                    'confidence': round(act.confidence, 3),
                    'rationale': act.rationale,
                }
                for act in analysis.activities.all()
            ],
            'spatial_relations': [
                {
                    'subject': rel.subject,
                    'relation': rel.relation,
                    'object': rel.object_name,
                    'confidence': round(rel.confidence, 3),
                }
                for rel in analysis.spatial_relations.all()
            ],
            'color_analysis': {
                'palette': color_palette,
                'harmony': analysis.color_harmony,
                'temperature': analysis.color_temperature,
                'vibrancy_score': analysis.vibrancy_score,
                'dominant_colors': color_palette[:3],
                'details': analysis.color_analysis,
            },
            'theme_analysis': {
                'primary_theme': analysis.primary_theme,
                'mood': analysis.mood,
                'visual_style': analysis.visual_style,
                'details': analysis.theme_analysis,
            },
            'dimensional_analysis': {
                'orientation': analysis.orientation,
                'aspect_ratio': analysis.aspect_ratio,
                'resolution_category': analysis.resolution_category,
                'megapixels': analysis.megapixels,
                'print_size_300dpi': analysis.print_size_300dpi,
            },
            'structural_analysis': {
                'depth_type': analysis.depth_type,
                'composition_type': analysis.composition_type,
                'visual_balance': analysis.visual_balance,
                'thirds_alignment_score': analysis.thirds_alignment_score,
                'layout_zones': layout_zones,
            },
            'metadata_analysis': analysis.metadata_analysis,
            'complexity': {
                'score': round(analysis.complexity_score, 3),
                'estimated_time': analysis.estimated_time,
                'details': analysis.complexity_analysis,
            },
            'supplementary_analysis': analysis.supplementary_analysis,
            'warnings': analysis.warnings,
            'deep_description': analysis.deep_description,
            'ocr_text': analysis.ocr_text,
            'confidence_score': round(analysis.confidence_score, 4),
            'caption_confidence': round(analysis.caption_confidence, 4),
            'detection_confidence': round(analysis.detection_confidence, 4),
            'ocr_confidence': round(analysis.ocr_confidence, 4),
            'processing_time': round(analysis.processing_time, 2),
            'created_at': analysis.created_at.isoformat(),
            'references': [
                {
                    'title': ref.title,
                    'url': ref.url,
                    'source_type': ref.source_type,
                    'citation_note': ref.citation_note,
                }
                for ref in analysis.references.all()
            ],
        }

    def export_pdf(self, analysis) -> bytes:
        """Export analysis as a clean, readable PDF document."""
        upload = analysis.upload
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=54,
            leftMargin=54,
            topMargin=54,
            bottomMargin=54,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=22,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=6,
        )
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#475569'),
            spaceAfter=16,
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=13,
            textColor=colors.HexColor('#5b21b6'),
            spaceBefore=14,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=6,
        )
        cell_style = ParagraphStyle(
            'CellText',
            parent=styles['Normal'],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#1e293b'),
        )

        story = []
        story.append(Paragraph("VisionCaption AI Analysis Report", title_style))
        story.append(Paragraph(_safe_text(upload.original_name), subtitle_style))

        # Embed thumbnail of the analyzed image if available on disk
        try:
            img_path = Path(upload.image.path)
            if img_path.is_file() and upload.width and upload.height:
                max_w, max_h = 4.5 * inch, 2.8 * inch
                scale = min(max_w / upload.width, max_h / upload.height, 1.0)
                rl_img = RLImage(str(img_path), width=upload.width * scale, height=upload.height * scale)
                rl_img.hAlign = 'CENTER'
                story.append(rl_img)
                story.append(Spacer(1, 14))
        except Exception:
            pass

        # Image info
        story.append(Paragraph("Image Information", heading_style))
        image_info = [
            ['File Name', _safe_text(upload.original_name)],
            ['Resolution', f"{upload.width} x {upload.height} ({analysis.resolution_category or 'N/A'})"],
            ['File Size', f"{upload.file_size / 1024:.1f} KB"],
            ['MIME Type', _safe_text(upload.mime_type)],
            ['Orientation / Aspect', f"{analysis.orientation or 'N/A'} ({analysis.aspect_ratio or 'N/A'})"],
            ['Megapixels', f"{analysis.megapixels:.2f} MP" if analysis.megapixels else 'N/A'],
            ['Overall Confidence', f"{analysis.confidence_score * 100:.0f}%"],
            ['Clarity Score', f"{analysis.clarity_score * 100:.0f}% ({analysis.clarity_label.title()})"],
            ['Processing Time', f"{analysis.processing_time:.2f} s"],
            ['Uploaded At', upload.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')],
        ]
        info_table = Table(
            [[Paragraph(f"<b>{k}</b>", cell_style), Paragraph(v, cell_style)] for k, v in image_info],
            colWidths=[1.9 * inch, 4.6 * inch],
        )
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(info_table)

        # Captions
        if analysis.caption:
            story.append(Paragraph("Generated Caption", heading_style))
            story.append(Paragraph(f"<b>{_safe_text(analysis.caption)}</b>", body_style))
        if analysis.detailed_caption:
            story.append(Paragraph("Detailed Analysis", heading_style))
            story.append(Paragraph(_safe_text(analysis.detailed_caption), body_style))
        if analysis.deep_description:
            story.append(Paragraph("Deep Description", heading_style))
            story.append(Paragraph(_safe_text(analysis.deep_description), body_style))

        # Scene & Theme
        story.append(Paragraph("Scene &amp; Theme Summary", heading_style))
        scene_rows = [
            ['Scene Type', _safe_text(analysis.scene_type or 'N/A')],
            ['Scene Summary', _safe_text(analysis.scene_summary or 'N/A')],
            ['Primary Theme', _safe_text((analysis.primary_theme or 'N/A').title())],
            ['Mood / Style', _safe_text(f"{analysis.mood or 'N/A'} / {analysis.visual_style or 'N/A'}")],
            ['Composition', _safe_text(f"{analysis.composition_type or 'N/A'} | {analysis.visual_balance or 'N/A'} | {analysis.depth_type or 'N/A'}")],
        ]
        scene_table = Table(
            [[Paragraph(f"<b>{k}</b>", cell_style), Paragraph(v, cell_style)] for k, v in scene_rows],
            colWidths=[1.9 * inch, 4.6 * inch],
        )
        scene_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(scene_table)

        # Objects
        detected_objects = list(analysis.detected_objects.all())
        if detected_objects:
            story.append(Paragraph("Detected Objects", heading_style))
            obj_rows = [['Object', 'Confidence', 'Bounding Box (x1, y1, x2, y2)']]
            for obj in detected_objects[:20]:
                bbox = f"[{obj.bbox_x:.0f}, {obj.bbox_y:.0f}, {obj.bbox_w:.0f}, {obj.bbox_h:.0f}]"
                obj_rows.append([_safe_text(obj.label), f"{obj.confidence * 100:.0f}%", bbox])
            obj_table = Table(obj_rows, colWidths=[2.3 * inch, 1.3 * inch, 2.9 * inch])
            obj_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ALIGN', (1, 0), (1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(obj_table)

        # Spatial Relations & Activities
        relations = list(analysis.spatial_relations.all())
        if relations:
            story.append(Paragraph("Spatial Relations", heading_style))
            for rel in relations:
                story.append(Paragraph(
                    f"• {_safe_text(rel.subject)} <b>{_safe_text(rel.relation)}</b> {_safe_text(rel.object_name)} ({rel.confidence * 100:.0f}%)",
                    body_style,
                ))

        activities = list(analysis.activities.all())
        if activities:
            story.append(Paragraph("Detected Activities", heading_style))
            for act in activities:
                story.append(Paragraph(
                    f"• <b>{_safe_text(act.activity_name)}</b> ({act.confidence * 100:.0f}%) — {_safe_text(act.rationale)}",
                    body_style,
                ))

        # Colors
        color_palette = list(analysis.color_palette.all().order_by('-percentage'))
        if color_palette:
            story.append(Paragraph("Color Analysis", heading_style))
            story.append(Paragraph(
                f"Harmony: <b>{_safe_text(analysis.color_harmony or 'N/A')}</b> | "
                f"Temperature: <b>{_safe_text(analysis.color_temperature or 'N/A')}</b> | "
                f"Vibrancy: <b>{analysis.vibrancy_score:.1f}/100</b>",
                body_style,
            ))
            c_rows = [['Color Name', 'Hex', 'RGB', 'Coverage']]
            for color in color_palette[:8]:
                c_rows.append([
                    _safe_text(color.color_name),
                    color.hex_code,
                    f"({color.rgb_red}, {color.rgb_green}, {color.rgb_blue})",
                    f"{color.percentage:.1f}%",
                ])
            c_table = Table(c_rows, colWidths=[2.0 * inch, 1.3 * inch, 1.9 * inch, 1.3 * inch])
            c_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(c_table)

        # Layout zones
        zones = list(analysis.layout_zones.all())
        if zones:
            story.append(Paragraph("Blueprint Spatial Layout (8 Zones)", heading_style))
            z_rows = [['Zone', 'Label', 'Edge Density', 'Description']]
            for zone in zones:
                z_rows.append([
                    _safe_text(zone.zone_type),
                    _safe_text(zone.zone_label),
                    f"{zone.edge_density:.1f}%",
                    Paragraph(_safe_text(zone.description), cell_style),
                ])
            z_table = Table(z_rows, colWidths=[1.1 * inch, 1.3 * inch, 0.9 * inch, 3.2 * inch])
            z_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8.5),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(z_table)

        # OCR
        if analysis.ocr_text:
            story.append(Paragraph("Extracted Text (OCR)", heading_style))
            story.append(Paragraph(_safe_text(analysis.ocr_text), body_style))

        # References
        refs = list(analysis.references.all())
        if refs:
            story.append(Paragraph("References", heading_style))
            r_rows = [['Title', 'Type', 'URL']]
            for ref in refs:
                r_rows.append([
                    Paragraph(_safe_text(ref.title), cell_style),
                    _safe_text(ref.source_type.title()),
                    Paragraph(_safe_text(ref.url), cell_style),
                ])
            r_table = Table(r_rows, colWidths=[2.6 * inch, 1.0 * inch, 2.9 * inch])
            r_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8.5),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(r_table)

        story.append(Spacer(1, 20))
        story.append(Paragraph(
            "Generated by VisionCaption AI",
            ParagraphStyle('Footer', parent=subtitle_style, fontSize=8.5, spaceAfter=0),
        ))

        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()

    def export_to_file(self, analysis, format='json'):
        if format == 'json':
            return json.dumps(self.export_json(analysis), indent=2)
        if format == 'pdf':
            return self.export_pdf(analysis)
        raise ValueError(f"Unsupported format: {format}")
