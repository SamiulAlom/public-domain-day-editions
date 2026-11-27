"""Render the feed, publisher and validation figures from four released CSVs.

The source_row fields identify physical lines (1-based, including comments and
the header). The values CSVs contain the rows used for plotting. Feed tags
can overlap, so use lines and read the pooled total directly. Publisher bars
stack the revised percentages of distinct records, without renormalising the
overlapping classes. Only the renewed, entered cohorts have publisher data.
Validation uses the released estimates and limits, rescaled to percentages.
"""

import csv
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
FEED = "outputs/full/review/bulk_feed_by_year.csv"
PUBLISHERS = "outputs/full/review/publisher_selfpub.csv"
STRATA = "outputs/full/review/workyear_strata.csv"
AGREEMENT = "outputs/full/validation/agreement/agreement.csv"
WIDTH_MM = 85
YEARS = list(range(2012, 2026))
COHORTS = ["pooled_1923_1929", *map(str, range(1923, 1930))]
PERIODS = ["2012-2018", "2019-2025"]
STATUS = {"never_renewed": "Never renewed", "renewed": "Renewed"}
SHEETS = {"renewal": "Renewal", "work_links": "Work links",
          "edition_links": "Edition links", "workyears": "Work-years"}

# Separate subsets of Paul Tol's colour-blind-friendly schemes, backed by
# marker shapes, line styles and hatch patterns at the final column width.
FEED_STYLE = {
    "total": ("All links", "#666666", "--", "s"),
    "bwb_any": ("Better World Books", "#332288", "-", "o"),
    "amazon_any": ("Amazon", "#882255", "-", "^"),
    "marc_any": ("Library MARC", "#117733", "--", "D"),
    "other_tagged": ("Other tags only", "#AA4499", "-.", "x"),
    "non_bulk_untagged": ("Untagged", "#999933", ":", "+"),
}
PUB_STYLE = {
    "self_published": ("Self-published", "#4477AA", ""),
    "pod_reprint": ("POD / reprint", "#EE6677", "///"),
    "trade": ("Trade", "#228833", "++"),
    "independent": ("Independent", "#CCBB44", "..."),
    "unknown": ("Unknown", "#BBBBBB", "\\\\"),
}
AUDIT_STYLE = {"PPV": ("#004488", "o"), "NPV": ("#BB5566", "D"),
               "Agreement": ("#555555", "s")}


def read_source(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as f:
        for line_no, line in enumerate(f, 1):
            if not line.startswith("#"):
                break
        reader = csv.DictReader(f, fieldnames=next(csv.reader([line])))
        for row in reader:
            yield dict(row, source_file=path, source_row=line_no + reader.line_num)


def provenance(row):
    return {"source_file": row["source_file"], "source_row": row["source_row"]}


def export(fig, name, rows):
    stem = OUT / f"fig_extra_{name}"
    fig.savefig(stem.with_suffix(".pdf"))
    fig.savefig(stem.with_suffix(".png"), dpi=600)
    plt.close(fig)
    with stem.with_name(stem.name + "_values.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def size(height_mm):
    return WIDTH_MM / 25.4, height_mm / 25.4


def heading(ax, label):
    ax.set_title(label, loc="left", fontweight="bold", fontsize=10, pad=7)


def draw_feed():
    rows = []
    for r in read_source(FEED):
        if r["group"] == "pooled" and r["unit"] == "work_edition_links":
            for col, (label, *_) in FEED_STYLE.items():
                rows.append(dict(publication_year=int(r["publication_year"]), series=label,
                                 links=int(r[col]), source_column=col, **provenance(r)))

    fig, axes = plt.subplots(2, 1, sharex=True, layout="constrained", figsize=size(119))
    for ax, title, columns, ticks in [
        (axes[0], "a   All links and the largest feed", ["total", "bwb_any"], range(0, 6001, 2000)),
        (axes[1], "b   Other sources", list(FEED_STYLE)[2:], range(0, 301, 100)),
    ]:
        heading(ax, title)
        ax.axvspan(2019.5, 2022.5, color="0.92", linewidth=0)
        for col in columns:
            group = sorted((r for r in rows if r["source_column"] == col),
                           key=lambda r: r["publication_year"])
            years = [r["publication_year"] for r in group]
            if years != YEARS:
                raise ValueError(f"Missing or duplicate annual count for {col}")
            label, color, ls, marker = FEED_STYLE[col]
            values = [r["links"] for r in group]
            ax.plot(years, values, label=label, color=color, ls=ls, marker=marker,
                    lw=1.55 if col == "bwb_any" else 1.1,
                    ms=3.3, mew=0.8, mfc="white" if col == "total" else color, clip_on=False)
        ax.set_yticks(ticks)
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.set_ylabel("New edition links")
        ax.grid(axis="y")
        ax.legend(loc="upper left", handlelength=2.25, frameon=False,
                  borderaxespad=0.25, labelspacing=0.4)
    peak = max((r for r in rows if r["source_column"] == "bwb_any"), key=lambda r: r["links"])
    axes[0].annotate(f"{peak['links']:,}", (peak["publication_year"], peak["links"]),
                     xytext=(8, -1), textcoords="offset points", va="center",
                     color=FEED_STYLE["bwb_any"][1], fontweight="bold")
    axes[1].set_xlim(2011.8, 2025.4)
    axes[1].set_xticks([2012, 2015, 2018, 2021, 2025])
    axes[1].set_xticks(YEARS, minor=True)
    axes[1].set_xlabel("Publication year")
    export(fig, "feed", rows)


def draw_publishers():
    rows = []
    for r in read_source(PUBLISHERS):
        rows.append(dict(cohort=r["cohort"], category=r["category"], n=int(r["denominator"]),
                         records=int(r["revised_records"]), percent=float(r["revised_pct"]),
                         n_column="denominator", records_column="revised_records",
                         percent_column="revised_pct", **provenance(r)))
    indexed = {(r["cohort"], r["category"]): r for r in rows}
    if len(indexed) != len(rows) or set(indexed) != {(c, k) for c in COHORTS for k in PUB_STYLE}:
        raise ValueError("Unexpected cohort or publisher class in publisher table")

    fig, ax = plt.subplots(figsize=size(114), layout="constrained")
    positions = [0, *[i + 0.45 for i in range(1, len(COHORTS))]]
    labels = []
    for i, (y, cohort) in enumerate(zip(positions, COHORTS)):
        n = indexed[cohort, "self_published"]["n"]
        labels.append(f"{'Pooled' if i == 0 else cohort} ({n:,})")
        left = 0
        for category, (label, color, hatch) in PUB_STYLE.items():
            r = indexed[cohort, category]
            if r["n"] != n:
                raise ValueError(f"Inconsistent publisher denominator for {cohort}")
            pct = r["percent"]
            ax.barh(y, pct, left=left, height=0.58, color=color, hatch=hatch, edgecolor="0.15",
                    linewidth=0.4 if pct else 0, label=label if i == 0 else None)
            if category == "self_published" and pct:
                ax.text(left + pct/2, y, f"{pct:.1f}", ha="center", va="center",
                        color="white", fontweight="bold")
            left += pct
    ax.set_yticks(positions, labels)
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.tick_params(axis="y", length=0)
    ax.invert_yaxis()
    ax.set_xticks(range(0, 101, 25))
    ax.set_xlim(left=0)
    ax.axvline(100, color="0.40", lw=0.8, ls=":", zorder=1)
    ax.grid(axis="x")
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Post-entry edition records (%)")
    ax.set_title("Renewed cohort (record count)", loc="left", fontsize=9, pad=7)
    handles, names = ax.get_legend_handles_labels()
    fig.legend(handles, names, loc="outside lower center", ncols=2, frameon=False,
               handlelength=1.6, columnspacing=1.4)
    export(fig, "publishers", rows)


def draw_validation():
    rows = []
    for r in read_source(STRATA):
        rows.append(dict(panel="a", group=r["renewal_status"], period=r["period"], metric=r["metric"],
                         n=int(r["eligible_n"]), percent=100*float(r["estimate"]),
                         lower_pct=100*float(r["wilson_lower"]), upper_pct=100*float(r["wilson_upper"]),
                         n_column="eligible_n", estimate_column="estimate",
                         lower_column="wilson_lower", upper_column="wilson_upper", **provenance(r)))
    for r in read_source(AGREEMENT):
        rows.append(dict(panel="b", group=r["sheet"], period="", metric="Agreement",
                         n=int(r["n_compared"]), percent=100*float(r["percent"]),
                         lower_pct="", upper_pct="", n_column="n_compared", estimate_column="percent",
                         lower_column="", upper_column="", **provenance(r)))
    by_stratum = {(r["group"], r["period"], r["metric"]): r for r in rows if r["panel"] == "a"}
    by_sheet = {r["group"]: r for r in rows if r["panel"] == "b"}
    expected = {(s, p, k) for s in STATUS for p in PERIODS for k in ("PPV", "NPV")}
    if set(by_stratum) != expected or set(by_sheet) != set(SHEETS) or len(rows) != len(expected) + len(SHEETS):
        raise ValueError("Missing, duplicate or unknown validation strata or sheets")

    fig, (a, b) = plt.subplots(2, 1, figsize=size(145), layout="constrained",
                               gridspec_kw={"height_ratios": [1.55, 1]})
    a.set_title("a   Work-year predictive values", loc="left", fontweight="bold", fontsize=10, pad=22)
    ylabels, positions = [], []
    for block, (status, label) in enumerate(STATUS.items()):
        y = 3.15 * block
        a.text(0, y, label, transform=a.get_yaxis_transform(), fontweight="bold", va="center")
        for j, period in enumerate(PERIODS):
            center = y + j + 0.95
            ppv, npv = [by_stratum[status, period, k] for k in ("PPV", "NPV")]
            ylabels.append(f"{period.replace('-', '–')}\nn = {ppv['n']} / {npv['n']}")
            positions.append(center)
            for offset, row in [(-0.15, ppv), (0.15, npv)]:
                color, marker = AUDIT_STYLE[row["metric"]]
                x = row["percent"]
                a.errorbar(x, center + offset, xerr=[[x-row["lower_pct"]], [row["upper_pct"]-x]],
                           fmt=marker, color=color, ms=4, capsize=2.3, elinewidth=1.15,
                           mfc="white" if row["metric"] == "NPV" else color,
                           label=({"PPV": "PPV (first n)", "NPV": "NPV (second n)"}[row["metric"]]
                                  if len(positions) == 1 else None))
    a.set_yticks(positions, ylabels)
    a.set_ylim(positions[-1] + 0.55, -0.4)
    a.set_xlabel("Predictive value (%, Wilson 95% CI)")
    a.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2, frameon=False,
             borderaxespad=0, handlelength=1.3, columnspacing=1.3)
    heading(b, "b   Agreement between coders")
    for y, (key, label) in enumerate(SHEETS.items()):
        row = by_sheet[key]
        x = row["percent"]
        color, marker = AUDIT_STYLE[row["metric"]]
        b.plot(x, y, marker=marker, ms=4.2, color=color)
        b.annotate(f"{x:.1f}", (x, y), xytext=(-6, 0), textcoords="offset points",
                   ha="right", va="center")
    b.set_yticks(range(len(SHEETS)), [f"{label}\n(n = {by_sheet[k]['n']})" for k, label in SHEETS.items()])
    b.set_ylim(len(SHEETS)-0.45, -0.55)
    b.set_xlabel("Rows with matching judgments (%)")
    for ax in (a, b):
        ax.set_xlim(60, 101)
        ax.set_xticks([60, 70, 80, 90, 100])
        ax.grid(axis="x")
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    export(fig, "validation", rows)


if __name__ == "__main__":
    mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 9,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.axisbelow": True, "axes.linewidth": 0.65, "grid.color": "0.88",
                         "grid.linewidth": 0.55, "xtick.labelsize": 8, "ytick.labelsize": 8,
                         "xtick.major.size": 3, "ytick.major.size": 3, "pdf.fonttype": 42,
                         "path.simplify": False, "hatch.linewidth": 0.4,
                         "savefig.facecolor": "white", "figure.facecolor": "white"})
    draw_feed()
    draw_publishers()
    draw_validation()
