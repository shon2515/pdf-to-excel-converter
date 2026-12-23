import unittest
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from reportlab.pdfgen import canvas
from reportlab.lib.pdfencrypt import StandardEncryption
from sample import sample_pdf, borderless_sample_pdf
from converter import Table, Result, extract_tables, export_xlsx, page_count, simple_number

def make_pdf(text=None,password=None):
    output=BytesIO()
    encryption=StandardEncryption(password) if password else None
    c=canvas.Canvas(output,encrypt=encryption)
    if text:c.drawString(80,720,text)
    else:c.rect(80,600,200,90)
    c.showPage();c.save()
    return output.getvalue()

class TestConverter(unittest.TestCase):
    def test_multipage(self):
        result=extract_tables(sample_pdf())
        self.assertEqual(result.total_pages,2)
        self.assertEqual(len(result.tables),2)
        self.assertEqual(result.tables[0].cells[1],["001","Laptop","2","800","1600"])
        self.assertEqual(result.tables[1].cells[-1],["006","USB cable","12","8","96"])
        self.assertEqual(extract_tables(sample_pdf(),2,2).tables[0].page,2)
    def test_no_table(self):
        result=extract_tables(make_pdf("This document contains prose only."))
        self.assertFalse(result.tables)
        self.assertEqual(result.pages[0]["Status"],"No table detected")
    def test_no_text(self):
        result=extract_tables(make_pdf())
        self.assertFalse(result.tables)
        self.assertIn("No selectable text",result.pages[0]["Status"])
    def test_bad_pdf(self):
        for invalid in [b"bad file",b"%PDF-1.4\nbroken",make_pdf("Secret",password="locked")]:
            with self.assertRaises(ValueError):page_count(invalid)
    def test_literal_export(self):
        table=Table(1,1,[["ID","Value"],["001","=2+2"],["002","https://example.com"],["003","15"]])
        r=Result(1,[{"Page":1,"Tables":1,"Status":"Review"}],[table],"lines")
        data=export_xlsx(r,[table.sheet_name],True,True)
        with ZipFile(BytesIO(data)) as z:
            sheet=ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
            ns={"x":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            self.assertFalse(sheet.findall(".//x:f",ns))
            self.assertFalse(sheet.findall(".//x:hyperlink",ns))
            self.assertEqual(sheet.find(".//x:c[@r='A2']",ns).attrib["t"],"s")
            self.assertEqual(sheet.find(".//x:c[@r='B4']/x:v",ns).text,"15")
    def test_borderless_exact(self):
        data, expected=borderless_sample_pdf()
        for mode in ("auto","text"):
            result=extract_tables(data,strategy=mode)
            self.assertEqual(len(result.tables),1)
            self.assertEqual(result.tables[0].cells,expected)
            self.assertEqual(result.tables[0].columns,5)
            self.assertEqual(result.omitted[1],["Sample stock report","Synthetic example"])
    def test_auto_ruled(self):
        self.assertEqual(extract_tables(sample_pdf(),strategy="auto").tables,
                         extract_tables(sample_pdf(),strategy="lines").tables)
    def test_borderless_prose(self):
        self.assertFalse(extract_tables(make_pdf("This document contains prose only."),strategy="auto").tables)
    def test_borderless_export(self):
        data,expected=borderless_sample_pdf()
        result=extract_tables(data,strategy="auto")
        output=export_xlsx(result,[result.tables[0].sheet_name],True,True)
        with ZipFile(BytesIO(output)) as z:
            ns={"x":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            ss=ET.fromstring(z.read("xl/sharedStrings.xml"))
            strings=["".join(si.itertext()) for si in ss]
            sheet=ET.fromstring(z.read("xl/worksheets/sheet3.xml"))
            cells=sheet.findall(".//x:c",ns)
            actual=[]
            for row in sheet.findall(".//x:row",ns):
                vals=[]
                for cell in row.findall("x:c",ns):
                    val=cell.find("x:v",ns).text
                    vals.append(strings[int(val)] if cell.get("t")=="s" else val)
                actual.append(vals)
            self.assertEqual(actual,expected)
    def test_many_rows_and_title(self):
        buf=BytesIO()
        c=canvas.Canvas(buf,pagesize=(680,920))
        c.setFont("Helvetica",16)
        c.drawString(40,880,"Inventory report for July")
        c.setFont("Helvetica",10)
        expected=[["Category","Product","Units Sold","Units in Stock","Unit Price"]]
        for i in range(41):
            expected.append(["Beverages",["Long product name","Sparkling water","Crème fraîche"][i%3],str(i+1),"17","4.5"])
        for i,row in enumerate(expected):
            for x,v in zip([40,150,320,420,550],row):
                c.drawString(x,845-i*18,v)
        c.save()
        r=extract_tables(buf.getvalue(),strategy="auto")
        self.assertEqual(len(r.tables),1)
        self.assertEqual(r.tables[0].cells,expected)
        self.assertEqual(len(r.omitted[1]),1)
    def test_numeric(self):
        self.assertIsNone(simple_number("001"))
        self.assertIsNone(simple_number("1234567890123456"))
        self.assertIsNone(simple_number("=3"))
        self.assertEqual(simple_number("12.5"),12.5)

if __name__=="__main__":unittest.main()
