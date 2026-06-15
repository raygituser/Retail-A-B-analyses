"""Initial exploration — the EDA we run BEFORE the formal analysis, to see the shape of the
data and motivate the metric choices. Three views, each a CSV + an interactive plot:

  1. event_type_frequency  — terminal-stage mix per arm (event_type is the deepest stage a pair
     reached, so this already shows the funnel skew between control and variant).
  2. revenue_by_day        — revenue/purchases per day (day as a flow index) per arm.
  3. day_product_overlap   — how many distinct products each day shares with other days, per arm
     (catalogue recurrence vs day-level uniqueness).

Nothing here is a decision metric; it is the orientation pass. Run order == report order.
"""
from __future__ import annotations

from pathlib import Path

try:
    import duckdb
    import plotly.graph_objects as go
except ImportError as exc:  # pragma: no cover - dependency guard
    raise SystemExit(
        "Missing required dependency for exploration. Install with:\n"
        "pip install -r exploration/requirements.txt"
    ) from exc

MODULE_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODULE_DIR.parent
OUTPUT_DIR = MODULE_DIR / "outputs"
PLOTS_DIR = OUTPUT_DIR / "plots"
SQL_PATH = MODULE_DIR / "exploration_sql.sql"
DEFAULT_CSV = REPO_ROOT / "data_analyst_personalisation_events_v2.csv"
ARMS = ["control", "variant"]
# Unified presentation theme — same design language as main_analysis figures.
FONT_FAMILY = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
COLORS = {"control": "#94a3b8", "variant": "#4f46e5"}  # slate baseline / indigo treatment
INK = "#0f172a"
GRID = "#eef2f7"
ZERO = "#cbd5e1"


def write_plot(fig, filename, title, subtitle=None):
    head = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:#64748b'>{subtitle}</span>"
                                if subtitle else "")
    fig.update_layout(
        title=dict(text=head, font=dict(size=22, color=INK), x=0.02, xanchor="left"),
        template="plotly_white",
        font=dict(family=FONT_FAMILY, size=14, color=INK),
        paper_bgcolor="white", plot_bgcolor="white", bargap=0.28,
        margin=dict(t=90, r=40, b=60, l=70),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1.0,
                    title_text="", bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(font_family=FONT_FAMILY),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zerolinecolor=ZERO, linecolor=ZERO,
                     ticks="outside", tickcolor=ZERO)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zerolinecolor=ZERO, linecolor=ZERO)
    fig.update_traces(marker_line_width=0, selector=dict(type="bar"))
    path = PLOTS_DIR / filename
    fig.write_html(path, include_plotlyjs="cdn", full_html=True,
                   config={"displayModeBar": False, "staticPlot": True})
    return path


def main():
    if not DEFAULT_CSV.exists():
        raise FileNotFoundError(f"Input CSV not found: {DEFAULT_CSV}")
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    con.execute(SQL_PATH.read_text().format(csv_path=str(DEFAULT_CSV)))
    freq = con.execute("SELECT * FROM event_type_frequency").df()
    rev = con.execute("SELECT * FROM revenue_by_day").df()
    overlap = con.execute("SELECT * FROM day_product_overlap").df()
    freq.to_csv(OUTPUT_DIR / "event_type_frequency.csv", index=False)
    rev.to_csv(OUTPUT_DIR / "revenue_by_day.csv", index=False)
    overlap.to_csv(OUTPUT_DIR / "day_product_overlap.csv", index=False)

    paths = []
    # 1. event-type frequency side by side
    order = ["impression", "click", "add_to_cart", "purchase"]
    fig = go.Figure()
    for arm in ARMS:
        a = freq[freq.experiment_group == arm].set_index("event_type")["events"]
        fig.add_bar(name=arm.capitalize(), x=order, y=[int(a.get(e, 0)) for e in order],
                    marker_color=COLORS[arm], text=[int(a.get(e, 0)) for e in order],
                    textposition="outside", textfont=dict(size=13), cliponaxis=False)
    fig.update_yaxes(title_text="antall events")
    paths.append(write_plot(fig, "01_event_type_frequency.html",
                            "Event-type-frekvens per arm",
                            "Terminal-steget hver event nådde i kjøpstrakten"))

    # 2. revenue by day
    fig = go.Figure()
    for arm in ARMS:
        a = rev[rev.experiment_group == arm]
        fig.add_scatter(name=arm.capitalize(), x=a["day"], y=a["revenue"], mode="lines+markers",
                        line=dict(color=COLORS[arm], width=2.5), marker=dict(size=6))
    fig.update_yaxes(title_text="kjøpsomsetning (NOK)")
    paths.append(write_plot(fig, "02_revenue_by_day.html",
                            "Omsetning per dag",
                            "Begge armer kjører samtidig over hele januar-vinduet"))

    # 3. day-to-day product overlap
    fig = go.Figure()
    for arm in ARMS:
        a = overlap[overlap.experiment_group == arm]
        fig.add_scatter(name=arm.capitalize(), x=a["day"], y=a["avg_overlap_with_other_days"],
                        mode="lines+markers", line=dict(color=COLORS[arm], width=2.5),
                        marker=dict(size=6))
    fig.update_yaxes(title_text="snitt unike produkter delt med andre dager")
    paths.append(write_plot(fig, "03_day_product_overlap.html",
                            "Produktoverlapp mellom dager",
                            "Hvor mye av katalogen som går igjen på tvers av dager, per arm"))

    (PLOTS_DIR / "index.html").write_text(
        "<html><body><h1>Exploration plots</h1><ol>"
        + "".join(f'<li><a href="{p.name}">{p.stem}</a></li>' for p in paths)
        + "</ol></body></html>\n")

    print("Exploration complete.")
    print("  event-type mix (events):")
    print(freq.pivot_table(index="event_type", columns="experiment_group", values="events",
                           aggfunc="sum").reindex(order).to_string())
    print(f"  days covered: {rev['day'].nunique()}  "
          f"| total revenue control/variant: "
          f"{rev[rev.experiment_group=='control'].revenue.sum():.0f} / "
          f"{rev[rev.experiment_group=='variant'].revenue.sum():.0f}")
    print(f"Outputs: {OUTPUT_DIR}  |  plots: {PLOTS_DIR}/index.html ({len(paths)} figures)")


if __name__ == "__main__":
    main()
