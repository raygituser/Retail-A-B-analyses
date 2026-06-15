"""Tests for the shared bucket builder (nested flags + popularity & price dimensions)."""
import sys
from pathlib import Path

import pytest

MODULE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_DIR))
import build_product_dimension as bp  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return bp.load_shared_bucket_dataset()


def test_reach_flags_nested(df):
    """event_type = deepest stage reached => purchase => cart => click => impression."""
    assert (df["purchase"] <= df["cart"]).all()
    assert (df["cart"] <= df["click"]).all()
    assert (df["click"] <= df["impression"]).all()
    assert (df["impression"] == 1).all()


def test_both_bucket_dimensions_present(df):
    assert set(df["ProductBucket"]) <= set(bp.POPULARITY_LABELS)
    assert set(df["PriceBucket"]) <= set(bp.PRICE_LABELS) | {"unpriced"}


def test_price_buckets_have_three_tiers(df):
    priced = df[df["PriceBucket"] != "unpriced"]
    assert set(priced["PriceBucket"]) == set(bp.PRICE_LABELS)
