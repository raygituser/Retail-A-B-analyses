"""Tests for the structure-discovery appendix (corrected event semantics)."""
import sys
from pathlib import Path

import pytest

MODULE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_DIR))
sys.path.insert(0, str(MODULE_DIR.parent / "shared_product_buckets"))
import run_structure_discovery as sd  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return sd.load_shared_bucket_dataset()


def test_reach_flags_are_nested(df):
    """The corrected semantics: purchase => cart => click => impression (monotone)."""
    assert (df["purchase"] <= df["cart"]).all()
    assert (df["cart"] <= df["click"]).all()
    assert (df["click"] <= df["impression"]).all()
    assert (df["impression"] == 1).all()  # impression is the constant root


def test_funnel_edges_chain_is_positive_and_significant(df):
    edges = sd.funnel_edges(df, "overall", "all")
    e = {(r["from_stage"], r["to_stage"]): r for r in edges}
    assert {"from_stage", "to_stage", "conditional_reach_probability", "mutual_information",
            "chi_square_pvalue", "is_dependency_edge", "association_sign"} <= set(edges[0])
    for a, b in [("click", "cart"), ("cart", "purchase")]:
        assert e[(a, b)]["is_dependency_edge"] is True
        assert e[(a, b)]["association_sign"] == "+"
        assert 0.0 < e[(a, b)]["conditional_reach_probability"] < 1.0


def test_pc_recovers_the_chain(df):
    """PC should find click-cart and cart-purchase, and NOT a direct click-purchase edge."""
    found = sd.pc_skeleton(df)
    assert "click-cart" in found or "cart-click" in found
    assert "cart-purchase" in found or "purchase-cart" in found
    assert "click-purchase" not in found and "purchase-click" not in found


def test_variant_lifts_reach_purchase(df):
    rows = sd.chain_transition_cpts(df, "overall", "all")
    final = {r["group"]: r["conditional_reach_probability"]
             for r in rows if r["transition"] == "impression->purchase"}
    assert final["variant"] > final["control"]  # variant lifts reach-purchase


def test_slices_cover_popularity_and_price(df):
    dims = {dim for dim, _, _ in sd.iter_slices(df)}
    assert {"overall", "popularity", "price"} <= dims
