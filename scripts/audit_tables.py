"""Recompute Tables 13 and 14 from both coders' answers and the sampling design."""
import csv
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COHORTS = range(1923, 1936)

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def save(name, rows):
    folder = ROOT / "reproduction/audit"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def stats(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    cats = set(ca) | set(cb)
    pe = sum(ca[k] * cb[k] for k in cats) / n / n
    kap = None if pe == 1 else (po - pe) / (1 - pe)
    q = len(cats)
    pi = {k: (ca[k] + cb[k]) / (2 * n) for k in cats}
    pe1 = sum(p * (1 - p) for p in pi.values()) / (q - 1) if q > 1 else 1
    ac1 = None if pe1 == 1 else (po - pe1) / (1 - pe1)
    top = max((ca[k] + cb[k]) / (2 * n) for k in cats)
    return po, kap, ac1, top


def wilson(k,n):
    if not n: return (None,None)
    p=k/n; z=1.959963984540054
    center=(p+z*z/(2*n))/(1+z*z/n)
    width=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return center-width,center+width

def weighted_rate(records, positive, eligible):
    subset=[r for r in records if eligible(r)]
    weights=[1/r['pi'] for r in subset]
    if not weights: return {'estimate':None,'lower':None,'upper':None,'eligible_n':0,'effective_n':0}
    total=sum(weights); est=sum(w*positive(r) for w,r in zip(weights,subset))/total
    neff=total*total/sum(w*w for w in weights)
    lo,hi=wilson(est*neff,neff)
    return {'estimate':est,'lower':lo,'upper':hi,'eligible_n':len(subset),'effective_n':neff}
def indeterminate_score(row,truth):
    # In the positive work-link scenario a proposed link is correct; an unlinked
    # work has a true link that the pipeline missed. Never invent a work ID.
    audit=row['audit']
    if audit=='work_links':
        return dict(row,true_2018_link=str(truth),link_correct=row['proposed_link'] if truth else '0')
    if audit=='workyears':
        return dict(row,true_y1=truth,correct=str(int(truth==row['stratum'][0])))
    if audit=='renewal':
        return dict(row,correct=str(int(truth==int(row['renewed']))))
    assert audit=='edition_links'
    return dict(row,correct=str(truth))
def rate(records, positive, eligible=lambda r:True):
    known=[r for r in records if r.get('adjudicated')!='U']
    result=weighted_rate(known,positive,eligible)
    for truth in (0,1):
        value=result['estimate']
        if len(known)!=len(records):
            scenario=[indeterminate_score(r,truth) if r['adjudicated']=='U' else r for r in records]
            value=weighted_rate(scenario,positive,eligible)['estimate']
        result[f'u_as_{truth}_estimate']=value
    return result

def main():
    design = {r["blind_id"]: r for r in read(ROOT / "data/audit_design.csv")}
    rows = read(ROOT / "data/analysis_inputs/full/validation/coded_audits_input.csv")
    assert len(rows) == len(design) == len({r["blind_id"] for r in rows})
    for row in rows:
        unit = design[row["blind_id"]]
        sheet = unit["sheet"]
        truth = row["adjudicated"]
        pred = unit["proposed_work"].removeprefix("/works/")
        confirmed = set(truth.replace("/works/","").split()) - {"NONE","U"}
        stratum = json.loads(unit["stratum"])
        renewed = int(unit["renewed"])
        row.update(audit=sheet, cohort=int(unit["cohort"]), renewed=renewed,
                   pi=int(unit["sample_n"])/int(unit["population_n"]), stratum=stratum)
        if sheet == "work_links":
            row.update(proposed_link=str(int(bool(pred))), link_correct=str(int(pred in confirmed)),
                       true_2018_link=str(int(bool(confirmed))))
        elif truth != "U":
            expected = renewed if sheet == "renewal" else stratum[0] if sheet == "workyears" else 1
            row["correct"] = str(int(int(truth) == expected))
    agreement = []
    for sheet in ("renewal","work_links","edition_links","workyears"):
        pairs = [(r["coder_1"], r["coder_2"]) for r in rows if r["audit"] == sheet]
        if sheet == "work_links":
            pairs = [(tuple(sorted(a.replace("/works/","").split())),tuple(sorted(b.replace("/works/","").split()))) for a,b in pairs]
        po, kappa, ac1, top = stats(pairs)
        agreement.append(dict(sheet=sheet, n_expected=len(pairs), n_compared=len(pairs),
                              agree=sum(a==b for a,b in pairs), percent=f"{po:.3f}",
                              kappa=f"{kappa:.3f}", ac1=f"{ac1:.3f}", top_class_share=f"{top:.3f}"))
    save("agreement.csv",agreement)
    metrics=[]
    for audit in ('renewal','work_links','edition_links','workyears'):
        selected=[r for r in rows if r['audit']==audit]
        assert selected
        for r in selected:
            if r['adjudicated']=='U': continue
            if audit=='work_links':
                assert r['proposed_link'] in ('0','1') and r['link_correct'] in ('0','1') and r['true_2018_link'] in ('0','1')
            else:
                assert r['correct'] in ('0','1')
        scopes={'pooled':selected}
        if audit!='workyears':
            scopes.update({f'cohort_{c}_renewed_{g}':[r for r in selected if r['cohort']==c and int(r['renewed'])==g] for c in COHORTS for g in (0,1)})
        if audit=='renewal':
            scopes.update({name:[r for r in selected if lo<=r['cohort']<=hi] for name,lo,hi in [('cohorts_1923_1925',1923,1925),('cohorts_1926_1929',1926,1929),('cohorts_1930_1935',1930,1935)]})
        for scope,subset in scopes.items():
            if not subset and audit!='renewal': continue
            if audit=='renewal':
                for status,metric in ((1,'false_renewed'),(0,'false_not_renewed')):
                    metrics.append({'audit':audit,'scope':scope,'metric':metric,**rate(subset,lambda r:r['correct']=='0',lambda r:int(r['renewed'])==status)})
            elif audit=='work_links':
                precision=rate(subset,lambda r:r['link_correct']=='1',lambda r:r['proposed_link']=='1')
                recall=rate(subset,lambda r:r['link_correct']=='1',lambda r:r['true_2018_link']=='1')
                for metric,value in [('precision',precision),('recall',recall)]: metrics.append({'audit':audit,'scope':scope,'metric':metric,**value})
            else:
                metrics.append({'audit':audit,'scope':scope,'metric':'error' if audit=='renewal' else 'accuracy',
                    **rate(subset,lambda r:r['correct']==('0' if audit=='renewal' else '1'))})
    save("audited_metrics.csv",metrics)

if __name__ == "__main__":
    main()
