"""Data quality profiling and statistics."""

from __future__ import annotations

import pandas as pd


def outlier_counts(frame: pd.DataFrame) -> dict[str, int]:
    """Return per-numeric-column IQR outlier counts, ignoring missing values."""
    result: dict[str, int] = {}
    for column in frame.select_dtypes(include="number").columns:
        values = frame[column].dropna()
        if values.empty:
            result[str(column)] = 0
            continue
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        if pd.isna(spread) or spread == 0:
            result[str(column)] = 0
        else:
            result[str(column)] = int(((values < q1 - 1.5 * spread) | (values > q3 + 1.5 * spread)).sum())
    return result


def profile_dataset(frame: pd.DataFrame) -> dict:
    rows, columns = frame.shape
    missing_by_column = frame.isna().sum().astype(int)
    missing = int(missing_by_column.sum())
    duplicates = int(frame.duplicated().sum())
    outliers = outlier_counts(frame)
    total_cells = rows * columns
    issues = missing + duplicates * max(columns, 1) + sum(outliers.values())
    quality = 100.0 if total_cells == 0 else max(0.0, 100.0 * (1 - min(issues, total_cells) / total_cells))
    numeric = list(frame.select_dtypes(include="number").columns)
    categorical = [c for c in frame.columns if c not in numeric]
    stats = frame.describe(include="all").transpose().reset_index(names="column") if columns else pd.DataFrame()
    return {
        "rows": rows,
        "columns": columns,
        "missing_total": missing,
        "missing_by_column": missing_by_column,
        "duplicates": duplicates,
        "numeric_columns": numeric,
        "categorical_columns": categorical,
        "outlier_counts": outliers,
        "outliers": sum(outliers.values()),
        "quality_score": round(quality, 1),
        "statistics": stats,
    }
