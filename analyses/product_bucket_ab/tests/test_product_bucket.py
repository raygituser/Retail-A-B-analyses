"""Tests for the product-bucket heterogeneity appendix (popularity + price)."""
import sys
from pathlib import Path

import pytest

MODULE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_DIR))
sys.path.insert(0, str(MODULE_DIR.parent / "shared_product_buckets"))
import run_product_bucket_ab as pb  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return pb.load_shared_bucket_dataset()


@pytest.fixture(scope="module")
def pop_table(df):
    return pb.build_decision_table(df, "ProductBucket", pb.POPULARITY_LABELS)


@pytest.fixture(scope="module")
def price_table(df):
    return pb.build_decision_table(df, "PriceBucket", pb.PRICE_LABELS)


def test_popularity_one_row_per_bucket(pop_table):
    assert len(pop_table) == 3
    assert set(pop_table["bucket"]) <= {"niche", "medium", "popular"}


def test_price_one_row_per_bucket(price_table):
    assert len(price_table) == 3
    assert set(price_table["bucket"]) <= {"cheap", "mid", "expensive"}


def test_decision_table_has_both_trade_off_metrics(pop_table):
    for col in ["conversion_lift_pp", "conversion_ci_low_pp", "conversion_ci_high_pp",
                "rev_per_buyer_lift", "rev_per_buyer_ci_low", "rev_per_buyer_ci_high",
                "conversion_q_bh", "decision"]:
        assert col in pop_table.columns


def test_ci_brackets_point_estimate(price_table):
    assert (price_table.conversion_ci_low_pp <= price_table.conversion_lift_pp).all()
    assert (price_table.conversion_lift_pp <= price_table.conversion_ci_high_pp).all()


def test_two_proportion_matches_manual():
    diff, lo, hi, p = pb.two_proportion_ci(50, 1000, 80, 1000)
    assert diff == pytest.approx(0.03)
    assert lo < diff < hi and 0 <= p <= 1


def test_bh_qvalues_in_range(pop_table):
    q = pop_table["conversion_q_bh"].to_numpy()
    assert ((q >= 0) & (q <= 1)).all()


def test_no_observed_or_exposed_in_columns(pop_table):
    """Naming hygiene: no 'observed', no redundant 'exposed'."""
    joined = " ".join(pop_table.columns).lower()
    assert "observed" not in joined and "exposed" not in joined
