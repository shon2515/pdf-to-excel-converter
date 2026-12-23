"""Generate a deterministic two-page synthetic document in memory."""
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

def sample_pdf():
    output=BytesIO()
    doc=SimpleDocTemplate(output,title="Sample sales report",invariant=1)
    styles=getSampleStyleSheet()
    story=[]
    for page, rows in enumerate([
        [["Code","Product","Quantity","Unit price","Total"],["001","Laptop","2","800","1600"],["002","Monitor","5","200","1000"],["003","Keyboard","10","35","350"]],
        [["Code","Product","Quantity","Unit price","Total"],["004","Mouse","8","20","160"],["005","Headset","4","70","280"],["006","USB cable","12","8","96"]],
    ],1):
        story.extend([Paragraph(f"Sample sales report - page {page}",styles["Title"]),
                     Paragraph("Synthetic example. No real customer data.",styles["Normal"]),Spacer(1,24)])
        table=Table(rows,colWidths=[60,140,65,80,80])
        table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.7,colors.HexColor("#526A80")),
                                  ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#E0EAF6")),
                                  ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                                  ("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
        story.append(table)
        if page==1:story.append(PageBreak())
    doc.build(story)
    return output.getvalue()


def borderless_sample_pdf():
    """Original synthetic stock-report fixture with no drawn table lines."""
    from reportlab.pdfgen import canvas
    rows=[
        ["Category","Product","Units Sold","Units in Stock","Unit Price"],
        ["Beverages","Green tea","105","17","19"],
        ["Beverages","Sparkling mineral water","48","69","18"],
        ["Beverages","Guaraná soda","43","20","4.5"],
        ["Condiments","Chef's tomato sauce","77","0","21.35"],
        ["Confections","Dark chocolate bars","25","49","43.9"],
        ["Dairy Products","Fresh cream","85","112","2.5"],
    ]
    out=BytesIO()
    c=canvas.Canvas(out,invariant=1)
    c.setFont("Helvetica",18)
    c.drawString(35,780,"Sample stock report")
    c.setFont("Helvetica",10)
    c.drawString(35,753,"Synthetic example")
    for i,row in enumerate(rows):
        for x,v in zip([35,145,315,410,510],row):
            c.drawString(x,710-20*i,v)
    c.showPage()
    c.save()
    return out.getvalue(),rows
