"""Rapor oluşturma — PDF ve Excel"""
from datetime import datetime
import io


def pdf_raporu_olustur(rapor_data):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=1.5*cm, leftMargin=1.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    baslik_st = ParagraphStyle('B', parent=styles['Heading1'], fontSize=16, alignment=1, spaceAfter=4)
    alt_st = ParagraphStyle('A', parent=styles['Normal'], fontSize=11, alignment=1, spaceAfter=4)

    story.append(Paragraph("PARMAK İZİ YOKLAMA RAPORU", baslik_st))
    story.append(Paragraph(
        f"Tarih: {rapor_data['tarih']}  |  "
        f"Saat: {rapor_data['baslangic_saati']} – {rapor_data['bitis_saati']}",
        alt_st
    ))
    story.append(Spacer(1, 0.4*cm))

    # Özet
    ozet = [
        ["Toplam Programlı", "Parmak İzi Okudu", "Okutmadı"],
        [str(rapor_data['toplam']), str(rapor_data['okuyan_sayisi']), str(rapor_data['okutmayan_sayisi'])]
    ]
    t = Table(ozet, colWidths=[5*cm, 5*cm, 5*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTSIZE', (0, 1), (-1, 1), 14),
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('BACKGROUND', (1, 1), (1, 1), colors.HexColor('#27ae60')),
        ('TEXTCOLOR', (1, 1), (1, 1), colors.white),
        ('BACKGROUND', (2, 1), (2, 1), colors.HexColor('#e74c3c')),
        ('TEXTCOLOR', (2, 1), (2, 1), colors.white),
        ('BOX', (0, 0), (-1, -1), 1, colors.grey),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.6*cm))

    # Okuyanlar
    if rapor_data['okuyanlar']:
        story.append(Paragraph("Parmak İzi Okuyanlar", styles['Heading2']))
        story.append(Spacer(1, 0.2*cm))
        rows = [["Ad Soyad", "TC No", "Cihaz ID", "Okuma Saati"]]
        for k in rapor_data['okuyanlar']:
            rows.append([k['kisi']['tam_ad'], k['kisi']['tc_no'],
                         k['kisi']['cihaz_id'], k['okuma_zamani'] or "—"])
        t2 = Table(rows, colWidths=[5.5*cm, 3.5*cm, 3.5*cm, 3*cm])
        t2.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0faf4')]),
            ('BOX', (0, 0), (-1, -1), 1, colors.grey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t2)
        story.append(Spacer(1, 0.6*cm))

    # Okutmayanlar
    if rapor_data['okutmayanlar']:
        story.append(Paragraph("Parmak İzi Okutmayanlar", styles['Heading2']))
        story.append(Spacer(1, 0.2*cm))
        rows = [["Ad Soyad", "TC No", "Cihaz ID", "Program Saati"]]
        for k in rapor_data['okutmayanlar']:
            rows.append([k['kisi']['tam_ad'], k['kisi']['tc_no'],
                         k['kisi']['cihaz_id'],
                         f"{k['prog']['baslangic_saati']} – {k['prog']['bitis_saati']}"])
        t3 = Table(rows, colWidths=[5.5*cm, 3.5*cm, 3.5*cm, 3*cm])
        t3.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fdf2f2')]),
            ('BOX', (0, 0), (-1, -1), 1, colors.grey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t3)

    story.append(Spacer(1, 1*cm))
    story.append(Paragraph(
        f"Rapor oluşturulma tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
        styles['Normal']
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


def excel_raporu_olustur(rapor_data):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = Workbook()
    ws = wb.active
    ws.title = "Rapor"

    for col, w in zip(['A','B','C','D','E'], [25, 14, 14, 14, 12]):
        ws.column_dimensions[col].width = w

    ws.merge_cells('A1:E1')
    ws['A1'] = "PARMAK İZİ YOKLAMA RAPORU"
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')

    ws.merge_cells('A2:E2')
    ws['A2'] = (f"Tarih: {rapor_data['tarih']}  |  "
                f"Saat: {rapor_data['baslangic_saati']} – {rapor_data['bitis_saati']}")
    ws['A2'].alignment = Alignment(horizontal='center')

    # Özet
    for col, label in zip(['A','B','C'], ['Toplam', 'Okudu', 'Okutmadı']):
        c = ws[f'{col}4']
        c.value = label
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='2C3E50')
        c.alignment = Alignment(horizontal='center')

    ws['A5'] = rapor_data['toplam']
    ws['B5'] = rapor_data['okuyan_sayisi']
    ws['B5'].fill = PatternFill('solid', fgColor='27AE60')
    ws['B5'].font = Font(bold=True, color='FFFFFF')
    ws['C5'] = rapor_data['okutmayan_sayisi']
    ws['C5'].fill = PatternFill('solid', fgColor='E74C3C')
    ws['C5'].font = Font(bold=True, color='FFFFFF')
    for col in ['A5','B5','C5']:
        ws[col].alignment = Alignment(horizontal='center')

    row = 7
    ws.merge_cells(f'A{row}:E{row}')
    ws[f'A{row}'] = "PARMAK İZİ OKUYANLAR"
    ws[f'A{row}'].font = Font(bold=True, color='FFFFFF')
    ws[f'A{row}'].fill = PatternFill('solid', fgColor='27AE60')

    row += 1
    for i, h in enumerate(['Ad Soyad','TC No','Cihaz ID','Program Saati','Okuma Saati'], 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(bold=True)
        c.fill = PatternFill('solid', fgColor='D5F5E3')

    for item in rapor_data['okuyanlar']:
        row += 1
        ws.cell(row=row, column=1, value=item['kisi']['tam_ad'])
        ws.cell(row=row, column=2, value=item['kisi']['tc_no'])
        ws.cell(row=row, column=3, value=item['kisi']['cihaz_id'])
        ws.cell(row=row, column=4, value=f"{item['prog']['baslangic_saati']} – {item['prog']['bitis_saati']}")
        ws.cell(row=row, column=5, value=item['okuma_zamani'] or '—')

    row += 2
    ws.merge_cells(f'A{row}:E{row}')
    ws[f'A{row}'] = "PARMAK İZİ OKUTMAYANLAR"
    ws[f'A{row}'].font = Font(bold=True, color='FFFFFF')
    ws[f'A{row}'].fill = PatternFill('solid', fgColor='E74C3C')

    row += 1
    for i, h in enumerate(['Ad Soyad','TC No','Cihaz ID','Program Saati'], 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(bold=True)
        c.fill = PatternFill('solid', fgColor='FADBD8')

    for item in rapor_data['okutmayanlar']:
        row += 1
        ws.cell(row=row, column=1, value=item['kisi']['tam_ad'])
        ws.cell(row=row, column=2, value=item['kisi']['tc_no'])
        ws.cell(row=row, column=3, value=item['kisi']['cihaz_id'])
        ws.cell(row=row, column=4, value=f"{item['prog']['baslangic_saati']} – {item['prog']['bitis_saati']}")

    row += 2
    ws[f'A{row}'] = f"Rapor Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}"

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()
