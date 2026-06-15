"""Run the case end to end. Independent parts, each producing one markdown report (or plot
set) whose sections appear in the same order the code computes them:

  exploration   -> exploration/outputs/  (initial EDA plots, no decision metrics)
  main          -> main_analysis/CASE_SOLUTION.md         (the launch decision)
  product-bucket-> analyses/product_bucket_ab/outputs/product_bucket_ab_report.md
  structure     -> analyses/structure_discovery/outputs/structure_discovery_report.md

The two appendices share one bucket dataset (popularity + price), built first. Each part is
launched as a subprocess and declares its own requirements.txt; a missing dependency fails loud.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent


def run_step(label: str, script: str) -> None:
    print(f"\n== {label} ==")
    if subprocess.run([sys.executable, script], cwd=REPO_ROOT).returncode != 0:
        raise SystemExit(
            f"\nStep '{label}' failed. If a dependency is missing, install that module's "
            f"requirements, e.g. `pip install -r {Path(script).parent}/requirements.txt`.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exploration", action="store_true", help="initial EDA plots")
    ap.add_argument("--main", action="store_true", help="user-level A/B launch decision")
    ap.add_argument("--product-bucket", action="store_true", help="popularity + price heterogeneity")
    ap.add_argument("--structure", action="store_true", help="funnel edges + PC + chain BN CPTs")
    ap.add_argument("--all", action="store_true", help="everything")
    args = ap.parse_args()
    if not (args.exploration or args.main or args.product_bucket or args.structure or args.all):
        raise SystemExit("Choose at least one: --exploration, --main, --product-bucket, "
                         "--structure, --all")

    if args.all or args.exploration:
        run_step("Initial exploration (EDA)", "exploration/run_exploration.py")
    if args.all or args.main:
        run_step("Main A/B analysis", "main_analysis/run_analysis.py")
    if args.all or args.product_bucket or args.structure:
        run_step("Shared product buckets (popularity + price, built once)",
                 "analyses/shared_product_buckets/build_product_dimension.py")
    if args.all or args.product_bucket:
        run_step("Product-bucket heterogeneity", "analyses/product_bucket_ab/run_product_bucket_ab.py")
    if args.all or args.structure:
        run_step("Structure discovery", "analyses/structure_discovery/run_structure_discovery.py")


if __name__ == "__main__":
    main()
