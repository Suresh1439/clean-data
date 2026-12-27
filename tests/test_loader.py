from io import BytesIO

import pandas as pd
import pytest

from modules.data_loader import MAX_CSV_SIZE_BYTES, load_dataset, to_csv_bytes, to_excel_bytes
from modules.data_profiler import profile_dataset


def test_load_csv():
    source = BytesIO(b"name,value\nA,1\nB,2\n")
    result = load_dataset(source, "sample.csv")
    assert result.shape == (2, 2)
    assert result["value"].tolist() == [1, 2]


def test_load_excel():
    expected = pd.DataFrame({"name": ["A", "B"], "value": [1, 2]})
    result = load_dataset(BytesIO(to_excel_bytes(expected)), "sample.xlsx")
    pd.testing.assert_frame_equal(result, expected)


def test_invalid_and_empty_files():
    with pytest.raises(ValueError, match="Unsupported"):
        load_dataset(BytesIO(b"x"), "sample.txt")
    with pytest.raises(ValueError, match="Could not read"):
        load_dataset(BytesIO(b"not a workbook"), "sample.xlsx")
    with pytest.raises(ValueError, match="no tabular data"):
        load_dataset(BytesIO(b""), "empty.csv")


def test_csv_over_500_mb_is_rejected_before_reading():
    class OversizedUpload:
        size = MAX_CSV_SIZE_BYTES + 1
        name = "large.csv"

        def seek(self, *_args):
            pass

        def read(self, *_args):
            raise AssertionError("oversized files must be rejected before reading")

    with pytest.raises(ValueError, match="500 MB upload limit"):
        load_dataset(OversizedUpload(), "large.csv")


def test_profile_missing_and_duplicates():
    frame = pd.DataFrame({"x": [1, None, 1], "label": ["a", "b", "a"]})
    profile = profile_dataset(frame)
    assert profile["missing_total"] == 1
    assert profile["duplicates"] == 1
    assert profile["numeric_columns"] == ["x"]


def test_exports_round_trip():
    frame = pd.DataFrame({"name": ["A"], "value": [3]})
    csv = load_dataset(BytesIO(to_csv_bytes(frame)), "clean.csv")
    excel = load_dataset(BytesIO(to_excel_bytes(frame)), "clean.xlsx")
    pd.testing.assert_frame_equal(csv, frame)
    pd.testing.assert_frame_equal(excel, frame)
