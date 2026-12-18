import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from query_dataset import audit


def fixture(tmp_path, select):
    parquet = tmp_path / "sample.parquet"
    duckdb.sql(f"COPY ({select}) TO '{parquet}' (FORMAT PARQUET)")
    return parquet


def test_normal(tmp_path):
    path = fixture(tmp_path, """
      SELECT 0 AS episode_index, i AS frame_index, i/20.0 AS timestamp,
             [1,2,3,4,5,6] AS "observation.state", [1,2,3,4,5,6] AS action FROM range(3) t(i)
    """)
    report = audit(path, tmp_path)
    assert report["frames"] == 3 and report["interval_errors"] == 0


def test_invalid_vector(tmp_path):
    path = fixture(tmp_path, """
      SELECT 0 AS episode_index, 0 AS frame_index, 0.0 AS timestamp,
             [1,2,3,4,5,6] AS "observation.state", [1] AS action
    """)
    with pytest.raises(ValueError, match="Dataset integrity"):
        audit(path, tmp_path)


def test_single_frame(tmp_path):
    path = fixture(tmp_path, """
      SELECT 0 AS episode_index, 0 AS frame_index, 0.0 AS timestamp,
             [1,2,3,4,5,6] AS "observation.state", [1,2,3,4,5,6] AS action
    """)
    report = audit(path, tmp_path)
    assert report["frames"] == 1 and report["max_interval_error_s"] is None


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="记录预期失败探针")
def test_expected_failure():
    assert [0] == [1]
