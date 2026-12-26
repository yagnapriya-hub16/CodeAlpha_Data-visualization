# Insight Studio — Interactive Data Visualization Dashboard

A beginner-friendly Python and Streamlit project for uploading, cleaning, exploring, visualizing, and reporting on tabular data. It uses pandas and NumPy for analysis, Plotly for interactive charts, and Matplotlib/Seaborn for downloadable PNGs.

## Features

- Load CSV and Excel (`.xlsx` and `.xls`) datasets, or start with the included sample.
- Inspect dataset dimensions, preview rows, column types, missing values, duplicates, and summary statistics.
- Choose whether to retain data as-is, remove duplicates, drop incomplete rows, or impute missing numeric/category values.
- Filter by detected date ranges and categorical values.
- Create bar, line, pie, histogram, scatter, box, correlation heatmap, and area charts.
- Generate evidence-led category, trend, correlation, range, and potential-outlier observations.
- Download the filtered cleaned data, summary statistics, Markdown report, and chart PNG.

## Project structure

```text
data-visualization-project/
├── app.py
├── visualization.py
├── data_processing.py
├── insights.py
├── requirements.txt
├── README.md
├── sample_data.csv
└── outputs/
```

`outputs/` is reserved for locally saved exports. Downloads are streamed directly by the app, so the folder does not need to be writable.

## Requirements

- Python 3.10 or newer
- pip

## Installation

Open a terminal in this folder and run:

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If script activation is blocked, run the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) and opens the dashboard in a browser.

## How to use

1. Start on **Overview** to see the sample dataset. Use **Upload a dataset** in the sidebar to replace it.
2. Open **Data quality and cleaning** to review missing cells/duplicates and optionally choose a cleaning strategy.
3. Use the sidebar date and category filters to scope the dashboard.
4. Review **Explore data** for rows, columns, and descriptive statistics.
5. In **Visualize**, select a chart and the relevant columns. Download the resulting chart as PNG.
6. In **Insights**, select a numeric metric and optional category/date columns. Findings describe data, not assumed business meaning or causality.
7. In **Downloads**, export filtered data, summary statistics, or a Markdown analysis report.

## Test checklist

- Launch with no upload; sample data should display and the date field should be recognized.
- Upload a CSV containing numeric, text, missing, and duplicate values. Check preview, cleaning strategies, and filters.
- Upload an `.xlsx` workbook and confirm that its first sheet loads.
- On **Visualize**, try each of the eight chart types using appropriate columns; download a PNG.
- Verify the Insights page produces observations for numeric metrics and doesn't claim a causal explanation.
- Download the CSV, statistics, and report; open each downloaded file.
- Try an unsupported extension or malformed CSV; the app should show an actionable error.

## Design notes

- Automatic date parsing is intentionally conservative; ambiguous date-like text may remain categorical.
- Missing values are not silently changed. Cleaning is explicit, and exports reflect the selected strategy and filters.
- Correlations and trends are descriptive. They should not be interpreted as causal evidence.

## Suggested demonstration

Start the app with the included data, show the KPI summary and schema, filter the date range, compare revenue by region, inspect a revenue trend, then export a PNG and Markdown report. Finish by uploading a dataset of your own to demonstrate the general-purpose workflow.
