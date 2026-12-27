"""Non-destructive data cleaning operations."""

from __future__ import annotations

import pandas as pd


def clean_dataset(
    frame: pd.DataFrame,
    *,
    numeric_strategy: str = "median",
    fill_categorical: bool = True,
    remove_duplicates: bool = True,
    trim_whitespace: bool = True,
    convert_numeric: list[str] | None = None,
    remove_columns: list[str] | None = None,
    handle_outliers: bool = False,
    outlier_strategy: str = "clip",
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Return a cleaned copy and an operation summary; never mutate ``frame``."""
    result = frame.copy(deep=True)
    summary = {"numeric_missing_filled": 0, "categorical_missing_filled": 0, "duplicates_removed": 0,
               "cells_trimmed": 0, "columns_converted": 0, "outliers_handled": 0}

    columns_to_remove = [column for column in (remove_columns or []) if column in result.columns]
    if columns_to_remove:
        result = result.drop(columns=columns_to_remove)
        summary["columns_removed"] = len(columns_to_remove)
    else:
        summary["columns_removed"] = 0

    if trim_whitespace:
        for column in result.select_dtypes(include=["object", "string"]).columns:
            before = result[column]
            after = before.map(lambda value: value.strip() if isinstance(value, str) else value)
            summary["cells_trimmed"] += int((before.astype("string") != after.astype("string")).fillna(False).sum())
            result[column] = after

    for column in result.select_dtypes(include="number").columns:
        count = int(result[column].isna().sum())
        if count:
            if numeric_strategy not in {"mean", "median"}:
                raise ValueError("numeric_strategy must be 'mean' or 'median'.")
            value = result[column].mean() if numeric_strategy == "mean" else result[column].median()
            if pd.notna(value):
                result[column] = result[column].fillna(value)
                summary["numeric_missing_filled"] += count

    if fill_categorical:
        for column in result.columns:
            if column in result.select_dtypes(include="number").columns:
                continue
            count = int(result[column].isna().sum())
            modes = result[column].mode(dropna=True)
            if count and not modes.empty:
                result[column] = result[column].fillna(modes.iloc[0])
                summary["categorical_missing_filled"] += count

    for column in convert_numeric or []:
        if column not in result.columns:
            continue
        converted = pd.to_numeric(result[column], errors="coerce")
        if not converted.equals(result[column]):
            result[column] = converted
            summary["columns_converted"] += 1

    if handle_outliers:
        for column in result.select_dtypes(include="number").columns:
            values = result[column].dropna()
            if values.empty:
                continue
            q1, q3 = values.quantile([0.25, 0.75])
            spread = q3 - q1
            if pd.isna(spread) or spread == 0:
                continue
            low, high = q1 - 1.5 * spread, q3 + 1.5 * spread
            mask = (result[column] < low) | (result[column] > high)
            summary["outliers_handled"] += int(mask.sum())
            if outlier_strategy == "clip":
                result[column] = result[column].clip(low, high)
            elif outlier_strategy == "remove":
                result = result.loc[~mask].copy()
            else:
                raise ValueError("outlier_strategy must be 'clip' or 'remove'.")

    # With no populated columns, rows are indistinguishable only because every
    # value is missing. Keep them so an entirely empty column remains intact.
    if remove_duplicates and result.notna().any(axis=0).any():
        before_rows = len(result)
        result = result.drop_duplicates().reset_index(drop=True)
        summary["duplicates_removed"] = before_rows - len(result)
    return result, summary
