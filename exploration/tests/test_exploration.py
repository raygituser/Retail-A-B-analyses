"""Smoke test for the initial-exploration module."""
import sys
from pathlib import Path

import pytest

MODULE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_DIR))
import run_exploration as ex  # noqa: E402


@pytest.mark.skipif(not ex.DEFAULT_CSV.exists(), reason="dataset not present")
def test_exploration_runs_and_writes_outputs():
    ex.main()
    for name in ["event_type_frequency.csv", "revenue_by_day.csv", "day_product_overlap.csv"]:
        assert (ex.OUTPUT_DIR / name).exists()
    assert (ex.PLOTS_DIR / "index.html").exists()
