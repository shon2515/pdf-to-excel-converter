# Smart PDF to Excel Converter 📄

Turn PDF tables into editable Excel spreadsheets without
the hassle of manual data entry.

A Python-based web application built to simplify document
processing and automate structured data extraction.

## Live Demo

[🚀 Try the Application](https://pdf-to-excel-converter-gjfhtocttooch8fzgilfjy.streamlit.app/)

## Features

- Automatic table detection
- Ruled and borderless table extraction
- Multi-page PDF processing
- Interactive and editable data preview
- Extraction review and validation
- Formatted Excel workbook export
- Built-in sample PDF documents

## How It Works

1. Upload a PDF or try a sample document.
2. Extract tables automatically.
3. Review and correct the extracted data.
4. Download the Excel workbook.

## Tech Stack

Python · Streamlit · Pandas · PDFPlumber · XlsxWriter · ReportLab

## Run Locally

```bash
git clone https://github.com/shon2515/pdf-to-excel-converter.git
cd pdf-to-excel-converter
pip install -r requirements.txt
streamlit run app.py
```

## Limitations

Designed for structured, text-based PDFs up to 25 MB
and 100 pages. Complex layouts may require manual review.
Scanned and password-protected PDFs are not supported.

## Author

**Shakhzod Boymatov**

AI Research Engineer | Machine Learning | Python Automation

[GitHub Profile](https://github.com/shon2515)
