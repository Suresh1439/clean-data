"""Plotly visualizations for the dashboard."""

import pandas as pd
import plotly.express as px


def missing_values_chart(frame: pd.DataFrame):
    counts = frame.isna().sum().loc[lambda values: values > 0].sort_values(ascending=False)
    if counts.empty:
        return None
    return px.bar(x=counts.index.astype(str), y=counts.values, labels={"x": "Column", "y": "Missing values"},
                  title="Missing values by column", color=counts.values, color_continuous_scale="Teal")


def numeric_distribution_chart(frame: pd.DataFrame):
    numeric = frame.select_dtypes(include="number")
    if numeric.empty:
        return None
    # Keep rendering predictable for wide and large datasets.
    sample = numeric.sample(n=min(len(numeric), 10_000), random_state=42) if len(numeric) > 10_000 else numeric
    long = sample.melt(var_name="Column", value_name="Value")
    return px.box(long, x="Column", y="Value", points="outliers", title="Numeric distributions")


def quality_chart(profile: dict):
    values = {"Missing": profile["missing_total"], "Duplicates": profile["duplicates"], "Outliers": profile["outliers"]}
    return px.bar(x=list(values), y=list(values.values()), labels={"x": "Issue", "y": "Count"},
                  title="Detected data quality issues", color=list(values), color_discrete_sequence=px.colors.qualitative.Set2)


def data_type_chart(profile: dict):
    values = {"Numeric": len(profile["numeric_columns"]), "Categorical / other": len(profile["categorical_columns"])}
    return px.pie(names=list(values), values=list(values.values()), hole=0.58, title="Column type distribution",
                  color_discrete_sequence=["#3268d8", "#86a6eb"])


def correlation_chart(frame: pd.DataFrame):
    numeric = frame.select_dtypes(include="number")
    if numeric.shape[1] < 2:
        return None
    if len(numeric) > 10_000:
        numeric = numeric.sample(n=10_000, random_state=42)
    correlation = numeric.corr()
    return px.imshow(correlation, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                     aspect="auto", title="Numeric column correlation")
