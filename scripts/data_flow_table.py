"""Data-flow table (manuscript Table 3): registrations at each frame step by group, with totals.

Sources: outputs/full/descriptive/D1_registration_stages.csv (registrations, class_A, US, original)
and outputs/full/descriptive/D1_flow.csv (deduplicated, linked_2018). Groups: renewed 1923-1929,
renewed 1930-1935, never renewed 1923-1935. Writes reproduction/review/data_flow_table.csv.
Run from the repository root with python scripts/data_flow_table.py
"""
import csv
import re
from pathlib import Path

GROUPS = ("renewed_1923_1929", "renewed_1930_1935", "never_renewed_1923_1935")


def group(cohort, renewed):
    if renewed == 0:
        return GROUPS[2]
    return GROUPS[0] if cohort <= 1929 else GROUPS[1]


tot = {}
for r in csv.DictReader(open("outputs/full/descriptive/D1_registration_stages.csv", encoding="utf-8")):
    k = (r["stage"], group(int(r["cohort"]), int(r["renewed"])))
    tot[k] = tot.get(k, 0) + int(r["n"])
for r in csv.DictReader(open("outputs/full/descriptive/D1_flow.csv", encoding="utf-8")):
    m = re.fullmatch(r"cohort_(\d{4})_renewed_([01])", r["group"])
    if m and r["stage"] in ("deduplicated", "linked_2018"):
        k = (r["stage"], group(int(m.group(1)), int(m.group(2))))
        tot[k] = tot.get(k, 0) + int(r["n"])

dest = Path("reproduction/review")
dest.mkdir(parents=True, exist_ok=True)
w = csv.writer(open(dest / "data_flow_table.csv", "w", newline="", encoding="utf-8"))
w.writerow(["stage", *GROUPS, "total"])
for s in ("registrations", "class_A", "US", "original", "deduplicated", "linked_2018"):
    row = [tot.get((s, g), 0) for g in GROUPS]
    w.writerow([s, *row, sum(row)])
    print(s, *row, sum(row))
