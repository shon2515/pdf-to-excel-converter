"""Conservative PDF table extraction and safe XLSX export."""
from dataclasses import dataclass
from io import BytesIO
import math
import re
from decimal import Decimal
import pdfplumber
import xlsxwriter
from aligned import extract_aligned

MAX_BYTES=25*1024*1024
MAX_PAGES=100
MAX_CELLS=300_000
MAX_TABLES=250
MAX_CELL_CHARS=32767

@dataclass
class Table:
    page:int
    number:int
    cells:list
    @property
    def rows(self): return len(self.cells)
    @property
    def columns(self): return len(self.cells[0])
    @property
    def sheet_name(self): return f"P{self.page:03d}_T{self.number:03d}"

@dataclass
class Result:
    total_pages:int
    pages:list
    tables:list
    strategy:str
    omitted:dict | None = None

def _validate(data):
    if len(data)>MAX_BYTES: raise ValueError("PDF exceeds the 25 MB application limit.")
    if not data or b"%PDF-" not in data[:1024]: raise ValueError("This is not a valid PDF file.")

def page_count(data):
    _validate(data)
    try:
        with pdfplumber.open(BytesIO(data)) as doc:
            count=len(doc.pages)
    except Exception as exc:
        raise ValueError("Cannot open PDF. It may be damaged or password-protected.") from exc
    if count<1: raise ValueError("No pages were found.")
    if count>MAX_PAGES: raise ValueError(f"This PDF has {count} pages. Split it into files of up to {MAX_PAGES} pages.")
    return count

def _grid(raw):
    width=max((len(row) for row in raw),default=0)
    if width<2 or len(raw)<2:return None
    cells=[[(str(x) if x is not None else "") for x in row]+[""]*(width-len(row)) for row in raw]
    cells=[row for row in cells if any(x.strip() for x in row)]
    if sum(sum(bool(x.strip()) for x in row)>=2 for row in cells)<2:return None
    if any(len(x)>MAX_CELL_CHARS for row in cells for x in row):
        raise ValueError("A cell is longer than Excel's limit of 32,767 characters.")
    return cells

def extract_tables(data,start=1,end=None,strategy="lines"):
    total=page_count(data)
    end=total if end is None else end
    if not 1<=start<=end<=total: raise ValueError("Invalid page range.")
    if strategy not in {"auto","lines","text"}:raise ValueError("Unknown extraction method.")
    settings={"vertical_strategy":"lines","horizontal_strategy":"lines"}
    tables, pages=[],[]
    omitted={}
    cells_used=0
    with pdfplumber.open(BytesIO(data)) as doc:
        for number in range(start,end+1):
            page=doc.pages[number-1]
            found=[]
            method="Ruled"
            try:
                if not page.chars:
                    pages.append({"Page":number,"Tables":0,"Status":"No selectable text — OCR needed or page blank"})
                    continue
                candidates=page.extract_tables(table_settings=settings) if strategy!="text" else []
                if strategy=="text" or (strategy=="auto" and not candidates):
                    method="Aligned"
                    candidates, outside=extract_aligned(page)
                    omitted[number]=outside
                for candidate in candidates:
                    grid=_grid(candidate)
                    if grid is not None:
                        found.append(grid)
            except Exception:
                pages.append({"Page":number,"Tables":0,"Status":"Extraction failed on this page"})
                continue
            finally:
                page.close()
            page_cells=sum(len(g)*len(g[0]) for g in found)
            if cells_used+page_cells>MAX_CELLS or len(tables)+len(found)>MAX_TABLES:
                raise ValueError("Extraction exceeds workbook limits. Select a smaller page range.")
            cells_used+=page_cells
            for i,g in enumerate(found,1):
                tables.append(Table(number,i,g))
            status="Review extracted tables" if found else "No table detected"
            if found and method=="Aligned":
                status=f"Aligned: review; {len(omitted.get(number,[]))} text lines outside detected tables"
            pages.append({"Page":number,"Tables":len(found),"Status":status})
    return Result(total,pages,tables,strategy,omitted)

# Optional conversion is deliberately conservative: no IDs with leading zeros,
# dates, currency, percentages or values exceeding Excel's precision.
NUMBER=re.compile(r"^-?(?:0|[1-9]\d*)(?:\.\d+)?$")
def simple_number(value):
    if not NUMBER.fullmatch(value): return None
    if value.startswith("-0") and value not in ("-0",) and not value.startswith("-0."):return None
    if len(value.lstrip("-").replace(".",""))>15:return None
    d=Decimal(value)
    if d==0 and value.startswith("-"):return None
    n=float(d)
    if not math.isfinite(n): return None
    return n

def export_xlsx(result,selected,header=False,convert_numbers=False):
    selected=set(selected)
    tables=[t for t in result.tables if t.sheet_name in selected]
    if not tables:raise ValueError("Select at least one table.")
    out=BytesIO()
    with xlsxwriter.Workbook(out,{"strings_to_formulas":False,"strings_to_urls":False}) as book:
        meta=book.add_worksheet("Summary")
        top=book.add_format({"bold":True,"font_color":"#FFFFFF","bg_color":"#23476B","text_wrap":True,"valign":"vcenter"})
        body=book.add_format({"text_wrap":True,"valign":"top"})
        numeric=book.add_format({"num_format":"0.###############","valign":"top"})
        meta.set_column("A:A",16);meta.set_column("B:B",22);meta.set_column("C:C",66)
        meta.write_row(0,0,["Page","Tables detected","Extraction status"],top)
        for r,p in enumerate(result.pages,1):
            meta.write_number(r,0,p["Page"]);meta.write_number(r,1,p["Tables"]);meta.write_string(r,2,p["Status"],body)
        row=len(result.pages)+3
        meta.write_row(row,0,["Sheet","Source page","Table number"],top)
        for i,t in enumerate(tables,row+1):
            meta.write_string(i,0,t.sheet_name);meta.write_number(i,1,t.page);meta.write_number(i,2,t.number)
        meta.freeze_panes(1,0)
        if result.omitted:
            outside=book.add_worksheet("Unassigned text")
            outside.set_column("A:A",12);outside.set_column("B:B",100)
            outside.write_row(0,0,["Page","Text outside aligned tables — review"],top)
            r=1
            for page,lines in result.omitted.items():
                for line in lines:
                    outside.write_number(r,0,page);outside.write_string(r,1,line[:MAX_CELL_CHARS],body);r+=1
        for t in tables:
            sheet=book.add_worksheet(t.sheet_name)
            if header:
                sheet.freeze_panes(1,0)
                if t.rows>1:sheet.autofilter(0,0,t.rows-1,t.columns-1)
            for c in range(t.columns):
                sample=[max((len(line) for line in row[c].splitlines()),default=0) for row in t.cells[:200]]
                sheet.set_column(c,c,min(40,max(13,max(sample,default=0)+2)))
            for r,row in enumerate(t.cells):
                for c,value in enumerate(row):
                    fmt=top if r==0 and header else body
                    n=simple_number(value) if convert_numbers and not(r==0 and header) else None
                    if n is not None:sheet.write_number(r,c,n,numeric)
                    elif value:sheet.write_string(r,c,value,fmt)
                    else:sheet.write_blank(r,c,None,fmt)
    return out.getvalue()
