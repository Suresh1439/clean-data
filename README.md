# CleanData

CleanData is a local Streamlit platform for inspecting, cleaning, comparing, and exporting CSV and Excel datasets. It is designed for coursework and small data quality workflows. Uploaded data is held in the current Streamlit session; cleaning operations work on a copy, leaving the original available for comparison.

## Features

- Upload CSV files up to 500 MB and Excel XLS, XLSX, and XLSM files with readable status and validation errors. Oversized CSV files are rejected before parsing.
- Preview up to 100 rows and view row and column totals.
- Profile missing values, duplicate rows, numeric and categorical columns, IQR outliers, and descriptive statistics.
- Fill numeric gaps with mean or median, fill categorical gaps with mode, trim text whitespace, remove duplicates or selected columns, convert selected columns to numeric, and optionally clip or remove IQR outliers.
- Compare original and cleaned row counts, missing values, duplicate counts, and previews.
- Download cleaned data as CSV or Excel with a cleaning summary.
- Responsive dashboard pages for profiling, cleaning, before/after comparison, visualizations, and export.
- Interactive Plotly charts for quality issues, missing values, data types, numeric distributions, and numeric correlations.
- Session-cached dataset profiles and upload signatures to avoid parsing or profiling the same upload on every rerun.

## Technology stack

Python, Streamlit, Pandas, NumPy, Plotly, OpenPyXL, xlrd, and Pytest. No paid APIs or external services are used.

## Install and run (Windows PowerShell)

From the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
streamlit run app.py
```

The Streamlit server limit is configured in `.streamlit/config.toml` at 500 MB. The upload screen displays the filename and file size. If PowerShell blocks virtual environment activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. You can also install with `py -m pip install -r requirements.txt` and launch with `py -m streamlit run app.py`.

## Use

Open the local URL printed by Streamlit, normally `http://localhost:8501`. Use Dashboard, Upload Dataset, Data Profiling, Data Cleaning, Before & After, Visualizations, and Export Data from the sidebar to review and clean the dataset.

## Screenshots

Add screenshots here after launching the application:

- Dashboard: `![Dashboard](screenshots/dashboard.png)`
- Cleaning: `![Data cleaning](screenshots/cleaning.png)`
- Comparison: `![Comparison](screenshots/comparison.png)`

## Tests

Run the test suite from the project directory:

```powershell
python -m pytest -q
```

Tests cover CSV and Excel loading and exports, invalid and empty files, pre-read rejection of CSV uploads over 500 MB, missing and duplicate detection, cleaning behavior, outlier handling, and preservation of the original DataFrame.

## Project structure

```text
CleanData/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── modules/
│   ├── data_loader.py
│   ├── data_profiler.py
│   ├── data_cleaner.py
│   └── visualizations.py
└── tests/
    ├── test_loader.py
    └── test_cleaner.py
```
