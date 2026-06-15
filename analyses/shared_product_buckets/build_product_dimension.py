"""
Build a bucketed user-product dataset for segmented A/B-test analysis.

This script adds product-level segment labels to the user-product funnel table:

```
ProductBucket = niche / medium / popular
    Based on how many control users saw the product.

PriceBucket = cheap / mid / expensive
    Based on the product's median purchase price in control.
```

The buckets are defined from the control group because control is the baseline. This keeps
each product in the same bucket when comparing control and variant, instead of letting the
variant affect the bucket definition.

The final output, bucket_dataset.csv, lets us compare the A/B-test result inside product
segments. For example, we can check whether the variant works better for popular products,
niche products, cheap products, or expensive products.

The impression/click/cart/purchase columns are nested funnel reach flags. If purchase = 1,
then the pair also reached cart, click, and impression.
"""

from __future__ import annotations

from pathlib import Path

try:
    import duckdb
    import pandas as pd
except ImportError as exc:  # pragma: no cover - dependency guard
    raise SystemExit(
        "Missing required dependency for shared_product_buckets. Install with:\n"
        "pip install -r analyses/shared_product_buckets/requirements.txt"
    ) from exc

MODULE_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODULE_DIR.parents[1]
OUTPUT_DIR = MODULE_DIR / "outputs"
SQL_PATH = MODULE_DIR / "shared_buckets_sql.sql"
DEFAULT_CSV = REPO_ROOT / "data_analyst_personalisation_events_v2.csv"

POPULARITY_LABELS = ["niche", "medium", "popular"]      # low -> high control exposure
PRICE_LABELS = ["cheap", "mid", "expensive"]            # low -> high control price


def _tercile(series, labels):
    """Tercile cut with degenerate-data guards: `duplicates='drop'` merges tied edges and we
    fall back to fewer (still >=2) bands if the score has too few distinct values."""
    n_bins = min(3, series.nunique())
    if n_bins < 2:
        return pd.Series(labels[0], index=series.index)  # one band only
    return pd.qcut(series, q=n_bins, labels=labels[:n_bins], duplicates="drop").astype(str)


def build_shared_buckets(csv_path: Path = DEFAULT_CSV, output_dir: Path = OUTPUT_DIR) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    if not csv_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {csv_path}")

    con = duckdb.connect()
    con.execute(SQL_PATH.read_text().format(csv_path=str(csv_path)))
    pairs = con.execute("SELECT * FROM user_product").df()
    products = con.execute("SELECT * FROM product_popularity").df()

    # Popularity score: control exposure, or total exposure if control is too sparse.
    sparse_control = (products["control_impressions"].fillna(0) == 0).mean() > 0.5
    pop_basis = "total_impressions" if sparse_control else "control_impressions"
    products["popularity_score"] = products[pop_basis].fillna(0)
    products["ProductBucket"] = _tercile(products["popularity_score"], POPULARITY_LABELS)

    # Price score: control median purchase price, falling back to overall median purchase

    price_sparse = products["control_median_purchase_price"].isna().mean() > 0.5
    price_basis = "median_purchase_price" if price_sparse else "control_median_purchase_price"
    products["price_score"] = products[price_basis].fillna(products["median_purchase_price"])
    priced = products["price_score"].notna()
    products["PriceBucket"] = "unpriced"
    products.loc[priced, "PriceBucket"] = _tercile(products.loc[priced, "price_score"], PRICE_LABELS)

    dataset = pairs.merge(
        products[["product_id", "popularity_score", "price_score", "median_purchase_price",
                  "ProductBucket", "PriceBucket"]],
        on="product_id", how="left",
    )

    # Bucket definitions (cut points) for both dimensions, and per-bucket x arm counts.
    pop_def = (
        products.groupby("ProductBucket")
        .agg(n_products=("product_id", "size"),
             min_score=("popularity_score", "min"), max_score=("popularity_score", "max"))
        .reset_index().rename(columns={"ProductBucket": "bucket"})
    )
    pop_def.insert(0, "dimension", "popularity")
    pop_def["basis"] = pop_basis
    price_def = (
        products[priced].groupby("PriceBucket")
        .agg(n_products=("product_id", "size"),
             min_score=("price_score", "min"), max_score=("price_score", "max"))
        .reset_index().rename(columns={"PriceBucket": "bucket"})
    )
    price_def.insert(0, "dimension", "price")
    price_def["basis"] = price_basis
    definitions = pd.concat([pop_def, price_def], ignore_index=True)

    counts = (
        dataset.groupby(["ProductBucket", "PriceBucket", "experiment_group"])
        .agg(product_pairs=("product_id", "size"),
             buyers=("purchase", "sum"))
        .reset_index()
    )

    dataset.to_csv(output_dir / "bucket_dataset.csv", index=False)
    definitions.to_csv(output_dir / "bucket_definitions.csv", index=False)
    counts.to_csv(output_dir / "product_bucket_counts.csv", index=False)

    return {"dataset": dataset, "definitions": definitions, "counts": counts,
            "popularity_basis": pop_basis, "price_basis": price_basis,
            "n_pop_buckets": int(dataset["ProductBucket"].nunique()),
            "n_price_buckets": int(dataset.loc[dataset.PriceBucket != "unpriced", "PriceBucket"].nunique())}


def load_shared_bucket_dataset(output_dir: Path = OUTPUT_DIR) -> "pd.DataFrame":
    """Downstream entrypoint: return the shared joined dataset, building it if missing."""
    path = output_dir / "bucket_dataset.csv"
    if not path.exists():
        build_shared_buckets(output_dir=output_dir)
    return pd.read_csv(path)


def main() -> None:
    meta = build_shared_buckets()
    print("Built shared product buckets (single source of truth)")
    print(f"  user-product pairs : {len(meta['dataset']):,}")
    print(f"  popularity basis   : {meta['popularity_basis']}  -> {meta['n_pop_buckets']} buckets "
          f"({', '.join(POPULARITY_LABELS)})")
    print(f"  price basis        : {meta['price_basis']}  -> {meta['n_price_buckets']} buckets "
          f"({', '.join(PRICE_LABELS)})")
    print(meta["definitions"].to_string(index=False))
    print(f"Outputs: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
