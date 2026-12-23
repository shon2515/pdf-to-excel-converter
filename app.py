from hashlib import sha256
from dataclasses import replace
from pathlib import Path

import pandas as pd
import streamlit as st

from converter import (
    page_count,
    extract_tables,
    export_xlsx,
    MAX_CELLS,
    MAX_CELL_CHARS
)

from sample import sample_pdf, borderless_sample_pdf


# Page configuration

st.set_page_config(
    page_title="Smart PDF to Excel Converter",
    page_icon="📄",
    layout="wide"
)


# Dashboard styling

st.markdown("""
<style>

.block-container {
    max-width: 1250px;
    padding-top: 2.5rem;
    padding-bottom: 3rem;
}

[data-testid="stMetric"] {
    border: 1px solid rgba(21,49,69,.15);
    border-radius: 12px;
    padding: 18px;
}

[data-testid="stSidebar"] {
    border-right: 1px solid #dbe5e8;
}

h1 {
    letter-spacing: -.035em;
    font-size: 2.3rem;
}

</style>
""", unsafe_allow_html=True)


# Sidebar

st.sidebar.title("PDF → Excel")
st.sidebar.caption("Document conversion")

source = st.sidebar.radio(
    "Data source",
    ["Try sample PDF", "Upload your PDF"]
)

demo = source == "Try sample PDF"


# Main title

st.title("Smart PDF to Excel Converter")

st.caption(
    "Extract tables from text-based PDF documents "
    "and review them before exporting to Excel."
)


# Load PDF

if demo:

    demo_layout = st.sidebar.radio(
        "Sample layout",
        [
            "Ruled sales report",
            "Borderless stock report"
        ]
    )

    if demo_layout == "Ruled sales report":

        data = sample_pdf()
        name = "sample_sales_report.pdf"

    else:

        data, _ = borderless_sample_pdf()
        name = "sample_stock_report.pdf"

    st.sidebar.download_button(
        "Download sample PDF",
        data=data,
        file_name=name,
        mime="application/pdf"
    )

else:

    uploaded = st.sidebar.file_uploader(
        "Choose a PDF",
        type=["pdf"]
    )

    if uploaded is None:

        st.session_state.pop("extracted", None)

        st.info(
            "Upload a PDF in the sidebar, "
            "or try the built-in sample."
        )

        st.stop()

    data = uploaded.getvalue()
    name = uploaded.name


# Validate PDF

digest = sha256(data).hexdigest()

try:

    total = page_count(data)

except ValueError as exc:

    st.error(str(exc))
    st.stop()


# Extraction settings

st.sidebar.divider()

st.sidebar.subheader("Extraction settings")

first = st.sidebar.number_input(
    "First page",
    min_value=1,
    max_value=total,
    value=1,
    key=f"first_{digest}"
)

last = st.sidebar.number_input(
    "Last page",
    min_value=1,
    max_value=total,
    value=total,
    key=f"last_{digest}"
)

mode = st.sidebar.radio(
    "Table layout",
    [
        "Automatic",
        "Ruled tables",
        "Borderless tables"
    ]
)

strategy = {
    "Automatic": "auto",
    "Ruled tables": "lines",
    "Borderless tables": "text"
}[mode]

signature = (digest, first, last, strategy)

button = st.sidebar.button(
    "Extract tables",
    type="primary",
    width="stretch"
)

if strategy == "text":

    st.sidebar.caption(
        "Uses whole words and recurring column "
        "alignment. Review irregular rows."
    )

elif strategy == "auto":

    st.sidebar.caption(
        "Tries ruled extraction first, then "
        "borderless extraction when no ruled "
        "tables are found."
    )

st.sidebar.caption(
    "25 MB · 100 pages per file. No OCR in V1."
)

if first > last:

    st.warning(
        "First page must be before "
        "or equal to last page."
    )

    st.stop()


# Extract PDF tables

saved = st.session_state.get("extracted")

if saved and saved[0][0] != digest:

    st.session_state.pop("extracted", None)
    saved = None


if button or (demo and saved is None):

    try:

        with st.spinner("Extracting tables..."):

            result = extract_tables(
                data,
                int(first),
                int(last),
                strategy
            )

        st.session_state["extracted"] = (
            signature,
            result
        )

        st.session_state["edits"] = {}

        st.session_state["edit_revision"] = (
            st.session_state.get("edit_revision", 0) + 1
        )

        saved = (signature, result)

    except (ValueError, RuntimeError) as exc:

        st.session_state.pop("extracted", None)

        st.error(str(exc))
        st.stop()

    except Exception:

        st.session_state.pop("extracted", None)

        st.error(
            "The document could not be processed. "
            "Try a smaller, unencrypted PDF."
        )

        st.stop()


# Display file name

st.text(name)

if not saved or saved[0] != signature:

    st.info(
        "Click Extract tables to process "
        "the selected document and settings."
    )

    st.stop()

result = saved[1]


# Dashboard metrics

a, b, c, d = st.columns(4)

a.metric(
    "PDF pages",
    total
)

b.metric(
    "Pages checked",
    len(result.pages)
)

c.metric(
    "Tables detected",
    len(result.tables)
)

d.metric(
    "Table rows",
    sum(t.rows for t in result.tables)
)


# Missing table notification

if any(p["Tables"] == 0 for p in result.pages):

    st.warning(
        "Some selected pages produced no tables. "
        "Check the page report. The workbook will "
        "include only selected detected tables."
    )


# Page report

st.subheader("Page report")

st.dataframe(
    pd.DataFrame(result.pages),
    hide_index=True,
    width="stretch"
)


# Unassigned text review

if result.omitted:

    with st.expander(
        "Unassigned source text — check for missing rows"
    ):

        st.caption(
            "Titles, notes and irregular rows may "
            "appear here. These lines are exported "
            "on a separate sheet."
        )

        for page, lines in result.omitted.items():

            if lines:

                st.text(f"Page {page}")

                st.text("\n".join(lines))


# No tables found

if not result.tables:

    st.info(
        "No extractable table found. "
        "Try the other table layout. "
        "Scanned documents require OCR."
    )

    st.stop()


# Table summary

st.subheader("Review tables")

summaries = [
    {
        "Table": t.sheet_name,
        "Page": t.page,
        "Rows": t.rows,
        "Columns": t.columns
    }
    for t in result.tables
]

st.dataframe(
    pd.DataFrame(summaries),
    hide_index=True,
    width="stretch"
)


# Select table

labels = {
    t.sheet_name: t
    for t in result.tables
}

preview = st.selectbox(
    "Preview table",
    list(labels),
    format_func=lambda s: (
        f"Page {labels[s].page} · "
        f"Table {labels[s].number}"
    )
)

t = labels[preview]


# Editable table preview

edits = st.session_state.setdefault(
    "edits",
    {}
)

base = edits.get(
    preview,
    t.cells
)

st.caption(
    "Compare with the original PDF. "
    "You can correct cells and add or delete rows. "
    "The first row is included in the preview."
)

with st.form("edit_table"):

    revised = st.data_editor(
        pd.DataFrame(
            base,
            columns=[
                f"Column {i + 1}"
                for i in range(t.columns)
            ]
        ),
        key=(
            f"editor_{digest}_{preview}_"
            f"{st.session_state.get('edit_revision', 0)}"
        ),
        hide_index=True,
        width="stretch",
        num_rows="dynamic",
        height=min(
            480,
            80 + 35 * len(base)
        )
    )

    commit = st.form_submit_button(
        "Apply table corrections"
    )


# Validate edited data

if commit:

    corrected = (
        revised
        .fillna("")
        .astype(str)
        .values
        .tolist()
    )

    if not corrected or not any(
        any(v.strip() for v in row)
        for row in corrected
    ):

        st.warning(
            "Keep at least one nonempty row."
        )

    elif any(
        len(v) > MAX_CELL_CHARS
        for row in corrected
        for v in row
    ):

        st.error(
            "A cell is too long for Excel."
        )

    elif (
        sum(
            len(
                edits.get(x.sheet_name, x.cells)
            ) * x.columns
            for x in result.tables
            if x.sheet_name != preview
        )
        + len(corrected) * t.columns
        > MAX_CELLS
    ):

        st.error(
            "Workbook cell limit exceeded."
        )

    else:

        edits[preview] = corrected

        st.session_state["edit_revision"] = (
            st.session_state.get("edit_revision", 0) + 1
        )

        st.rerun()


if preview in edits:

    st.caption(
        "Saved corrections will be used "
        "in the Excel export."
    )


# Prepare corrected tables

effective = replace(
    result,
    tables=[
        replace(
            x,
            cells=edits.get(
                x.sheet_name,
                x.cells
            )
        )
        for x in result.tables
    ]
)


# Excel export section

st.subheader("Export Excel")

options = st.multiselect(
    "Tables to include",
    list(labels),
    default=list(labels),
    format_func=lambda s: (
        f"Page {labels[s].page} · "
        f"Table {labels[s].number}"
    )
)

col1, col2 = st.columns(2)

header = col1.checkbox(
    "Style first row as headers",
    value=True
)

numbers = col2.checkbox(
    "Convert simple numeric strings to Excel numbers",
    value=False,
    help=(
        "Off preserves text and formatting-sensitive "
        "IDs. If enabled, plain numeric values may "
        "lose trailing zeros."
    )
)

if numbers:

    st.caption(
        "Leading-zero codes, long identifiers, "
        "currency strings and nonnumeric values "
        "stay as text."
    )


# Generate Excel workbook

if options:

    try:

        excel = export_xlsx(
            effective,
            options,
            header,
            numbers
        )

        stem = Path(name).stem or "converted"

        st.download_button(
            label="Download Excel workbook",
            data=excel,
            file_name=f"{stem}.xlsx",
            mime=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            ),
            type="primary"
        )

        st.caption(
            "Each table gets its own sheet, "
            "plus a page report and unassigned "
            "text if applicable. Apply any "
            "corrections before downloading."
        )

    except Exception as e:

        st.error(
            f"Excel export error: "
            f"{type(e).__name__}: {e}"
        )

        st.exception(e)

else:

    st.info(
        "Select at least one table to export."
    )


# Footer

st.divider()

st.caption(
    "V1 supports selectable-text PDFs. "
    "Review extraction for accuracy. "
    "OCR, encrypted files and arbitrary layouts "
    "are not supported. Avoid uploading sensitive "
    "documents to a public hosted demo."
)