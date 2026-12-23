# Smart PDF to Excel Converter

Extract structured data from text-based PDFs, review and correct the results, then export an Excel workbook.

## Features

- Automatic detection: ruled tables first, then borderless tables on pages with no ruled detections
- Whole-word alignment for regular borderless tables, avoiding fixed cuts through product names
- Two original sample PDFs, page-range selection and page-level extraction status
- Editable table preview with explicit Apply table corrections
- Unassigned text review and an Excel audit sheet for borderless extraction
- Formatted Excel workbooks with separate sheets, optional header filters and conservative numeric conversion

## Run locally

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_converter.py
python -m streamlit run app.py
```

## Scope

V1 supports selectable-text PDFs up to 25 MB and 100 pages.
Regular, single-line, consistently aligned borderless tables work best with the new method.
It requires at least three consecutive aligned populated rows; sparse rows, wrapped cells,
mixed layouts, and complex tables may be missed or split into separate tables.
Unassigned lines are not automatically classified as data; review them against the original PDF.
The automatic mode does not search for borderless tables on a page where ruled tables are detected.
OCR and password-protected PDF files are not supported.
Do not treat detection as a guarantee of accuracy or completeness.
No external AI or OCR service is used.

Python · Streamlit · pdfplumber · Pandas · XlsxWriter · ReportLab
