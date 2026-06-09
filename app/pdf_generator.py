import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_invoice_pdf(invoice_id: int, customer_name: str, customer_email: str, items: list, total_amount: float) -> io.BytesIO:
    # Create an in-memory byte buffer
    buffer = io.BytesIO()
    
    # Establish document template with 0.75-inch (54 pt) margins
    # Page size letter is 612 x 792 pt. Printable width is 612 - 108 = 504 pt.
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    story = []
    
    # Define color scheme
    primary_color = colors.HexColor("#4F46E5")   # Indigo Accent
    secondary_color = colors.HexColor("#0EA5E9") # Sky Blue
    text_dark = colors.HexColor("#0F172A")       # Slate 900
    text_muted = colors.HexColor("#64748B")      # Slate 500
    border_color = colors.HexColor("#E2E8F0")    # Slate 200
    bg_light = colors.HexColor("#F8FAFC")        # Slate 50
    
    # Define styles
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=30,
        textColor=primary_color
    )
    
    header_right_title = ParagraphStyle(
        'HeaderRightTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=text_dark,
        alignment=2 # Right aligned
    )
    
    meta_label_style = ParagraphStyle(
        'MetaLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=text_dark
    )
    
    meta_val_style = ParagraphStyle(
        'MetaVal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=text_muted
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=primary_color
    )
    
    body_style = ParagraphStyle(
        'InvoiceBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=text_dark
    )
    
    body_bold = ParagraphStyle(
        'InvoiceBodyBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=text_dark
    )
    
    table_hdr_style = ParagraphStyle(
        'TableHdr',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=12,
        textColor=colors.white
    )
    
    table_hdr_right_style = ParagraphStyle(
        'TableHdrRight',
        parent=table_hdr_style,
        alignment=2 # Right aligned
    )
    
    body_right_style = ParagraphStyle(
        'BodyRight',
        parent=body_style,
        alignment=2 # Right aligned
    )
    
    body_right_bold = ParagraphStyle(
        'BodyRightBold',
        parent=body_bold,
        alignment=2 # Right aligned
    )
    
    company_name_style = ParagraphStyle(
        'CompanyName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=text_dark
    )
    
    company_details_style = ParagraphStyle(
        'CompanyDetails',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=text_muted
    )
    
    # --- 1. Header Section (Two-column borderless table) ---
    header_data = [
        [
            Paragraph("APEX INVOICING", title_style),
            Paragraph("INVOICE", header_right_title)
        ],
        [
            Paragraph("123 Business Innovation Rd<br/>Suite 500, Tech City, CA 94016<br/>billing@apex-invoice.com", company_details_style),
            Table([
                [Paragraph("Invoice ID:", meta_label_style), Paragraph(f"#{invoice_id:05d}", meta_val_style)],
                [Paragraph("Date:", meta_label_style), Paragraph(datetime.now().strftime("%Y-%m-%d"), meta_val_style)],
                [Paragraph("Status:", meta_label_style), Paragraph("PAID", ParagraphStyle('PaidLabel', parent=meta_val_style, fontName='Helvetica-Bold', textColor=secondary_color))]
            ], colWidths=[80, 100], style=TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 2),
                ('TOPPADDING', (0,0), (-1,-1), 2),
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ]))
        ]
    ]
    
    # 504 pt total width (280 pt left, 224 pt right)
    header_table = Table(header_data, colWidths=[280, 224])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ]))
    
    story.append(header_table)
    story.append(Spacer(1, 20))
    
    # Colored horizontal bar divider
    bar_data = [['']]
    bar_table = Table(bar_data, colWidths=[504], rowHeights=[3])
    bar_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,0), primary_color),
        ('BOTTOMPADDING', (0,0), (0,0), 0),
        ('TOPPADDING', (0,0), (0,0), 0),
    ]))
    story.append(bar_table)
    story.append(Spacer(1, 20))
    
    # --- 2. Billing details (Billed To vs. Company Details) ---
    billing_data = [
        [
            Paragraph("BILLED TO", section_heading),
            Paragraph("PAYMENT DETAILS", section_heading)
        ],
        [
            Paragraph(f"<b>{customer_name}</b><br/>{customer_email}", company_details_style),
            Paragraph("Payment Method: Bank Transfer<br/>Term: Due on Receipt", company_details_style)
        ]
    ]
    
    billing_table = Table(billing_data, colWidths=[280, 224])
    billing_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    
    story.append(billing_table)
    story.append(Spacer(1, 25))
    
    # --- 3. Items Table ---
    # Header row
    table_data = [
        [
            Paragraph("Item Description", table_hdr_style),
            Paragraph("Unit Price", table_hdr_right_style),
            Paragraph("Qty", table_hdr_right_style),
            Paragraph("Total Amount", table_hdr_right_style)
        ]
    ]
    
    # Add items rows
    for i, item in enumerate(items):
        prod_name = item.get("product_name", "Unknown Product")
        price = item.get("price", 0.0)
        qty = item.get("qty", 0)
        subtotal = item.get("subtotal", 0.0)
        
        table_data.append([
            Paragraph(prod_name, body_style),
            Paragraph(f"${price:,.2f}", body_right_style),
            Paragraph(str(qty), body_right_style),
            Paragraph(f"${subtotal:,.2f}", body_right_style)
        ])
    
    # Add empty/blank row if no items (fallback)
    if not items:
        table_data.append([
            Paragraph("No items in this invoice.", body_style),
            Paragraph("$0.00", body_right_style),
            Paragraph("0", body_right_style),
            Paragraph("$0.00", body_right_style)
        ])
        
    # Totals rows
    table_data.append([
        Paragraph("", body_style),
        Paragraph("", body_style),
        Paragraph("Grand Total:", body_right_bold),
        Paragraph(f"${total_amount:,.2f}", body_right_bold)
    ])
    
    # Set colWidths to span exactly 504 pt (264 pt, 80 pt, 60 pt, 100 pt)
    items_table = Table(table_data, colWidths=[264, 80, 60, 100])
    
    # Build TableStyle
    t_style = [
        ('BACKGROUND', (0,0), (-1,0), primary_color),
        ('ALIGN', (0,0), (-1,0), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]
    
    # Alternating row colors
    for r in range(1, len(table_data) - 1):
        if r % 2 == 0:
            t_style.append(('BACKGROUND', (0, r), (-1, r), bg_light))
        t_style.append(('LINEBELOW', (0, r), (-1, r), 0.5, border_color))
        
    # Style for Totals row
    t_style.append(('BACKGROUND', (0, -1), (-1, -1), bg_light))
    t_style.append(('LINEABOVE', (2, -1), (-1, -1), 1.5, primary_color))
    t_style.append(('LINEBELOW', (0, -1), (-1, -1), 1.5, primary_color))
    
    items_table.setStyle(TableStyle(t_style))
    story.append(items_table)
    
    story.append(Spacer(1, 40))
    
    # --- 4. Notes & Footer Section ---
    footer_header = Paragraph("THANK YOU FOR YOUR BUSINESS", ParagraphStyle('FtrHeader', parent=section_heading, fontSize=9, alignment=1))
    footer_msg = Paragraph("If you have any questions about this invoice, please reach out to us at support@apex-invoice.com.<br/>Payment terms are Net-0. Late payments may incur a service charge.", ParagraphStyle('FtrMsg', parent=company_details_style, alignment=1))
    
    story.append(footer_header)
    story.append(Spacer(1, 6))
    story.append(footer_msg)
    
    # Build the document
    doc.build(story)
    
    # Get byte values and seek to beginning
    buffer.seek(0)
    return buffer
