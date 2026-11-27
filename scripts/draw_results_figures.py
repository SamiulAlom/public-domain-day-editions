"""Render the edition and digitisation figures from the frozen descriptive tables.

Calendar-year pooling: in each renewed cohort c, k_c = round(p_c * n_c)
(require an integer to numerical precision). Plot 100 * sum(k_c) / sum(n_c).
Use pointwise 95% Wilson score limits on the combined numerator and denominator.
The two reference groups already have pooled Wilson limits in the source table.

For pooled Kaplan–Meier at day t, Y_c(t) = N_c - sum_{u<t} d_c(u) while
t <= last_followup_days_c, and zero thereafter. N_c is the baseline (before
any day-zero events). Sum Y_c(t) and same-day events d_c(t) over cohorts,
then update S(t) = S(t-) * (1 - sum(d_c(t)) / sum(Y_c(t))). Start at S(0-)=1.
Plot 100 * (1 - S) against days / 365.25, through the last observed day.
Never-renewed survival is read directly from the pooled series. Risk table
counts use the same just-before-event convention at exactly 365.25 * years.
Censor marks identify a cohort's administrative endpoint; n on those rows
counts the works censored that day, after events at the same time.

The audit CSV has percentages in y/lower/upper and counts in n (also for
table/annotation rows). Source row keys are inclusive, 1-based CSV data-record
numbers, excluding the header. For a pooled step they identify baseline and
follow-up records through that day, sufficient to reproduce its entire history.
No sampling or fitted models are run here.
"""

import csv
import math
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import accumulate, groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EST = "outputs/full/descriptive/D2_D3_estimates.csv"
KM = "outputs/full/descriptive/D4_KM.csv"
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
RENEWED = "Renewed, 1923–1929"
STILL = "Still in copyright, 1930–1935"
NEVER = "Never renewed, 1923–1935"
GROUPS = [f"cohort_{year}_renewed_1" for year in range(1923, 1930)]
YEARS = range(2012, 2026)
STYLES = {
    RENEWED: ("#0072B2", "-", "o"),
    STILL: ("#D55E00", "--", "^"),
    NEVER: ("#4D4D4D", ":", "s"),
}
WIDTH = 174 / 25.4
FIELDS = ("figure", "panel", "series", "x", "y", "lower", "upper", "n",
          "source_file", "source_row_key", "value_type", "supporting_cohorts")


def read_rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as f:
        return [dict(r, record=i) for i, r in enumerate(csv.DictReader(f), 1)]


def record_key(ids):
    spans = []
    for _, group in groupby(enumerate(sorted(set(ids))), lambda p: p[1] - p[0]):
        numbers = [n for _, n in group]
        first, last = numbers[0], numbers[-1]
        spans.append(str(first) if first == last else f"{first}-{last}")
    return "record=" + "|".join(spans)


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    scale = 1 + z*z/n
    center = (p + z*z/(2*n)) / scale
    delta = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / scale
    return max(0, center - delta), min(1, center + delta)


def edition_values():
    index = {}
    annual_groups = [g + "__all" for g in GROUPS]
    references = {STILL: "still_copyright_pooled__all", NEVER: "never_renewed_pooled__all"}
    for r in read_rows(EST):
        if r["lag"] != "9m":
            continue
        if r["kind"] == "event_time" and r["group"] == "entered__all":
            key = (r["group"], int(r["event"]))
        elif r["kind"] == "annual" and r["group"] in [*annual_groups, *references.values()]:
            key = (r["group"], int(r["year"]))
        else:
            continue
        if key in index:
            raise ValueError(f"Duplicate edition estimate {key}")
        index[key] = r

    rows = []

    def append(panel, series, x, n, estimate, limits, sources, cohorts=""):
        rows.append(dict(figure="1", panel=panel, series=series, x=x, n=n,
                         y=100*estimate, lower=100*limits[0], upper=100*limits[1],
                         source_file=EST, source_row_key=record_key(r["record"] for r in sources),
                         value_type="estimate", supporting_cohorts=cohorts))

    for event in range(-7, 7):
        r = index["entered__all", event]
        append("a", RENEWED, event, int(r["n_works"]), float(r["estimate"]),
               (float(r["lower"]), float(r["upper"])), [r], r["supporting_cohorts"])
    for year in YEARS:
        cohorts = [index[g, year] for g in annual_groups]
        counts = [float(r["estimate"])*int(r["n_works"]) for r in cohorts]
        if any(abs(k-round(k)) > 1e-7 for k in counts):
            raise ValueError(f"Noninteger annual count in {year}")
        k = sum(round(count) for count in counts)
        n = sum(int(r["n_works"]) for r in cohorts)
        append("b", RENEWED, year, n, k/n, wilson(k, n), cohorts)
        for series, group in references.items():
            r = index[group, year]
            append("b", series, year, int(r["n_works"]), float(r["estimate"]),
                   (float(r["wilson_lower"]), float(r["wilson_upper"])), [r])
    return rows


class Followup:
    """One source/group with a pre-event baseline and administrative censoring."""

    def __init__(self, rows):
        self.base, *tail = rows
        self.n = int(self.base["at_risk"])
        self.last = int(self.base["last_followup_days"])
        self.excluded = int(self.base["pre_origin_excluded"])
        self.days = [int(r["days"]) for r in tail]
        self.records = [r["record"] for r in tail]
        self.events = {int(r["days"]): int(r["events"]) for r in tail}
        self.prior_counts = list(accumulate(self.events.values(), initial=0))
        self.rows = rows
        if (int(self.base["days"]) != 0 or int(self.base["events"]) != 0
                or float(self.base["survival"]) != 1
                or self.days != sorted(set(self.days)) or self.days[-1] != self.last):
            raise ValueError(f"Unexpected KM structure at record {self.base['record']}")
        for r in tail:
            if self.at_risk(int(r["days"])) != int(r["at_risk"]):
                raise ValueError(f"Cannot reconstruct risk at record {r['record']}")

    def at_risk(self, day):
        if day > self.last:
            return 0
        return self.n - self.prior_counts[bisect_left(self.days, day)]

    def inputs(self, day, inclusive):
        cut = bisect_right(self.days, day) if inclusive else bisect_left(self.days, day)
        return [self.base["record"], *self.records[:cut]]


def km_values():
    groups = defaultdict(list)
    for r in read_rows(KM):
        if r["group"] in [*GROUPS, "never_renewed_pooled"]:
            groups[r["source"], r["group"]].append(r)
    rows = []
    for panel, source in [("a", "Gutenberg"), ("b", "HathiTrust")]:
        for series, names in [(RENEWED, GROUPS), (NEVER, ["never_renewed_pooled"])]:
            curves = [Followup(groups[source, name]) for name in names]

            def append(kind, x, n, ids, y=""):
                rows.append(dict(figure="S1", panel=panel, series=series, x=x, y=y, n=n,
                                 source_file=KM, source_row_key=record_key(ids), value_type=kind))

            baselines = [c.base["record"] for c in curves]
            if series == NEVER:
                for r in curves[0].rows:
                    append("step", int(r["days"])/365.25, int(r["at_risk"]), [r["record"]],
                           100*(1-float(r["survival"])))
                end = curves[0].rows[-1]
                censored = int(end["at_risk"]) - int(end["events"])
                if censored:
                    append("censor", int(end["days"])/365.25, censored, [end["record"]],
                           100*(1-float(end["survival"])))
            else:
                survival = 1.0
                append("step", 0, sum(c.n for c in curves), baselines, 0.0)
                days = sorted({d for c in curves for d in c.days})
                for day in days:
                    risk = sum(c.at_risk(day) for c in curves)
                    events = sum(c.events.get(day, 0) for c in curves)
                    survival *= 1 - events/risk
                    ids = [i for c in curves for i in c.inputs(day, inclusive=True)]
                    append("step", day/365.25, risk, ids, 100*(1-survival))
                    censored = sum(c.at_risk(day)-c.events[day] for c in curves if c.last == day)
                    if censored:
                        append("censor", day/365.25, censored, ids, 100*(1-survival))
            for year in range(0, 9, 2):
                day = year*365.25
                ids = [i for c in curves for i in c.inputs(day, inclusive=False)]
                append("at_risk", year, sum(c.at_risk(day) for c in curves), ids)
            append("pre_origin_excluded", "", sum(c.excluded for c in curves), baselines)
    return rows


def heading(ax, letter, title):
    ax.set_title(f"{letter}   {title}", loc="left", fontweight="bold", fontsize=10, pad=9)


def below(ax, x, offset, text, x_offset=0, **kwargs):
    return ax.annotate(text, (x, 0), xycoords=("data", "axes fraction"),
                       xytext=(x_offset, offset), textcoords="offset points", va="top",
                       ha=kwargs.pop("ha", "center"), annotation_clip=False, **kwargs)


def save(fig, stem):
    import matplotlib.pyplot as plt

    fig.savefig(OUT / (stem + ".pdf"), metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(OUT / (stem + ".png"), dpi=600)
    plt.close(fig)


def draw_editions(rows):
    import matplotlib as mpl
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(WIDTH, 164/25.4), layout="constrained")
    top, bottom = fig.subfigures(2, 1, height_ratios=[1.22, 1], hspace=0.05)
    a, b = top.subplots(), bottom.subplots()
    ymax = max(5, math.ceil(max(r["upper"] for r in rows)))
    for ax in (a, b):
        ax.set_ylim(0, ymax)
        ax.set_yticks(range(ymax+1))
        ax.set_ylabel("Linked works with a new edition (%)")
        ax.grid(axis="y")
    ev = [r for r in rows if r["panel"] == "a"]
    x = [r["x"] for r in ev]
    a.set_xlim(-7.5, 6.5)
    a.set_xticks(x, [f"+{v}" if v > 0 else str(v).replace("-", "−") for v in x])
    heading(a, "a", "Years from public-domain entry")
    a.set_title("95% author-block bootstrap intervals", loc="right", fontsize=8, pad=9)
    a.axvline(0, lw=0.8, ls=(0, (2, 3)), color="0.45")
    a.annotate("Entry year", (0, ymax), xytext=(4, -5), textcoords="offset points", va="top")
    a.errorbar(x, [r["y"] for r in ev], fmt="o", ms=4, color=STYLES[RENEWED][0],
               elinewidth=1.1, capsize=2.3,
               yerr=[[r["y"]-r["lower"] for r in ev], [r["upper"]-r["y"] for r in ev]])

    below(a, -7.53, -20, "Linked works", ha="right")
    below(a, -7.53, -35, "Cohorts from\n1923 through", ha="right")
    for r in ev:
        below(a, r["x"], -20, f"{r['n']:,}")
    for cohorts, records in groupby(ev, lambda r: r["supporting_cohorts"]):
        members = list(records)
        left, right = members[0]["x"], members[-1]["x"]
        through = cohorts.split(",")[-1]
        below(a, (left+right)/2, -38, through)
        if right > left:
            a.annotate("", (right+0.3, 0), xytext=(left-0.3, 0),
                       xycoords=a.get_xaxis_transform() + mpl.transforms.ScaledTranslation(
                           0, -34/72, fig.dpi_scale_trans),
                       arrowprops=dict(arrowstyle="-", color="0.55", lw=0.65,
                                       shrinkA=0, shrinkB=0), annotation_clip=False)

    heading(b, "b", "Calendar year")
    b.set_title("95% Wilson intervals, ignoring author clustering", loc="right", fontsize=8, pad=9)
    b.set_xlim(2011.75, 2025.25)
    b.set_xticks(list(YEARS))
    b.tick_params(axis="x", labelrotation=45)
    # Label positions are in the outer margin. Leaders identify the actual 2025 values.
    for series, label_height in [(RENEWED, 0.45), (NEVER, 0.24), (STILL, 0.045)]:
        rr = [r for r in rows if r["panel"] == "b" and r["series"] == series]
        x, y = [r["x"] for r in rr], [r["y"] for r in rr]
        color, style, marker = STYLES[series]
        b.fill_between(x, [r["lower"] for r in rr], [r["upper"] for r in rr],
                       color=color, alpha=0.13, lw=0)
        b.plot(x, y, color=color, ls=style, marker=marker, lw=1.45, ms=3, clip_on=False)
        name, years = series.split(", ")
        label = f"{name}\n{years} (n = {rr[-1]['n']:,})"
        b.annotate(label, (x[-1], y[-1]), xytext=(1.05, label_height), textcoords="axes fraction",
                   ha="left", va="center", linespacing=1.2,
                   arrowprops=dict(arrowstyle="-", color=color, lw=0.8, shrinkA=2, shrinkB=3,
                                   connectionstyle="angle,angleA=0,angleB=55,rad=0"))
    save(fig, "fig1_editions")


def draw_free_copies(rows):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(WIDTH, 103/25.4), layout="constrained")
    fig.get_layout_engine().set(wspace=0.14)
    keys = [Line2D([], [], lw=1.6, color=STYLES[s][0], ls=STYLES[s][1])
            for s in (RENEWED, NEVER)]
    keys.append(Line2D([], [], color="0.25", ls="none", marker="|", ms=6))
    fig.legend(keys, [RENEWED, NEVER, "End of cohort follow-up"], loc="outside upper center",
               ncols=3, frameon=False, columnspacing=1.4, handlelength=2.3)
    axes[0].set_ylabel("Cumulative share of works (%)")
    ymax = 20
    if any(r["y"] > ymax for r in rows if r["value_type"] == "step"):
        raise ValueError("S1 exceeds the 20% axis limit")
    for ax, panel, source, endpoint in zip(axes, "ab", ("Project Gutenberg", "HathiTrust"),
            ("First recorded release", "First recorded full-view rights update")):
        ax.set_title(f"{panel}   {source}", loc="left", fontweight="bold", fontsize=10, pad=19)
        ax.annotate(endpoint, (0, 1), xycoords="axes fraction", xytext=(0, 3),
                    textcoords="offset points", va="bottom", fontsize=8)
        ax.set_xlim(0, 8)
        ax.set_ylim(0, ymax)
        ax.set_yticks(range(0, ymax+1, 5))
        ax.set_xticks(range(9))
        ax.set_xlabel("Years since follow-up began")
        ax.grid(axis="y")
        exclusions = []
        for series, offset in [(RENEWED, -52), (NEVER, -66)]:
            group = [r for r in rows if r["panel"] == panel and r["series"] == series]
            steps = [r for r in group if r["value_type"] == "step"]
            x, y = [r["x"] for r in steps], [r["y"] for r in steps]
            color, style, _ = STYLES[series]
            ax.step(x, y, where="post", color=color, ls=style, lw=1.55, zorder=3, clip_on=False)
            if panel == "b" and series == RENEWED:
                jump = next(r["y"] for r in steps if r["x"] == 0 and r["y"] > 0)
                ax.annotate("Full-view rights updates\non the origin date", (0, jump), (0.5, 18.25),
                            va="center", arrowprops=dict(arrowstyle="->", lw=0.8, color="0.25"))
            for r in group:
                if r["value_type"] == "at_risk":
                    below(ax, r["x"], offset, f"{r['n']:,}")
                elif r["value_type"] == "censor":
                    ax.plot(r["x"], r["y"], marker="|", ms=5.5, mew=0.9,
                            color=color, ls="none", zorder=4)
                elif r["value_type"] == "pre_origin_excluded":
                    exclusions.append(f"{r['n']:,}")
        below(ax, 0, -36, "Works at risk", ha="left", fontweight="bold")
        if panel == "a":
            below(ax, 0, -52, "Renewed", x_offset=-20, ha="right")
            below(ax, 0, -66, "Never renewed", x_offset=-20, ha="right")
        below(ax, 0, -88, f"Earlier {'releases' if panel == 'a' else 'full-view updates'} excluded\n"
              f"{exclusions[0]} renewed, {exclusions[1]} never renewed",
              ha="left", linespacing=1.4)
    save(fig, "figS1_free_copies")


def main():
    import matplotlib as mpl

    mpl.use("Agg")
    mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 9,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.axisbelow": True, "axes.linewidth": 0.65,
                         "grid.color": "0.88", "grid.linewidth": 0.55,
                         "xtick.labelsize": 8, "ytick.labelsize": 8, "xtick.major.size": 3,
                         "ytick.major.size": 3, "pdf.fonttype": 42, "path.simplify": False,
                         "savefig.facecolor": "white", "figure.facecolor": "white"})
    OUT.mkdir(exist_ok=True)
    editions, copies = edition_values(), km_values()
    draw_editions(editions)
    draw_free_copies(copies)
    with (OUT / "results_figures_values.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(editions + copies)
    for label, table in [("1", editions), ("S1", copies)]:
        for panel in "ab":
            marks = [r for r in table if r["panel"] == panel and r["y"] != ""]
            y = max(r["y"] for r in marks)
            print(f"{label}{panel}  max y {y:.6f}%  "
                  f"max including intervals {max(r.get('upper', r['y']) for r in marks):.6f}%")


if __name__ == "__main__":
    main()
