"""Render manuscript tables 4, 15 and 12 from the frozen output CSVs."""
import csv
import re
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "outputs/full"
DEST = ROOT / "tables"
COHORT = re.compile(r"cohort_(\d{4})_renewed_([01])")
STATUS = {"0": "Never renewed", "1": "Renewed"}
GROUPS = {"pooled": "All groups", "renewed_entered_1923_1929": "Renewed 1923–1929",
          "still_in_copyright_1930_1935": "Renewed 1930–1935", "never_renewed": "Never renewed"}


def read_csv(path):
    with (FULL / path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def markdown(headers, rows):
    def line(cells):
        return "| " + " | ".join(str(v) for v in cells) + " |"

    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)])


def table_4():
    stages = ["registrations", "class_A", "US", "original", "deduplicated", "linked_2018", "high_confidence"]
    counts = defaultdict(dict)

    def add(key, row):
        if row["stage"] in counts[key]:
            raise ValueError(f"Duplicate frame stage {key} {row['stage']}")
        counts[key][row["stage"]] = int(row["n"])

    for r in read_csv("descriptive/D1_registration_stages.csv"):
        add((r["cohort"], r["renewed"]), r)
    for r in read_csv("descriptive/D1_flow.csv"):
        match = COHORT.fullmatch(r["group"])
        if match:
            add(match.groups(), r)
    keys = [(str(year), status) for year in range(1923, 1936) for status in STATUS]
    if set(counts) != set(keys):
        raise ValueError("Incomplete 4 cohort or renewal status")
    rows = [(y, STATUS[s], *(f"{counts[y, s][k]:,}" for k in stages)) for y, s in keys]
    return "\n\n".join(["**Table 4. Frame steps by cohort and renewal status.**",
        markdown(["Cohort", "Renewal status", "Registrations", "Book class", "US place", "Original works",
                  "Deduplicated", "Linked in 2018", "High-confidence links"], rows),
        "<!-- outputs/full/descriptive/D1_registration_stages.csv and D1_flow.csv, cohort and renewal-status rows -->"])


def table_15():
    curves = defaultdict(list)
    for r in read_csv("descriptive/D4_KM.csv"):
        match = COHORT.fullmatch(r["group"])
        if match:
            curves[(*match.groups(), r["source"])].append(r)
    keys = [(str(y), s) for y in range(1923, 1936) for s in STATUS if s == "0" or y <= 1929]
    sources = ("Gutenberg", "HathiTrust")
    if set(curves) != {(*key, src) for key in keys for src in sources}:
        raise ValueError("15 source or cohort mismatch")
    rows = []
    for y, status in keys:
        values, last_days = [], set()
        for src in sources:
            rr = curves[y, status, src]
            last = int(rr[-1]["last_followup_days"])
            if int(rr[-1]["days"]) != last:
                raise ValueError(f"Missing administrative endpoint at {y} {status} {src}")
            last_days.add(last)
            # The baseline and events at the origin can both have day zero.
            origin = [r for r in rr if int(r["days"]) == 0][-1]
            values.extend(f"{100*(1-float(r['survival'])):.2f}" for r in (origin, rr[-1]))
        last_day, = last_days
        rows.append([y, STATUS[status], f"{last_day:,}", *values])
    return "\n\n".join(["**Table 15. Digitisation by cohort.**",
        markdown(["Cohort", "Renewal status", "Last follow-up day", "Gutenberg day 0 (%)", "Gutenberg end (%)",
                  "HathiTrust day 0 (%)", "HathiTrust end (%)"], rows),
        "Kaplan–Meier cumulative shares include events on the stated day. Follow-up began at entry for renewed works "
        "and on 1 January 2019 for never-renewed works. Renewed cohorts from 1930 onward had yet to enter. "
        "The endpoints were the first recorded Gutenberg release and the first recorded full-view rights update in HathiTrust.",
        "<!-- outputs/full/descriptive/D4_KM.csv, cohort rows, 100 × (1 − survival) -->"])


def table_12():
    records = [r for r in read_csv("review/bulk_feed_by_year.csv") if r["unit"] == "work_edition_links"]
    index = {(int(r["publication_year"]), r["group"]): r for r in records}
    keys = [(y, group) for y in range(2012, 2026) for group in GROUPS]
    if len(records) != len(index) or set(index) != set(keys):
        raise ValueError("Duplicate or missing 12 group-year")

    def panel(labels):
        rows = [(y, GROUPS[g], *(f"{int(index[y, g][k]):,}" for k in labels)) for y, g in keys]
        return markdown(["Publication year", "Group", *labels.values()], rows)

    return "\n\n".join(["**Table 12. Counted edition-record links by publication year, source and group, "
        "2012–2025 (post hoc).**",
        "**(a) Mutually exclusive source categories**",
        panel({"marc_only": "MARC only", "amazon_only": "Amazon only", "bwb_only": "Better World Books only",
               "multiple_named_feeds": "Multiple named feeds", "other_tagged": "Other tags only",
               "non_bulk_untagged": "Untagged", "total": "Total"}),
        "**(b) Links carrying each feed tag**",
        panel({"marc_any": "Any MARC", "amazon_any": "Any Amazon", "bwb_any": "Any Better World Books",
               "bulk": "Any named feed", "non_bulk": "No named feed", "total": "Total"}),
        "Each link pairs one edition record with one work in its nine-month snapshot. In panel (a), a link with tags "
        "from two or more named feeds counts once under multiple named feeds. In panel (b), it counts under each "
        "applicable feed and once under any named feed.",
        "<!-- outputs/full/review/bulk_feed_by_year.csv, unit=work_edition_links -->"])


if __name__ == "__main__":
    tables = {"table_4.md": table_4(), "table_15.md": table_15(), "table_12.md": table_12()}
    DEST.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        (DEST / name).write_text(table + "\n", encoding="utf-8", newline="\n")
        print(name)
