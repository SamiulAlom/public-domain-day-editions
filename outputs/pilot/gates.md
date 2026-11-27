# Feasibility and validation gates

| Gate | What it checks | Threshold | Result |
|---|---|---|---|
| G1 | Renewal rows matching a registration by number and date | ≥ 0.90 (no-go < 0.80) | 0.544 all rows; 0.800 book rows; 1926 0.692, 1931 0.904; accepted as a limitation |
| G2 | Renewal-status error | ≤ 5%, upper Wilson ≤ 10% | Pass (full audit: 0.013 false renewed, 0.000 false not renewed) |
| G3 | Renewed registrations linked in 2018, per cohort | ≥ 0.50 (35–50% narrow go) | 0.368–0.465 in all 13 cohorts: narrow go |
| G4 | Work-link precision | ≥ 0.90, lower Wilson ≥ 0.82 | Pass (1.000, 0.951) |
| G5 | Work-link recall | ≥ 0.70 (no-go < 0.55) | Pilot 0.650 (0.554–0.736); full audit 0.735; accepted as a limitation |
| G6 | Recall/precision difference, renewed 1926 vs 1931 | ≤ 0.10 | Recall 0.571 vs 0.696: no between-group comparison |
| G7 | Edition-link precision | ≥ 0.85 | Pass (0.996) |
| G8 | Edition records with a parseable publish year | ≥ 0.90 | Pass (0.983) |
| G9 | Reconstructed Y1 vs historical dumps (work-year and record level) | each ≥ 0.90; group gap ≤ 0.05 | Pilot: work-year sensitivity 1.000, specificity 0.989 and 0.983, record precision 0.508 and 0.458: fail → Y1 rebuilt from dated dumps. Full build: implementation check 1.000/1.000 in 2020-09-30 and 2023-09-30 dumps |
| G10 | Pre-entry baseline share (renewed, 2012–2018) | ≥ 2% | 1.45%: fail (design changed to descriptive) |
| G11 | Projected minimum detectable effect (labelled simulation) | MDE ≤ 50% of baseline | Not judgeable: rejection rate with no true effect 0.488–0.524; gate removed with the causal design |
| G12 | Publisher-type precision | ≥ 0.85, lower Wilson ≥ 0.77 | First audit failed; revised audit 86/100 (0.86; 0.779): pass |
