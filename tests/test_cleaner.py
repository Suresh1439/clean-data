import pandas as pd

from modules.data_cleaner import clean_dataset
from modules.data_profiler import profile_dataset


def test_clean_values_and_preserve_original():
    original = pd.DataFrame({"number": [1.0, None, 100.0, 1.0], "label": [" a ", None, "b", " a "]})
    before = original.copy(deep=True)
    cleaned, summary = clean_dataset(original, numeric_strategy="median", handle_outliers=True)
    pd.testing.assert_frame_equal(original, before)
    assert cleaned["number"].isna().sum() == 0
    assert cleaned["label"].isna().sum() == 0
    assert not cleaned.duplicated().any()
    assert cleaned["label"].str.strip().tolist()
    assert summary["duplicates_removed"] >= 1


def test_convert_numeric_and_remove_outlier_rows():
    frame = pd.DataFrame({"amount": ["1", "2", "3", "1000"]})
    cleaned, summary = clean_dataset(frame, convert_numeric=["amount"], handle_outliers=True, outlier_strategy="remove")
    assert cleaned["amount"].dtype.kind in "if"
    assert len(cleaned) < len(frame)
    assert summary["columns_converted"] == 1


def test_all_missing_column_is_left_missing():
    frame = pd.DataFrame({"empty": [None, None]})
    cleaned, _ = clean_dataset(frame)
    assert profile_dataset(cleaned)["missing_total"] == 2
