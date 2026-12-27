"""Dataset loading and export helpers."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xlsm", ".xls"}
MAX_CSV_SIZE_BYTES = 500 * 1024 * 1024


def get_source_size(source: str | Path | BinaryIO) -> int | None:
    """Get a source size without reading or copying its contents."""
    if isinstance(source, (str, Path)):
        try:
            return Path(source).stat().st_size
        except OSError:
            return None
    size = getattr(source, "size", None)
    if isinstance(size, int):
        return size
    getbuffer = getattr(source, "getbuffer", None)
    if callable(getbuffer):
        try:
            return getbuffer().nbytes
        except (BufferError, ValueError):
            return None
    return None


def load_dataset(source: str | Path | BinaryIO, filename: str | None = None) -> pd.DataFrame:
    """Load a CSV or Excel dataset, raising a useful ValueError on bad input."""
    if filename is None:
        filename = getattr(source, "name", None)
    if not filename:
        raise ValueError("A filename with a .csv or Excel extension is required.")
    extension = Path(str(filename)).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a CSV or Excel file.")
    source_size = get_source_size(source)
    if extension == ".csv" and source_size is not None and source_size > MAX_CSV_SIZE_BYTES:
        raise ValueError("CSV file exceeds the 500 MB upload limit. Choose a smaller file.")
    try:
        if hasattr(source, "seek"):
            source.seek(0)
        if extension == ".csv":
            frame = pd.read_csv(source)
        else:
            engine = "xlrd" if extension == ".xls" else "openpyxl"
            frame = pd.read_excel(source, engine=engine)
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The uploaded file contains no tabular data.") from exc
    except Exception as exc:
        raise ValueError(f"Could not read the dataset: {exc}") from exc
    if frame.empty and len(frame.columns) == 0:
        raise ValueError("The uploaded file contains no tabular data.")
    if len(frame.columns) == 0:
        raise ValueError("The uploaded dataset has no columns.")
    return frame


def to_csv_bytes(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8-sig")


def to_excel_bytes(frame: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Cleaned data")
    return output.getvalue()
