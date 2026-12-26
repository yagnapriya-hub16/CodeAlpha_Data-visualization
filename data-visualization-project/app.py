from __future__ import annotations

from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from data_processing import (
    clean_dataset,
    dataset_profile,
    load_dataset,
    parse_date_columns,
)
from insights import build_insights
from visualization import build_chart, render_chart_png


APP_DIR = Path(__file__).resolve().parent
SAMPLE_FILE = APP_DIR / "sample_data.csv"

st.set_page_config(
    page_title="Insight Studio | Data Explorer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #f5f7fb; color: #172033; }
    [data-testid="stSidebar"] { background: #101b32; }
    [data-testid="stSidebar"] * { color: #edf2ff; }
    [data-testid="stSidebar"] .stButton button { color: #172033; }
    .hero { padding: 1.35rem 1.6rem; border-radius: 18px; margin-bottom: 1.2rem;
            background: linear-gradient(115deg, #172746 0%, #263f70 58%, #356c8c 100%);
            color: white; }
    .hero h1 { font-family: 'Manrope', sans-serif; font-size: 2rem; margin: 0; }
    .hero p { color: #d8e5f5; margin: .35rem 0 0; }
    .section-title { font-family: 'Manrope', sans-serif; font-weight: 700; color: #172033;
                     font-size: 1.2rem; margin: .65rem 0; }
    div[data-testid="stMetric"] { background: white; border: 1px solid #e8edf5;
        padding: 1rem; border-radius: 14px; box-shadow: 0 3px 12px rgba(24,42,74,.04); }
    div[data-testid="stMetricLabel"] { color: #64748b; }
    .note { color: #64748b; font-size: .9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def initialize_data() -> None:
    if "source_bytes" not in st.session_state:
        st.session_state.source_bytes = SAMPLE_FILE.read_bytes()
        st.session_state.source_name = SAMPLE_FILE.name
        st.session_state.source_fingerprint = "sample"
        st.session_state.clean_mode = "Keep as-is"


def select_dataset() -> pd.DataFrame:
    uploaded = st.sidebar.file_uploader(
        "Upload a dataset",
        type=["csv", "xlsx", "xls"],
        help="CSV and Excel files are supported. Excel workbooks use the first sheet.",
    )
    if uploaded is not None:
        fingerprint = f"{uploaded.name}:{uploaded.size}"
        if fingerprint != st.session_state.get("source_fingerprint"):
            st.session_state.source_bytes = uploaded.getvalue()
            st.session_state.source_name = uploaded.name
            st.session_state.source_fingerprint = fingerprint
            st.session_state.clean_mode = "Keep as-is"
    try:
        frame = load_dataset(
            BytesIO(st.session_state.source_bytes),
            st.session_state.source_name,
        )
        return parse_date_columns(frame)
    except (ValueError, OSError, ImportError) as error:
        st.error(f"Could not read this dataset: {error}")
        st.stop()


def apply_filters(frame: pd.DataFrame) -> pd.DataFrame:
    filtered = frame.copy()
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Dashboard filters")
    date_columns = list(filtered.select_dtypes(include=["datetime", "datetimetz"]).columns)
    if date_columns:
        date_col = st.sidebar.selectbox("Date column", date_columns)
        dates = filtered[date_col].dropna()
        if not dates.empty:
            start, end = st.sidebar.date_input(
                "Date range",
                value=(dates.min().date(), dates.max().date()),
                min_value=dates.min().date(),
                max_value=dates.max().date(),
                key="date_filter",
            )
            if start and end:
                values = filtered[date_col]
                filtered = filtered[
                    values.isna()
                    | values.dt.date.between(start, end)
                ]
    categories = list(filtered.select_dtypes(include=["object", "category", "bool"]).columns)
    if categories:
        category = st.sidebar.selectbox(
            "Category filter",
            ["All values"] + categories,
            key="category_filter_column",
        )
        if category != "All values":
            values = sorted(filtered[category].dropna().astype(str).unique().tolist())
            selected = st.sidebar.multiselect(
                f"Keep {category}",
                values,
                default=values,
                key=f"category_filter_{category}",
            )
            filtered = filtered[filtered[category].astype(str).isin(selected)]
    return filtered


def format_bytes(data: bytes, filename: str) -> None:
    st.download_button(
        "Download cleaned CSV",
        data=data,
        file_name=filename,
        mime="text/csv",
        use_container_width=True,
    )


initialize_data()
raw_data = select_dataset()
profile = dataset_profile(raw_data)

st.sidebar.markdown("# 📊 Insight Studio")
st.sidebar.caption("Explore data. Find patterns. Share evidence.")
st.sidebar.markdown(f"**Current file:** `{st.session_state.source_name}`")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigate",
    ["Overview", "Explore data", "Visualize", "Insights", "Downloads"],
    label_visibility="collapsed",
)

st.markdown(
    f"""
    <div class="hero">
      <h1>Make your data tell a story.</h1>
      <p>Explore <strong>{st.session_state.source_name}</strong> with interactive analysis and evidence-led insights.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("Data quality and cleaning", expanded=False):
    quality_left, quality_right = st.columns([2, 1])
    with quality_left:
        st.write(
            f"**{profile['duplicate_rows']:,}** exact duplicate rows · "
            f"**{profile['missing_cells']:,}** missing cells across "
            f"**{profile['columns_with_missing']}** columns."
        )
        st.caption(
            "Cleaning is optional. Choose a strategy to make a cleaned copy for the "
            "dashboard and exports; the uploaded source remains unchanged."
        )
    with quality_right:
        clean_mode = st.selectbox(
            "Missing values and duplicates",
            ["Keep as-is", "Drop duplicate rows", "Drop rows with missing values",
             "Impute numeric median / categorical mode"],
            key="clean_mode",
        )
    data = clean_dataset(raw_data, clean_mode)
    st.caption(
        f"Working dataset: {len(data):,} rows × {len(data.columns):,} columns "
        f"(source: {len(raw_data):,} rows)."
    )

if data.empty:
    st.warning("No rows remain after cleaning or filtering. Change the cleaning strategy or filters.")
    st.stop()

filtered_data = apply_filters(data)
if filtered_data.empty:
    st.warning("No records match the selected filters. Adjust the filters to continue.")
    st.stop()

numeric_columns = list(filtered_data.select_dtypes(include=np.number).columns)
categorical_columns = list(
    filtered_data.select_dtypes(include=["object", "category", "bool"]).columns
)
date_columns = list(filtered_data.select_dtypes(include=["datetime", "datetimetz"]).columns)

if page == "Overview":
    total_rows, total_columns, numeric_count, category_count = st.columns(4)
    total_rows.metric("Records in view", f"{len(filtered_data):,}", delta=f"{len(filtered_data) - len(data):+,} vs. working data")
    total_columns.metric("Features", f"{len(filtered_data.columns):,}")
    numeric_count.metric("Numeric features", f"{len(numeric_columns):,}")
    category_count.metric("Categorical features", f"{len(categorical_columns):,}")

    st.markdown('<div class="section-title">Dataset preview</div>', unsafe_allow_html=True)
    st.dataframe(filtered_data.head(10), use_container_width=True, hide_index=True)
    details, statistics = st.columns([1, 1])
    with details:
        st.markdown('<div class="section-title">Column profile</div>', unsafe_allow_html=True)
        schema = pd.DataFrame({
            "Column": filtered_data.columns,
            "Data type": filtered_data.dtypes.astype(str).values,
            "Missing": filtered_data.isna().sum().values,
            "Unique values": filtered_data.nunique(dropna=True).values,
        })
        st.dataframe(schema, use_container_width=True, hide_index=True)
    with statistics:
        st.markdown('<div class="section-title">Descriptive statistics</div>', unsafe_allow_html=True)
        st.dataframe(filtered_data.describe(include="all").transpose(), use_container_width=True)
    if len(numeric_columns) >= 2:
        st.markdown('<div class="section-title">Numeric correlation</div>', unsafe_allow_html=True)
        corr_fig = build_chart(filtered_data, "Heatmap", x=None, y=None, color=None)
        st.plotly_chart(corr_fig, use_container_width=True)

elif page == "Explore data":
    st.markdown('<div class="section-title">Explore the current selection</div>', unsafe_allow_html=True)
    st.caption(f"{len(filtered_data):,} rows × {len(filtered_data.columns):,} columns")
    st.dataframe(filtered_data, use_container_width=True, hide_index=True)
    if numeric_columns:
        st.markdown('<div class="section-title">Summary statistics</div>', unsafe_allow_html=True)
        st.dataframe(filtered_data[numeric_columns].describe().transpose(), use_container_width=True)

elif page == "Visualize":
    st.markdown('<div class="section-title">Build a chart</div>', unsafe_allow_html=True)
    chart_types = ["Bar", "Line", "Pie", "Histogram", "Scatter", "Box", "Heatmap", "Area"]
    chart_type = st.selectbox("Chart type", chart_types)
    left, right, third = st.columns(3)
    x_col = y_col = color_col = None
    if chart_type in ("Bar", "Pie", "Line", "Area", "Scatter", "Box"):
        with left:
            x_options = categorical_columns + date_columns + numeric_columns
            x_col = st.selectbox("X axis / category", x_options, key="chart_x")
    if chart_type in ("Bar", "Line", "Area", "Scatter", "Box"):
        with right:
            y_col = st.selectbox("Numeric value (Y)", numeric_columns, key="chart_y")
    elif chart_type == "Histogram":
        with left:
            y_col = st.selectbox("Numeric variable", numeric_columns, key="hist_value")
    elif chart_type == "Pie":
        with right:
            y_options = numeric_columns if numeric_columns else ["Record count"]
            y_col = st.selectbox("Slice size", y_options, key="pie_value")
    if chart_type in ("Bar", "Line", "Area", "Scatter", "Box"):
        with third:
            color_col = st.selectbox("Color / group (optional)", ["None"] + categorical_columns, key="chart_color")
            color_col = None if color_col == "None" else color_col
    if chart_type == "Heatmap":
        if len(numeric_columns) < 2:
            st.info("A correlation heatmap needs at least two numeric columns.")
        else:
            fig = build_chart(filtered_data, chart_type, x=None, y=None, color=None)
            st.plotly_chart(fig, use_container_width=True)
    elif (chart_type == "Histogram" and y_col) or (
        chart_type != "Histogram" and x_col and
        (chart_type in ("Pie",) or y_col is not None)
    ):
        try:
            fig = build_chart(filtered_data, chart_type, x=x_col, y=y_col, color=color_col)
            st.plotly_chart(fig, use_container_width=True)
            png = render_chart_png(filtered_data, chart_type, x=x_col, y=y_col, color=color_col)
            st.download_button(
                "Download chart as PNG",
                data=png,
                file_name=f"{chart_type.lower()}_chart.png",
                mime="image/png",
            )
        except (ValueError, TypeError) as error:
            st.error(f"This chart cannot be generated from the selected columns: {error}")
    else:
        st.info("Select columns to generate the chart.")

elif page == "Insights":
    st.markdown('<div class="section-title">Evidence-led findings</div>', unsafe_allow_html=True)
    if not numeric_columns:
        st.info("Add or select data with numeric values to generate statistical insights.")
    else:
        metric_col = st.selectbox("Metric to analyze", numeric_columns)
        category_options = ["None"] + categorical_columns
        category_col = st.selectbox("Compare categories (optional)", category_options)
        date_col = st.selectbox("Analyze trend (optional)", ["None"] + date_columns)
        findings = build_insights(
            filtered_data,
            metric=metric_col,
            category=None if category_col == "None" else category_col,
            date=None if date_col == "None" else date_col,
        )
        for finding in findings:
            st.info(finding)
    st.caption("Findings describe observed values and associations; they do not establish causation or business impact.")

elif page == "Downloads":
    st.markdown('<div class="section-title">Export your analysis</div>', unsafe_allow_html=True)
    st.write("Download the filtered, cleaned working data and analysis outputs.")
    csv_data = filtered_data.to_csv(index=False).encode("utf-8")
    format_bytes(csv_data, "cleaned_dataset.csv")
    stats = filtered_data.describe(include="all").transpose()
    stats_csv = stats.to_csv().encode("utf-8")
    st.download_button(
        "Download summary statistics",
        data=stats_csv,
        file_name="summary_statistics.csv",
        mime="text/csv",
        use_container_width=True,
    )
    report_insights = build_insights(
        filtered_data,
        metric=numeric_columns[0] if numeric_columns else None,
        category=categorical_columns[0] if categorical_columns else None,
        date=date_columns[0] if date_columns else None,
    )
    report_lines = [
        "# Data Analysis Report",
        "",
        f"- Source file: {st.session_state.source_name}",
        f"- Records analyzed: {len(filtered_data):,}",
        f"- Features: {len(filtered_data.columns):,}",
        f"- Duplicate rows in source: {profile['duplicate_rows']:,}",
        f"- Missing cells in source: {profile['missing_cells']:,}",
        "",
        "## Column types",
        *(f"- {column}: {dtype}" for column, dtype in filtered_data.dtypes.astype(str).items()),
        "",
        "## Descriptive statistics",
        stats.to_markdown(),
        "",
        "## Evidence-led findings",
        *(f"- {item}" for item in report_insights),
        "",
    ]
    st.download_button(
        "Download analysis report (Markdown)",
        data="\n".join(report_lines).encode("utf-8"),
        file_name="analysis_report.md",
        mime="text/markdown",
        use_container_width=True,
    )
    st.caption("PNG chart downloads are available from the Visualize page after generating a chart.")

st.markdown("---")
st.markdown(
    '<p class="note">Insight Studio · Use observed data to inform decisions, not replace domain expertise.</p>',
    unsafe_allow_html=True,
)
