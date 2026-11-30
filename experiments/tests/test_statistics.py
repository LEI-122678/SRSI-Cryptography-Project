import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from process_results import quantile, statistics, summary


def test_linear_quantiles() -> None:
    assert quantile([40, 10, 30, 20], 0.95) == pytest.approx(38.5)
    assert quantile([10, 20, 30, 40], 0.75) == 32.5


def test_statistics_use_sample_standard_deviation() -> None:
    values = summary([1, 2, 3])
    assert values == {"n": 3, "mean": 2, "median": 2, "stddev": 1, "min": 1, "max": 3, "p95": 2.9, "iqr": 1}


def test_incomplete_inventory_is_rejected() -> None:
    with pytest.raises(ValueError, match="configuration"):
        statistics([])


def test_duplicate_sample_is_rejected() -> None:
    row = {"metric": "encrypt", "version": "V1", "size_bytes": "16", "sample": "0", "value": "1000", "unit": "ns"}
    with pytest.raises(ValueError, match="Duplicate"):
        statistics([row, row])
