"""Rebuild the round-one review tables from the released analysis inputs."""
import ast
import csv
import gzip
import hashlib
import io
import json
import math
import re
import sys
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

import draw_results_figures as figures

OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"
PROJECT = OUTPUTS.parent
FULL = OUTPUTS / "full"
VAL = FULL / "validation"
DESC = FULL / "descriptive"
INPUT = PROJECT / "data/analysis_inputs/full"
FRAME = INPUT / "frame/frame.jsonl.gz"
DICTIONARY = FULL / "inputs/publisher_dictionary_input.json"
RATIOS = FULL / "results/manual_workyear_ratios.json"
ADJ = VAL / "agreement/adjudication_proposed.csv"
SECOND = VAL / "agreement/adjudication2_u.csv"
CODED = INPUT / "validation/coded_audits_input.csv"
YEARS = range(2012, 2026)
COHORTS = range(1923, 1930)
POOL = "pooled_1923_1929"
GROUPS = ("renewed_entered_1923_1929", "still_in_copyright_1930_1935", "never_renewed")
CLASSES = ("trade", "independent", "pod_reprint", "self_published", "unknown")
# Explicit self-publication statements only. A platform or a personal name alone
# does not establish that the author published the particular edition.
SELF_LABELS = {"independently published", "self published", "self publishing",
               "published by the author", "privately published by the author", "author published"}
FEEDS = {"marc": "marc", "amazon": "amazon", "amazon.com": "amazon",
         "bwb": "bwb", "betterworldbooks": "bwb"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def json_lines(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        yield from map(json.loads, f)


def by_id(rows):
    index = {r["blind_id"]: r for r in rows}
    check(len(index) == len(rows), "Duplicate audit ID")
    return index


def feed_categories(sources):
    tags = {s.strip().lower() for s in sources if isinstance(s, str) and s.strip()}
    feeds = {FEEDS[s.split(":", 1)[0]] for s in tags if ":" in s and s.split(":", 1)[0] in FEEDS}
    if len(feeds) > 1:
        exclusive = "multiple_named_feeds"
    elif feeds:
        exclusive = next(iter(feeds)) + "_only"
    else:
        exclusive = "other_tagged" if tags else "non_bulk_untagged"
    return (exclusive, "bulk" if feeds else "non_bulk", "total", *(f + "_any" for f in feeds))


def edition_tables(works):
    dictionary = json.loads(DICTIONARY.read_bytes())["dictionary"]
    post = defaultdict(dict)
    counts = defaultdict(Counter)
    positive = set()
    seen_years = set()
    seen_edition_years = set()
    paths = sorted(INPUT.glob("dump_9m_*/editions.jsonl.gz"))
    for path in paths:
        meta = json.loads((path.parent / "dump_complete.json").read_bytes())
        year, = meta["years"]
        check(meta["lag"] == "9m" and year not in seen_years, f"Duplicate or wrong lag in {path}")
        seen_years.add(year)
        for e in json_lines(path):
            eid = e["edition_key"]
            check(e["publish_year"] == year and (year, eid) not in seen_edition_years, f"Edition/year conflict: {eid}")
            seen_edition_years.add((year, eid))
            owners = e["work_ids"]
            check(owners and len(set(owners)) == len(owners), f"Missing or duplicate work association: {eid}")
            feeds = feed_categories(e["source_records"])
            edition_groups = {"pooled"}
            for wid in owners:
                cohort, renewed = works[wid]
                group = (GROUPS[0] if cohort in COHORTS else GROUPS[1]) if renewed else GROUPS[2]
                edition_groups.add(group)
                positive.add((wid, year))
                for label in ("pooled", group):
                    counts[year, label, "work_edition_links"].update(feeds)
                if renewed and cohort in COHORTS and year >= cohort + 96:
                    for label in (str(cohort), POOL):
                        post[label][eid] = e["publishers"]
            for group in edition_groups:
                counts[year, group, "distinct_editions"].update(feeds)
    check(seen_years == set(YEARS), "Incomplete 9-month calendar series")
    return publisher_rows(post, dictionary), bulk_rows(counts), positive


def publisher_rows(post, dictionary):
    baseline = {(r["cohort"], r["category"]): (int(r["denominator"]), int(r["records"]))
                for r in records(DESC / "D4_composition.csv") if r["outcome"] == "Y5"}
    result = []
    for cohort in (POOL, *map(str, COHORTS)):
        old, new, labels = Counter(), Counter(), set()
        total = len(post[cohort])
        for publishers in post[cohort].values():
            labels.update(SELF_LABELS.intersection(publishers))
            old.update({dictionary.get(p, "unknown") for p in publishers} or {"unknown"})
            new.update({"self_published" if p in SELF_LABELS else dictionary.get(p, "unknown")
                        for p in publishers} or {"unknown"})
        for category in CLASSES:
            if category != "self_published":
                check(baseline[cohort, category] == (total, old[category]), f"Y5 mismatch: {cohort} {category}")
            result.append(dict(cohort=cohort, category=category, denominator=total,
                               original_records=old[category], revised_records=new[category],
                               original_pct=100 * old[category] / total, revised_pct=100 * new[category] / total,
                               change_percentage_points=100 * (new[category] - old[category]) / total,
                               explicit_labels_found=" | ".join(sorted(labels)) if category == "self_published" else ""))
    return result


def bulk_rows(counts):
    expected = Counter()
    for r in records(DESC / "bulk_import_counts.csv"):
        match = re.fullmatch(r"cohort_(\d{4})_renewed_([01])", r["group"])
        if match and r["lag"] == "9m":
            cohort, renewed = map(int, match.groups())
            group = (GROUPS[0] if cohort in COHORTS else GROUPS[1]) if renewed else GROUPS[2]
            field = {"all": "total", "bulk_only": "bulk", "excluding_bulk": "non_bulk"}[r["selection"]]
            for label in ("pooled", group):
                expected[int(r["year"]), label, field] += int(r["Y2_work_edition_count"])
    result = []
    exclusive = ("marc_only", "amazon_only", "bwb_only", "multiple_named_feeds", "other_tagged", "non_bulk_untagged")
    for year in YEARS:
        for group in ("pooled", *GROUPS):
            for unit in ("work_edition_links", "distinct_editions"):
                cell = counts[year, group, unit]
                check(sum(cell[k] for k in exclusive) == cell["total"], "Feed partition mismatch")
                if unit == "work_edition_links":
                    for k in ("total", "bulk", "non_bulk"):
                        key = (year, group, k)
                        check(key in expected and cell[k] == expected[key], f"Frozen Y2 mismatch: {key}")
                result.append(dict(publication_year=year, group=group, unit=unit, **{k: cell[k] for k in
                                   (*exclusive, "marc_any", "amazon_any", "bwb_any", "bulk", "non_bulk", "total")}))
    return result


def translation_rows(coded):
    first, second = records(ADJ), records(SECOND)
    result = []
    for sheet in ("all", "work_links", "edition_links", "workyears", "renewal"):
        a = [r for r in first if sheet in ("all", r["sheet"])]
        b = [r for r in second if sheet in ("all", r["sheet"])]
        # Round two revisits U outcomes. Count a blind ID only once across rounds.
        notes = defaultdict(list)
        for r in a:
            notes[r["blind_id"]].append((r["rule_used"], r["reason"]))
        for r in b:
            notes[r["blind_id"]].append(("", r["basis"]))
        tagged, d13, included, uncertain = set(), set(), set(), set()
        for ident, decisions in notes.items():
            for rule, note in decisions:
                if rule.startswith("028-"):
                    d13.add(ident)
                if "translat" in rule.lower():
                    tagged.add(ident)
                if "translat" in (rule + " " + note).lower():
                    if coded[ident]["adjudicated"] == "U":
                        uncertain.add(ident)
                    else:
                        # The frozen, resolved reasons explicitly include translations.
                        check("includes" in note.lower() or "translat" in rule.lower(), f"Review translation wording: {ident}")
                        included.add(ident)
        result.append(dict(sheet=sheet, first_round_disagreements=len(a), second_round_reviews=len(b),
                           distinct_reviewed_rows=len(notes), first_round_028_tagged_rows=len(d13),
                           translation_rule_tagged_rows=len(tagged), translation_included_in_decision_rows=len(included),
                           translation_unresolved_rows=len(uncertain), translation_included_ids=" ".join(sorted(included)),
                           translation_unresolved_ids=" ".join(sorted(uncertain))))
    return result


def workyear_rows(sample, coded, positive):
    counts = defaultdict(Counter)
    for row in sample:
        wid, renewed = (row['work_id'],int(row['renewed']))
        year = int(row["publish_year"])
        key = (int((wid, year) in positive), renewed, int(year >= 2019))
        truth = coded[row["blind_id"]]["adjudicated"]
        check(truth in ("0", "1", "U"), "Invalid adjudicated Y1")
        counts[key][truth] += 1
    result = []
    for r in json.loads(RATIOS.read_bytes()):
        obs, renewed, post = r["stratum"]
        cell = counts.pop((obs, renewed, post))
        n = cell["0"] + cell["1"]
        confirmed = cell[str(obs)]
        check(n == r["eligible_n"] and math.isclose(confirmed / n, r["estimate"]), "Work-year audit mismatch")
        result.append(dict(renewal_status="renewed" if renewed else "never_renewed",
                           period="2019-2025" if post else "2012-2018", observed_y1=obs, metric=r["metric"],
                           sampled_n=n + cell["U"], indeterminate_n=cell["U"], eligible_n=n, true_0_n=cell["0"],
                           true_1_n=cell["1"], confirmed_n=confirmed, estimate=confirmed / n,
                           wilson_lower=r["lower"], wilson_upper=r["upper"]))
    check(not counts, "Unreported work-year stratum")
    return sorted(result, key=lambda r: (r["renewal_status"], r["period"], -r["observed_y1"]))


def ocr_rows(sample, coded):
    second = by_id([r for r in records(SECOND) if r["sheet"] == "renewal"])
    evidence = by_id(records(VAL / "u_evidence_renewal.csv"))
    check(second.keys() == evidence.keys(), "OCR evidence/adjudication ID mismatch")
    ocr_negative = set()
    for ident, row in second.items():
        check(row["adjudicated"] == coded[ident]["adjudicated"], "OCR/final decision mismatch")
        if row["adjudicated"] == "0":
            check("no renewal entry" in row["basis"] and evidence[ident]["failed_half_years"] == "0", "Unverified OCR negative")
            ocr_negative.add(ident)
    predicted_negative = {r["blind_id"] for r in sample if int(r['renewed']) == 0}
    n = len(predicted_negative)
    base = Counter(coded[i]["adjudicated"] for i in predicted_negative)
    frozen, = [r for r in records(VAL / "audited_metrics.csv") if
               (r["audit"], r["scope"], r["metric"]) == ("renewal", "pooled", "false_not_renewed")]
    check(base["U"] == 0 and int(frozen["eligible_n"]) == n and math.isclose(base["1"]/n, float(frozen["estimate"])),
          "Renewal validation denominator or baseline differs")
    exposed = len(predicted_negative & ocr_negative)
    outside = len(ocr_negative) - exposed
    result = []
    for pct in (1, 2, 5, 10):
        risk = Decimal(pct) / 100
        misses = len(ocr_negative) * risk
        expected = exposed * risk
        result.append(dict(scenario="hypothetical OCR misses", assumed_miss_pct=pct, ocr_negative_n=len(ocr_negative),
                           ocr_negative_in_predicted_negative_n=exposed, ocr_negative_in_predicted_renewed_n=outside,
                           predicted_negative_n=n, observed_false_not_renewed_n=base["1"], expected_total_misses=misses,
                           expected_additional_false_not_renewed=expected,
                           uniform_risk_false_not_renewed_pct=(base["1"] + expected)*100/n,
                           min_pct_unknown_allocation=(base["1"] + max(0, misses - outside))*100/n,
                           max_pct_unknown_allocation=(base["1"] + min(exposed, misses))*100/n))
    return result


def pooled_km_rows():
    curves = figures.km_values()
    audit = [r for r in records(OUTPUTS / "figure_values/results_figures_values.csv") if r["figure"] == "S1"]
    check([{k: str(r.get(k, "")) for k in figures.FIELDS} for r in curves] == audit,
          "S1 curve, risk count or provenance differs from the figure values file")
    result = []
    for panel, source in (("a", "Gutenberg"), ("b", "HathiTrust")):
        for series, group in ((figures.RENEWED, GROUPS[0]), (figures.NEVER, GROUPS[2])):
            steps = [r for r in curves if (r["panel"], r["series"], r["value_type"]) == (panel, series, "step")]
            times = [r["x"] for r in steps]
            for year in range(1, 9):
                step = steps[bisect_right(times, year) - 1]
                # The next step includes its same-day events in the pre-event risk set.
                # Every administrative censoring time is also a step in Fig. S1.
                i = bisect_left(times, year)
                supported = i < len(steps)
                result.append(dict(source=source, group=group, year=year,
                                   at_risk=steps[i]["n"] if supported else 0,
                                   cumulative_share=step["y"]/100 if supported else "",
                                   cumulative_pct=step["y"] if supported else "",
                                   status="observed" if supported else "beyond follow-up",
                                   last_figure_step_day=round(step["x"]*365.25), last_figure_step_pct=step["y"]))
    return result


def csv_data(rows, sources, notes):
    f = io.StringIO(newline="")
    f.write("# Sources: " + ", ".join(sources) + "\n")
    for note in notes:
        f.write("# " + note + "\n")
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode("utf-8")


def replace_file(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
        except BaseException:
            f.close()
            temp.unlink()
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def publish(tables):
    out = PROJECT / "reproduction/review"
    out.mkdir(parents=True, exist_ok=True)
    for name, (rows, sources, notes) in tables.items():
        data = csv_data(rows, sources, notes)
        path = out / (name + ".csv")
        replace_file(path, data)
def main():
    ysample = records(INPUT / "validation/coder/workyears.csv")
    rsample = records(INPUT / "validation/coder/renewal.csv")
    coded = by_id(records(CODED))
    works = {r["work_id"]:(r["cohort"],r["renewed"]) for r in json_lines(FRAME) if r["ol_work"]}
    publishers, bulk, positive = edition_tables(works)
    frame = "data/analysis_inputs/full/frame/frame.jsonl.gz"
    editions = "data/analysis_inputs/full/dump_9m_*/editions.jsonl.gz"
    schedule = "data/analysis_inputs/full/dump_9m_*/dump_complete.json"
    v = "outputs/full/validation/"
    coded_path = "data/analysis_inputs/full/validation/" + CODED.name
    second_path = v + "agreement/" + SECOND.name
    publish({
        "publisher_selfpub": (publishers, [frame, editions, schedule, "outputs/full/inputs/" + DICTIONARY.name,
            "outputs/full/descriptive/D4_composition.csv"], [
            "Distinct edition keys from entry year (registration cohort + 96) through 2025. Multiple publisher classes per edition allowed.",
            "explicit_labels_found lists every observed self-publication statement reclassified in the stratum. Platform names retain their audited class."]),
        "bulk_feed_by_year": (bulk, [frame, editions, schedule, "outputs/full/descriptive/bulk_import_counts.csv"], [
            "Year is publication year at the nine-month snapshot. Renewed 1923-1929 belongs to the entered group throughout follow-up, including pre-entry years.",
            "First six count columns partition each row. Multiple named feeds are counted once there and under each applicable *_any. Only refers to named feeds.",
            "Bulk prefixes: marc:, amazon:/amazon.com:, bwb:/betterworldbooks:. Other tagged = only other sources. Non-bulk = other tagged + untagged.",
            "work_edition_links reproduces Y2. distinct_editions counts edition keys once per group and once in the pooled row, including keys shared across groups."]),
        "d13_translation_sensitivity": (translation_rows(coded), [v + "agreement/" + ADJ.name, second_path, coded_path], [
            "Count registrations (blind IDs). Explicit 028 tags include variants and different-work decisions. Translation-inclusive reasons can combine translation and variant titles.",
            "Alternative work-link precision/recall unavailable: adjudicated lists do not classify every candidate ID by translation relative to its registration, including cases of reader agreement."]),
        "workyear_strata": (workyear_rows(ysample, coded, positive),
            ["data/analysis_inputs/full/validation/coder/workyears.csv", coded_path, frame, editions, schedule, "outputs/full/results/" + RATIOS.name], [
            "Confirmed is true 1 for PPV, true 0 for NPV. Eligible excludes U. Within-cell sampling weights are constant. Intervals are from the released validation ratios."]),
        "renewal_ocr_sensitivity": (ocr_rows(rsample, coded),
            [second_path, v + "u_evidence_renewal.csv", "data/analysis_inputs/full/validation/coder/renewal.csv", coded_path, frame, v + "audited_metrics.csv"], [
            "Sensitivity scenarios, not observed errors. Fractional counts are expectations. Uniform risk assumes the same OCR miss probability in both pipeline renewal groups.",
            "Allocation bounds allow the assumed total expected misses to fall anywhere among OCR-negative cases. The denominator is the audited pipeline-negative arm."]),
        "km_pooled": (pooled_km_rows(), [figures.KM, "outputs/figure_values/results_figures_values.csv"], [
            "Right-continuous Figure S1 steps at year x 365.25 days. At-risk counts precede events at that time.",
            "Blank shares mark times beyond follow-up. The final two columns identify the last plotted step at or before the landmark."]),
    })


if __name__ == "__main__":
    main()
