import pandas as pd
import pytest

from semantic_search.config import DataConfig
from semantic_search.data.loader import CANONICAL_COLUMNS, load_dataset
from semantic_search.errors import DataValidationError


def _write(tmp_path, frame):
    path = tmp_path / "d.csv"
    frame.to_csv(path, index=False)
    return path


def test_loads_and_orders_columns(tmp_path, tiny_dataframe):
    data = load_dataset(_write(tmp_path, tiny_dataframe), DataConfig())
    assert list(data.columns) == CANONICAL_COLUMNS
    assert len(data) == len(tiny_dataframe)


def test_missing_column_raises(tmp_path, tiny_dataframe):
    path = _write(tmp_path, tiny_dataframe.drop(columns=["keywords"]))
    with pytest.raises(DataValidationError):
        load_dataset(path, DataConfig())


def test_custom_column_names_are_mapped(tmp_path, tiny_dataframe):
    renamed = tiny_dataframe.rename(columns={"text": "body"})
    data = load_dataset(_write(tmp_path, renamed), DataConfig(text_column="body"))
    assert "text" in data.columns


def test_duplicates_and_nan_handled(tmp_path, tiny_dataframe):
    frame = pd.concat([tiny_dataframe, tiny_dataframe.head(3).assign(doc_id=[9001, 9002, 9003])])
    frame.loc[0, "keywords"] = None
    data = load_dataset(_write(tmp_path, frame), DataConfig())
    assert len(data) == len(tiny_dataframe)
    assert data["keywords"].iloc[0] == ""


def test_duplicate_ids_raise(tmp_path, tiny_dataframe):
    frame = tiny_dataframe.copy()
    frame.loc[1, "doc_id"] = frame.loc[0, "doc_id"]
    with pytest.raises(DataValidationError):
        load_dataset(_write(tmp_path, frame), DataConfig())


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "nope.csv", DataConfig())


def test_sample_rows(tmp_path, tiny_dataframe):
    data = load_dataset(_write(tmp_path, tiny_dataframe), DataConfig(sample_rows=20))
    assert len(data) == 20
