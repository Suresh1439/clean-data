"""CleanData: a professional, non-destructive data quality workspace."""

from __future__ import annotations

import streamlit as st
import pandas as pd

from modules.data_cleaner import clean_dataset
from modules.data_loader import MAX_CSV_SIZE_BYTES, get_source_size, load_dataset, to_csv_bytes, to_excel_bytes
from modules.data_profiler import profile_dataset
from modules.visualizations import (
    correlation_chart,
    data_type_chart,
    missing_values_chart,
    numeric_distribution_chart,
    quality_chart,
)


st.set_page_config(page_title="CleanData | Data Quality Workspace", page_icon="📊", layout="wide")
st.markdown("""
<style>
:root { --navy:#13233f; --blue:#3268d8; --muted:#718096; --line:#e7ebf2; --surface:#ffffff; }
html, body, [class*="css"] {font-family:Inter, 'Segoe UI', sans-serif; color:var(--navy);}
.stApp {background:#f6f8fc;}
.block-container {max-width:1480px; padding:2rem 2.2rem 3rem;}
[data-testid="stSidebar"] {background:#fff; border-right:1px solid var(--line);}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {font-family:Inter, 'Segoe UI', sans-serif; letter-spacing:-.04em; color:var(--navy);}
[data-testid="stMetric"] {background:var(--surface); border:1px solid var(--line); padding:18px 20px; border-radius:16px; box-shadow:0 3px 12px rgba(26,46,82,.035);}
[data-testid="stMetricLabel"] {color:#718096; font-size:.82rem; font-weight:600;}
[data-testid="stMetricValue"] {font-family:Inter, 'Segoe UI', sans-serif; color:var(--navy); font-size:1.8rem;}
h1,h2,h3 {font-family:Inter, 'Segoe UI', sans-serif; letter-spacing:-.035em; color:var(--navy);}
h1 {font-size:2rem !important;}
.eyebrow {text-transform:uppercase; letter-spacing:.12em; color:#718096; font-size:.72rem; font-weight:700; margin-bottom:.35rem;}
.welcome {background:linear-gradient(115deg,#13233f,#214b84); padding:28px 32px; border-radius:20px; color:white; margin:0 0 22px; box-shadow:0 12px 30px rgba(27,55,100,.12);}
.welcome h1 {color:white; margin:0 0 6px; font-size:1.85rem !important;}
.welcome p {color:#d8e4f5; margin:0;}
.section-head {margin:1.6rem 0 .75rem;}
.muted {color:var(--muted);}
div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] {border-radius:14px; overflow:hidden;}
div.stButton > button[kind="primary"] {background:#3268d8; border-color:#3268d8; border-radius:10px; font-weight:600;}
div.stDownloadButton > button {border-radius:10px; font-weight:600;}
@media (max-width: 768px) {.block-container{padding:1rem .8rem 2rem}.welcome{padding:22px}.welcome h1{font-size:1.45rem !important}}
</style>
""", unsafe_allow_html=True)


def initialize_state() -> None:
    defaults = {
        "original_df": None,
        "cleaned_df": None,
        "original_profile": None,
        "cleaned_profile": None,
        "clean_summary": {},
        "filename": "dataset",
        "upload_size": None,
        "upload_signature": None,
        "dataset_revision": 0,
        "chart_cache": {},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def active_dataset():
    return st.session_state.cleaned_df if st.session_state.cleaned_df is not None else st.session_state.original_df


def active_profile():
    if st.session_state.cleaned_df is not None:
        if st.session_state.cleaned_profile is None:
            st.session_state.cleaned_profile = profile_dataset(st.session_state.cleaned_df)
        return st.session_state.cleaned_profile
    return st.session_state.original_profile


def file_signature(uploaded, size: int | None) -> tuple:
    # Streamlit assigns a stable file id to each upload; name and size are fallbacks.
    return (getattr(uploaded, "file_id", None), uploaded.name, size)


def cached_chart(name: str, factory):
    key = (st.session_state.dataset_revision, name, st.session_state.cleaned_df is not None)
    cache = st.session_state.chart_cache
    if key not in cache:
        cache[key] = factory()
    return cache[key]


def upload_control(key: str = "dataset_upload") -> None:
    uploaded = st.file_uploader(
        "Drop a dataset here or browse files", type=["csv", "xlsx", "xlsm", "xls"],
        help="CSV files can be up to 500 MB. Excel formats XLS, XLSX, and XLSM are supported.", key=key,
    )
    if uploaded is None:
        return
    size = get_source_size(uploaded)
    size_text = f"{size / (1024 * 1024):,.2f} MB" if size is not None else "Size unavailable"
    st.caption(f"**{uploaded.name}** · {size_text}")
    signature = file_signature(uploaded, size)
    if signature == st.session_state.upload_signature:
        st.success(f"Dataset ready · {uploaded.name}")
        return
    if uploaded.name.lower().endswith(".csv") and size is not None and size > MAX_CSV_SIZE_BYTES:
        st.error("CSV file exceeds the 500 MB upload limit. Choose a smaller file.")
        return
    try:
        with st.spinner(f"Loading {uploaded.name}…"):
            frame = load_dataset(uploaded, uploaded.name)
            profile = profile_dataset(frame)
        st.session_state.original_df = frame
        st.session_state.cleaned_df = None
        st.session_state.original_profile = profile
        st.session_state.cleaned_profile = None
        st.session_state.clean_summary = {}
        st.session_state.filename = uploaded.name.rsplit(".", 1)[0]
        st.session_state.upload_size = size
        st.session_state.upload_signature = signature
        st.session_state.dataset_revision += 1
        st.session_state.chart_cache = {}
        st.success(f"Loaded {uploaded.name} · {size_text}")
    except (ValueError, OSError, MemoryError) as exc:
        st.error(f"Could not load this dataset: {exc}")


def preview(frame, height: int = 360) -> None:
    st.dataframe(frame.head(100), use_container_width=True, height=height, hide_index=True)
    st.caption(f"Showing up to 100 of {len(frame):,} rows")


def kpi_row(profile: dict) -> None:
    cards = st.columns(4)
    cards[0].metric("Total rows", f"{profile['rows']:,}")
    cards[1].metric("Total columns", f"{profile['columns']:,}")
    cards[2].metric("Missing values", f"{profile['missing_total']:,}")
    cards[3].metric("Duplicate rows", f"{profile['duplicates']:,}")


initialize_state()
with st.sidebar:
    st.markdown("## ◈ CleanData")
    st.caption("DATA QUALITY WORKSPACE")
    st.divider()
    page = st.radio("Workspace", [
        "Dashboard", "Upload Dataset", "Data Profiling", "Data Cleaning",
        "Before & After", "Visualizations", "Export Data", "About Project",
    ], label_visibility="collapsed")
    st.divider()
    if st.session_state.original_df is not None:
        st.markdown("**Current dataset**")
        st.caption(st.session_state.filename)
        st.caption(f"{len(st.session_state.original_df):,} rows · {len(st.session_state.original_df.columns):,} columns")
    else:
        st.caption("Upload a dataset to begin profiling and cleaning.")

original = st.session_state.original_df
cleaned = active_dataset()
profile = active_profile()

if page == "Dashboard":
    st.markdown('<div class="welcome"><div class="eyebrow" style="color:#b9cbea">CLEAN DATA, CLEARLY</div><h1>Good data starts with a clear view.</h1><p>Profile quality, apply safe cleanup, and export a dataset ready for analysis.</p></div>', unsafe_allow_html=True)
    if original is None:
        st.markdown("### Start with a dataset")
        st.write("Upload CSV or Excel data to see its quality overview and recommended cleanup opportunities.")
        upload_control("dashboard_upload")
        st.caption("Supported: CSV up to 500 MB · XLS · XLSX · XLSM")
    else:
        with st.expander("Upload another dataset"):
            upload_control("dashboard_upload")
        kpi_row(profile)
        st.markdown('<div class="section-head"><div class="eyebrow">OVERVIEW</div><h3>Data quality at a glance</h3></div>', unsafe_allow_html=True)
        left, right = st.columns([1.05, 1])
        with left:
            st.plotly_chart(cached_chart("quality", lambda: quality_chart(profile)), use_container_width=True, config={"displayModeBar": False})
        with right:
            st.metric("Data quality score", f"{profile['quality_score']:.1f}%", help="A simple score based on missing values, duplicates, and detected IQR outliers.")
            type_chart = cached_chart("types", lambda: data_type_chart(profile))
            st.plotly_chart(type_chart, use_container_width=True, config={"displayModeBar": False})
        st.markdown('<div class="section-head"><div class="eyebrow">DATA PREVIEW</div><h3>First 100 rows</h3></div>', unsafe_allow_html=True)
        preview(cleaned)
        st.caption(f"Recent dataset · {st.session_state.filename} · {st.session_state.upload_size / (1024 * 1024):,.2f} MB" if st.session_state.upload_size is not None else st.session_state.filename)

elif page == "Upload Dataset":
    st.markdown('<div class="eyebrow">WORKSPACE / UPLOAD</div>', unsafe_allow_html=True)
    st.title("Upload dataset")
    st.write("Import a dataset to begin. CleanData keeps your original upload available throughout the session.")
    upload_control("dataset_upload")
    if original is not None:
        st.markdown("### Dataset preview")
        kpi_row(st.session_state.original_profile)
        preview(original, 420)

elif page == "Data Profiling":
    st.markdown('<div class="eyebrow">WORKSPACE / PROFILE</div>', unsafe_allow_html=True)
    st.title("Data profiling")
    if original is None:
        st.info("Upload a dataset to view its profile.")
    else:
        kpi_row(profile)
        st.markdown("### Columns and missingness")
        frame = cleaned
        missing = profile["missing_by_column"]
        info = pd.DataFrame({
            "Column": frame.columns.astype(str),
            "Data type": [str(frame[column].dtype) for column in frame.columns],
            "Missing": [int(missing[column]) for column in frame.columns],
            "Missing %": [(float(missing[column]) / len(frame) * 100) if len(frame) else 0 for column in frame.columns],
            "Unique values": [int(frame[column].nunique(dropna=True)) for column in frame.columns],
        })
        st.dataframe(info, use_container_width=True, hide_index=True)
        chart = cached_chart("profile_missing", lambda: missing_values_chart(frame))
        if chart is not None:
            st.plotly_chart(chart, use_container_width=True, config={"displayModeBar": False})
        st.markdown("### Descriptive statistics")
        st.dataframe(profile["statistics"], use_container_width=True, hide_index=True)

elif page == "Data Cleaning":
    st.markdown('<div class="eyebrow">WORKSPACE / CLEAN</div>', unsafe_allow_html=True)
    st.title("Data cleaning")
    if original is None:
        st.info("Upload a dataset first.")
    else:
        st.caption("Every run starts from the original upload. Your source DataFrame remains unchanged.")
        col_a, col_b = st.columns(2)
        with col_a:
            numeric_strategy = st.selectbox("Numeric missing values", ["median", "mean"], format_func=str.title)
            fill_categorical = st.checkbox("Fill categorical gaps with mode", value=True)
            remove_duplicates = st.checkbox("Remove duplicate rows", value=True)
        with col_b:
            trim_whitespace = st.checkbox("Trim text whitespace", value=True)
            convert_columns = st.multiselect("Convert columns to numeric", list(original.columns))
            remove_columns = st.multiselect("Remove columns", list(original.columns))
            handle_outliers = st.checkbox("Handle numeric outliers (IQR)")
            outlier_strategy = st.selectbox("Outlier action", ["clip", "remove"], disabled=not handle_outliers)
        if st.button("Apply cleaning", type="primary"):
            try:
                result, summary = clean_dataset(
                    original, numeric_strategy=numeric_strategy, fill_categorical=fill_categorical,
                    remove_duplicates=remove_duplicates, trim_whitespace=trim_whitespace,
                    convert_numeric=convert_columns, remove_columns=remove_columns,
                    handle_outliers=handle_outliers, outlier_strategy=outlier_strategy,
                )
                st.session_state.cleaned_df = result
                st.session_state.cleaned_profile = profile_dataset(result)
                st.session_state.clean_summary = summary
                st.session_state.dataset_revision += 1
                st.session_state.chart_cache = {}
                cleaned, profile = result, st.session_state.cleaned_profile
                st.success("Cleaning applied to a copy of the original dataset.")
            except (ValueError, TypeError, MemoryError) as exc:
                st.error(f"Cleaning could not be applied: {exc}")
        if st.session_state.clean_summary:
            st.markdown("### Cleaning summary")
            st.dataframe(pd.DataFrame([st.session_state.clean_summary]), hide_index=True, use_container_width=True)
        st.markdown("### Cleaned preview")
        preview(cleaned)

elif page == "Before & After":
    st.markdown('<div class="eyebrow">WORKSPACE / COMPARISON</div>', unsafe_allow_html=True)
    st.title("Before and after")
    if original is None:
        st.info("Upload a dataset to compare cleaning results.")
    else:
        before = st.session_state.original_profile
        after = profile
        metrics = st.columns(4)
        metrics[0].metric("Rows", f"{before['rows']:,} → {after['rows']:,}", delta=after["rows"] - before["rows"])
        metrics[1].metric("Columns", f"{before['columns']:,} → {after['columns']:,}", delta=after["columns"] - before["columns"])
        metrics[2].metric("Missing values", f"{before['missing_total']:,} → {after['missing_total']:,}", delta=after["missing_total"] - before["missing_total"])
        metrics[3].metric("Duplicate rows", f"{before['duplicates']:,} → {after['duplicates']:,}", delta=after["duplicates"] - before["duplicates"])
        left, right = st.columns(2)
        with left:
            st.markdown("### Original dataset")
            preview(original)
        with right:
            st.markdown("### Current cleaned dataset")
            preview(cleaned)

elif page == "Visualizations":
    st.markdown('<div class="eyebrow">WORKSPACE / VISUALIZE</div>', unsafe_allow_html=True)
    st.title("Visual analytics")
    if original is None:
        st.info("Upload a dataset to explore its visual profile.")
    else:
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.plotly_chart(cached_chart("types", lambda: data_type_chart(profile)), use_container_width=True, config={"displayModeBar": False})
        with chart_right:
            st.plotly_chart(cached_chart("quality", lambda: quality_chart(profile)), use_container_width=True, config={"displayModeBar": False})
        missing_chart = cached_chart("missing", lambda: missing_values_chart(cleaned))
        if missing_chart is not None:
            st.plotly_chart(missing_chart, use_container_width=True, config={"displayModeBar": False})
        distribution = cached_chart("distribution", lambda: numeric_distribution_chart(cleaned))
        if distribution is not None:
            st.plotly_chart(distribution, use_container_width=True, config={"displayModeBar": False})
        corr = cached_chart("correlation", lambda: correlation_chart(cleaned))
        if corr is not None:
            st.plotly_chart(corr, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Correlation heatmap needs at least two numeric columns.")

elif page == "Export Data":
    st.markdown('<div class="eyebrow">WORKSPACE / EXPORT</div>', unsafe_allow_html=True)
    st.title("Export cleaned data")
    if original is None:
        st.info("Upload a dataset to prepare exports.")
    else:
        st.success(f"Ready to export · {len(cleaned):,} rows × {len(cleaned.columns):,} columns")
        if st.session_state.clean_summary:
            st.markdown("### Applied cleaning")
            st.dataframe(pd.DataFrame([st.session_state.clean_summary]), hide_index=True, use_container_width=True)
        stem = st.session_state.filename
        left, right = st.columns(2)
        left.download_button("Download cleaned CSV", to_csv_bytes(cleaned), f"{stem}_cleaned.csv", "text/csv", use_container_width=True)
        right.download_button("Download cleaned Excel", to_excel_bytes(cleaned), f"{stem}_cleaned.xlsx",
                              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

else:
    st.markdown('<div class="eyebrow">CLEANData / ABOUT</div>', unsafe_allow_html=True)
    st.title("About CleanData")
    st.write("CleanData is a local data quality workspace built for safe dataset inspection and cleanup.")
    st.markdown("""
    **Technology**  
    Python · Streamlit · Pandas · NumPy · Plotly · OpenPyXL

    **Workflow**  
    Upload a CSV or Excel workbook, inspect its profile, choose cleaning operations, compare results, and export a clean copy.

    **Data handling**  
    Data is processed in the local Streamlit session. The uploaded DataFrame is preserved and cleaning is applied to a separate result.
    """)
