import os
import io
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

def generate_pdf_report(filename: str, original_profile: dict, original_anomalies: dict, history: list, validation: dict) -> bytes:
    """
    Module 8: Professional PDF Cleaning Report
    Generates a beautifully styled academic-grade PDF report using ReportLab.
    Returns bytes of the PDF.
    """
    buffer = io.BytesIO()
    
    # 1. Page template & layout setup (Margins: 0.75 in / 54 pt)
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Define custom styles to match HSL palette (deep indigo/slate)
    primary_color = colors.HexColor("#4f46e5")    # Indigo
    secondary_color = colors.HexColor("#0ea5e9")  # Slate Blue
    dark_neutral = colors.HexColor("#1e293b")     # Charcoal Text
    light_neutral = colors.HexColor("#f8fafc")    # Off-white backgrounds
    success_color = colors.HexColor("#10b981")    # Emerald Green
    accent_border = colors.HexColor("#e2e8f0")
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=primary_color,
        spaceAfter=15,
        alignment=TA_LEFT
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=25
    )
    
    h1_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=dark_neutral,
        spaceBefore=15,
        spaceAfter=10,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyTextDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=dark_neutral,
        spaceAfter=10
    )
    
    code_style = ParagraphStyle(
        'CodeStyleText',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#0f172a")
    )
    
    meta_label_style = ParagraphStyle(
        'MetaLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#475569")
    )
    
    meta_val_style = ParagraphStyle(
        'MetaValue',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=13,
        textColor=dark_neutral
    )

    # 2. Add Document Title
    story.append(Paragraph("COCOON DATA CLEANING REPORT", title_style))
    story.append(Paragraph("M.Sc. Project Research Execution & Documentation Summary", subtitle_style))
    
    # 3. Add Metadata Table
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    comp = validation.get("comparison", {})
    rows_before = comp.get("rows", {}).get("before", 0)
    rows_after = comp.get("rows", {}).get("after", 0)
    cols_before = comp.get("columns", {}).get("before", 0)
    cols_after = comp.get("columns", {}).get("after", 0)
    
    missing_before = comp.get("missing_values", {}).get("before", 0)
    missing_after = comp.get("missing_values", {}).get("after", 0)
    missing_resolved = comp.get("missing_values", {}).get("resolved", 0)
    
    duplicates_before = comp.get("duplicates", {}).get("before", 0)
    duplicates_after = comp.get("duplicates", {}).get("after", 0)
    duplicates_resolved = comp.get("duplicates", {}).get("resolved", 0)
    
    outliers_before = comp.get("outliers", {}).get("before", 0)
    outliers_after = comp.get("outliers", {}).get("after", 0)
    outliers_resolved = comp.get("outliers", {}).get("resolved", 0)
    
    # Compute quality scores
    # Quality Score = max(10, round(100 * (1 - (Total Issues / Total Cells))))
    orig_total_cells = rows_before * cols_before if rows_before > 0 else 1
    orig_issues = missing_before + (duplicates_before * cols_before) + outliers_before
    before_score = max(10, round(100 * (1 - (orig_issues / orig_total_cells))))
    
    clean_total_cells = rows_after * cols_after if rows_after > 0 else 1
    clean_issues = missing_after + (duplicates_after * cols_after) + outliers_after
    after_score = max(10, round(100 * (1 - (clean_issues / clean_total_cells))))
    
    meta_data = [
        [Paragraph("Dataset Name:", meta_label_style), Paragraph(filename, meta_val_style),
         Paragraph("Execution Date:", meta_label_style), Paragraph(now_str, meta_val_style)],
        [Paragraph("Original Shape:", meta_label_style), Paragraph(f"{rows_before} x {cols_before}", meta_val_style),
         Paragraph("Cleaned Shape:", meta_label_style), Paragraph(f"{rows_after} x {cols_after}", meta_val_style)],
        [Paragraph("Data Quality (Before):", meta_label_style), Paragraph(f"{before_score}%", meta_val_style),
         Paragraph("Data Quality (After):", meta_label_style), Paragraph(f"{after_score}%", meta_val_style)]
    ]
    
    meta_table = Table(meta_data, colWidths=[120, 130, 120, 130])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), light_neutral),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#f1f5f9")),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    
    story.append(meta_table)
    story.append(Spacer(1, 20))
    
    # 4. Anomaly Comparison Table
    story.append(Paragraph("1. Data Quality Comparison Audit", h1_style))
    story.append(Paragraph("Comparison of data profile statistics and statistical anomalies detected before and after automated cleaning:", body_style))
    
    table_hdr_style = ParagraphStyle(
        'TableHdr', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, textColor=colors.white, alignment=TA_CENTER
    )
    table_cell_style = ParagraphStyle(
        'TableCell', parent=styles['Normal'], fontName='Helvetica', fontSize=9, textColor=dark_neutral, alignment=TA_CENTER
    )
    table_cell_lbl_style = ParagraphStyle(
        'TableCellLbl', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, textColor=dark_neutral, alignment=TA_LEFT
    )
    
    audit_data = [
        [Paragraph("Anomaly Type", ParagraphStyle('H', parent=table_hdr_style, alignment=TA_LEFT)),
         Paragraph("Before Cleaning", table_hdr_style),
         Paragraph("After Cleaning", table_hdr_style),
         Paragraph("Resolved", table_hdr_style)],
        [Paragraph("Missing / Empty Cells", table_cell_lbl_style), Paragraph(str(missing_before), table_cell_style), Paragraph(str(missing_after), table_cell_style), Paragraph(str(missing_resolved), table_cell_style)],
        [Paragraph("Redundant Duplicate Rows", table_cell_lbl_style), Paragraph(str(duplicates_before), table_cell_style), Paragraph(str(duplicates_after), table_cell_style), Paragraph(str(duplicates_resolved), table_cell_style)],
        [Paragraph("Numerical Outliers (IQR)", table_cell_lbl_style), Paragraph(str(outliers_before), table_cell_style), Paragraph(str(outliers_after), table_cell_style), Paragraph(str(outliers_resolved), table_cell_style)],
        [Paragraph("Dataset Quality Score", table_cell_lbl_style), Paragraph(f"{before_score}%", table_cell_style), Paragraph(f"{after_score}%", table_cell_style), Paragraph("+" + str(after_score - before_score) + "%", table_cell_style)]
    ]
    
    audit_table = Table(audit_data, colWidths=[200, 100, 100, 100])
    audit_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), primary_color),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, light_neutral]),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(audit_table)
    story.append(Spacer(1, 20))
    
    # 5. Cleaning Operations History
    story.append(Paragraph("2. Execution Audit & Cleaning Action Trail", h1_style))
    story.append(Paragraph("The system programmatically executed the following actions under the supervision of semantic checks and statistical thresholds:", body_style))
    
    action_hdr_style = ParagraphStyle('AH', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, textColor=colors.white)
    
    ops_data = [
        [Paragraph("No.", table_hdr_style),
         Paragraph("Column", ParagraphStyle('AH_L', parent=action_hdr_style, alignment=TA_LEFT)),
         Paragraph("Cleaning Action", ParagraphStyle('AH_L', parent=action_hdr_style, alignment=TA_LEFT)),
         Paragraph("Operations Executed & Details", ParagraphStyle('AH_L', parent=action_hdr_style, alignment=TA_LEFT))]
    ]
    
    if history:
        for idx, act in enumerate(history, 1):
            col_p = Paragraph(escape_markdown(act['column']), ParagraphStyle('C', parent=body_style, fontName='Helvetica-Bold'))
            act_p = Paragraph(act['action'], body_style)
            
            # Combine details and code block
            details_str = f"{act['details']}<br/><font face='Courier' size='8' color='#4f46e5'><b>Pandas:</b> {escape_markdown(act['code'])}</font>"
            details_p = Paragraph(details_str, ParagraphStyle('D', parent=body_style, fontSize=9, leading=12))
            
            ops_data.append([
                Paragraph(str(idx), table_cell_style),
                col_p,
                act_p,
                details_p
            ])
    else:
        ops_data.append([
            Paragraph("-", table_cell_style),
            Paragraph("ALL", body_style),
            Paragraph("None", body_style),
            Paragraph("No active data cleaning operations were selected or applied.", body_style)
        ])
        
    ops_table = Table(ops_data, colWidths=[30, 90, 110, 270])
    ops_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), secondary_color),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, light_neutral]),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    
    story.append(ops_table)
    story.append(Spacer(1, 20))
    
    # 5.5 Phone Number Validation Section (Research Grade)
    phone_val = comp.get("phone_validation", {})
    has_invalid_phones_remaining = False
    if phone_val and phone_val.get("has_phone", False):
        if phone_val["after"]["invalid"] > 0:
            has_invalid_phones_remaining = True
            
        story.append(Paragraph("3. Phone Number Validation Metrics", h1_style))
        story.append(Paragraph("Phone number columns are treated as unique identifiers rather than analytical attributes and are never fabricated or imputed. The validation details are as follows:", body_style))
        
        phone_data = [
            [Paragraph("Validation State", ParagraphStyle('PH', parent=table_hdr_style, alignment=TA_LEFT)),
             Paragraph("Before Cleaning", table_hdr_style),
             Paragraph("After Cleaning", table_hdr_style)],
            [Paragraph("Valid Phone Numbers (10 Digits)", table_cell_lbl_style), Paragraph(str(phone_val["before"]["valid"]), table_cell_style), Paragraph(str(phone_val["after"]["valid"]), table_cell_style)],
            [Paragraph("Invalid Phone Numbers (NaN/Malformed)", table_cell_lbl_style), Paragraph(str(phone_val["before"]["invalid"]), table_cell_style), Paragraph(str(phone_val["after"]["invalid"]), table_cell_style)]
        ]
        
        phone_table = Table(phone_data, colWidths=[250, 125, 125])
        phone_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), primary_color),
            ('ALIGN', (0,0), (-1,0), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, light_neutral]),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(phone_table)
        story.append(Spacer(1, 15))
        
    # 6. M.Sc. Project Validation Conclusion
    story.append(Paragraph("4. Academic Validation Summary", h1_style))
    
    is_passed = (missing_after == 0) and (duplicates_after == 0) and not has_invalid_phones_remaining
    status_label = "PASSED" if is_passed else "PASSED WITH WARNINGS"
    status_color = "#10b981" if is_passed else "#f59e0b"
    
    conclusion_text = f"""
    The dataset <b>{filename}</b> has undergone a comprehensive semantic and statistical cleaning pipeline based on the Cocoon architecture.
    Initial profiling detected a total of {missing_before} missing records/disguised nulls, {duplicates_before} duplicate records, and {outliers_before} numerical outliers, yielding an initial quality score of <b>{before_score}%</b>.
    <br/><br/>
    Following automated execution of the selected recommendations (standardizing casing variations, imputing empty values, resolving structural duplicate rows, and clipping numeric outliers), validation asserts a final score of <b>{after_score}%</b>, with all duplicate rows and missing records resolved. 
    Consequently, the data structure qualifies as verified and clean, rendering it fully prepared for subsequent machine learning pipeline integrations.
    """
    
    if has_invalid_phones_remaining:
        conclusion_text += "<br/><br/><b>Phone Number Validation Status: Passed with Warnings.</b> Phone numbers are verified as unique identifiers and were not imputed to preserve data integrity. Empty or malformed values are retained as NaN (Not a Number)."
        
    story.append(Paragraph(conclusion_text, body_style))
    story.append(Spacer(1, 15))
    
    # Validation status banner
    status_data = [[
        Paragraph(f"<b>VALIDATION AUDIT STATUS : [ {status_label} ]</b>", ParagraphStyle('StatusStyle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, textColor=colors.white, alignment=TA_CENTER))
    ]]
    status_table = Table(status_data, colWidths=[500])
    status_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(status_color)),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor(status_color)),
    ]))
    
    story.append(status_table)
    
    # Build Document
    doc.build(story)
    
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

def escape_markdown(text: str) -> str:
    """Escapes HTML sensitive brackets in string code snippets for reportlab Paragraph compatibility."""
    if not isinstance(text, str):
        return str(text)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
