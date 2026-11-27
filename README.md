# New editions, publishers and free digital copies after US Public Domain Days, 2019–2025

This study follows 22,161 US books registered in 1923–1935 and linked to Open Library by the end of 2018. It describes new edition records around the US Public Domain Days of 2019–2025, identifies their publishers, and follows first Project Gutenberg releases and recorded HathiTrust full-view rights updates. A large catalogue import in 2021 affected all renewal groups. The audit measures how reliably registrations, works and editions were linked.

Repository author and sole contributor: Md Samiul Alom. The code is available under the [MIT licence](LICENSE).

## Contents

| Path | Contents |
|---|---|
| [notebooks/](notebooks/) | Feasibility pilot, frame construction, dated edition extractions, digital-copy linkage, validation, descriptive estimates and results |
| [scripts/](scripts/) | Notebook runner and file helpers, audit and post hoc tabulations and drawing code for the six figures |
| [data/](data/README.md) | Source URLs, versions, checksums, terms and compact inputs for recomputing the analysis |
| [outputs/](outputs/) | Published estimates, audit summaries and provenance records. Some review CSVs start with comment lines marked with a hash sign. |
| [outputs/figure_values/](outputs/figure_values/) | Plotted points, interval limits and source-row references for the five statistical figures |

## Reproduce the paper in Google Colab

Unpack the repository ZIP in Colab or mounted Drive storage. In a notebook cell, use `%cd` to enter the folder containing this README. Select a CPU runtime. The pilot used Colab and Kaggle CPU runtimes. The final full-build stages ran on Kaggle CPU. Python 3.13.18 and the package versions are recorded in [the environment table](outputs/full/review/package_versions.csv).

Run this cell to recompute the main tables from released inputs. Use Python 3.13 for the recorded package combination.

```bash
%%bash
set -e
python -m pip install -r requirements.txt
python scripts/run_notebook.py 05_descriptive_CPU.ipynb
python scripts/run_notebook.py 06_results_CPU.ipynb
```

Stage 05 recomputes the annual and event-time series, the 2,000-replicate author-block bootstrap, lag sensitivities, publisher composition and digital-copy curves. Stage 06 checks the frozen estimates before reading the held-back audit ratios. Compare the CSVs in `reproduction/published/outputs/full/` with their counterparts in `outputs/full/`.

To reproduce audit tables, post hoc tables and paper figures from the released measurements, run the following cell. These scripts can also run independently of stages 05 and 06.

```bash
%%bash
set -e
python scripts/audit_tables.py
python scripts/review_tables.py
python scripts/print_tables.py
python scripts/draw_workflow.py
python scripts/draw_extra_figures.py
python scripts/draw_results_figures.py
```

The audit and review scripts write to `reproduction/audit/` and `reproduction/review/`. The print script writes Tables 4, 12 and 15 as Markdown in `tables/`. Drawing scripts write to `figures/`. Open `fig_method_workflow.drawio` in diagrams.net to view or export Figure 1. Statistical figures are rendered as PDF and PNG. Compare the generated value CSVs with `outputs/figure_values/`. To regenerate Table 3 in the review output directory, run `python scripts/data_flow_table.py`.

## Rebuild from public sources

Use the same runner with the notebooks below, in order. Use `--workdir` to select persistent storage and keep the same directory across Colab sessions. A single dated extraction can stream many gigabytes.

| Order | Notebook | Operation |
|---|---|---|
| 1 | `00_pilot_A_frame.ipynb`, `00_pilot_B_editions.ipynb`, `00_pilot_B2021_audit.ipynb`, `00_pilot_B2023_audit.ipynb` | Run each in order for the 1926/1931 pilot and the two historical comparisons. |
| 2 | `00_pilot_power_R.ipynb` | Run the labelled feasibility simulation after the four pilot stages. Its null rejection rates ruled out the planned causal analysis. |
| 3 | `01_frame_CPU.ipynb` | Link registrations to renewals, apply the book restrictions and fix the frame at 31 December 2018. |
| 4 | `02_dump_*_CPU.ipynb` | Run all 33 dated notebooks, one at a time, including the unlimited-lag notebook. The optional `00_benchmark_CPU.ipynb` measures extraction cost. |
| 5 | `03_secondary_CPU.ipynb` | Match digital-copy catalogues and Wikimedia records. The weekly Gutenberg CSV requires the recorded November 2026 version. See [source availability](data/README.md). |
| 6 | `04_validation_CPU.ipynb` | Run with `--phase prepare` and then `--phase finalize`. The original blind row labels and sheet order are recovered by matching the seeded sample to the row lookup. The final phase joins recorded decisions and verifies qualifying editions. |
| 7 | `05_descriptive_CPU.ipynb`, `06_results_CPU.ipynb` | Add `--source` to both invocations to analyse the fresh build in `reproduction/source/`. |

For example, run `python scripts/run_notebook.py 01_frame_CPU.ipynb` after the pilot. Run the dated extractions in a bash cell with the following loop.

```bash
for book in notebooks/02_dump_*_CPU.ipynb; do
    python scripts/run_notebook.py "$book" || exit 1
done
```

The live APIs and weekly Gutenberg feed can change. The released inputs preserve the edition panels, digital-copy events, article groupings and approved answers used in the paper. A fresh extraction can stop at a changed file or an unverified edition. File-level SHA-256 digests are in [the release inventory](data/files.json).

## Paper tables

| Table | Calculation | Released source |
|---|---|---|
| 1 | Pilot gates from stages A/B, the two historical checks, the R simulation and stage 04 | [Gate table](outputs/pilot/gates.md), [pilot metrics](outputs/pilot_metrics.csv), [2020 check](outputs/G9_2020_ratios.csv), [2022 check](outputs/G9_2022_ratios.csv), [power grid](outputs/pilot_power.csv), [linkage limits](outputs/full/descriptive/measurement_notes.json), [full audit](outputs/full/validation/audit_summary.json), [full historical check](outputs/full/results/G9_pooled_ratios.json) |
| 2 | Source inventory from stages 01–03 and the renewal audit | [Download guide](data/README.md), [NYPL and frame pins](outputs/full/frame/pinned_sources.json), [dump inventory](data/open_library_snapshots.csv), [Gutenberg](outputs/full/secondary/gutenberg_source.json), [HathiFiles](outputs/full/secondary/hathi_source.json), [Wikimedia](outputs/full/secondary/provenance.json) |
| 3 | Frame totals by group, stage 05 and [data_flow_table.py](scripts/data_flow_table.py) | [Group totals](outputs/full/review/data_flow_table.csv) |
| 4 | Frame by cohort and renewal status, stage 05 and [print_tables.py](scripts/print_tables.py) | [Registration stages](outputs/full/descriptive/D1_registration_stages.csv), [linkage stages](outputs/full/descriptive/D1_flow.csv) |
| 5 | Publication years in the before/after windows, stage 05 | [Window column for raw-change rows](outputs/full/descriptive/D2_D3_estimates.csv), [missing years by lag](outputs/full/descriptive/measurement_notes.json) |
| 6 | Three years before and from entry, stages 04–05. Select nine-month rows for the five entered cohorts and their never-renewed references. | [Estimates](outputs/full/descriptive/D2_D3_estimates.csv), [linked shares](outputs/full/validation/audit_summary.json), [precision and recall](outputs/full/validation/audited_metrics.csv), [group differences](outputs/full/validation/linkage_group_differences.csv), [pilot recall](outputs/full/descriptive/measurement_notes.json) |
| 7 | Work-year predictive values, [review_tables.py](scripts/review_tables.py) | [Strata](outputs/full/review/workyear_strata.csv), [audited ratios](outputs/full/results/manual_workyear_ratios.json) |
| 8 | Hypothetical missed renewal matches, [review_tables.py](scripts/review_tables.py) | [OCR sensitivity scenarios](outputs/full/review/renewal_ocr_sensitivity.csv) |
| 9 | Annual edition links and feeds, [review_tables.py](scripts/review_tables.py) | [Feed counts](outputs/full/review/bulk_feed_by_year.csv), 2019–2025 work–edition links |
| 10 | Pooled publisher types, [review_tables.py](scripts/review_tables.py) | [Publisher classes](outputs/full/review/publisher_selfpub.csv), pooled 1923–1929 |
| 11 | Publisher types by cohort, [review_tables.py](scripts/review_tables.py) | [Publisher classes](outputs/full/review/publisher_selfpub.csv), individual cohort rows |
| 12 | Editions by year, source and group, [review_tables.py](scripts/review_tables.py) and [print_tables.py](scripts/print_tables.py) | [Feed and group counts](outputs/full/review/bulk_feed_by_year.csv), 2012–2025 work–edition links |
| 13 | Agreement before adjudication, [audit_tables.py](scripts/audit_tables.py) | [Agreement by sheet](outputs/full/validation/agreement/agreement.csv) |
| 14 | Accuracy at four measurement steps, stage 04 and [audit_tables.py](scripts/audit_tables.py) | [Weighted audit metrics](outputs/full/validation/audited_metrics.csv), pooled rows |
| 15 | Digitisation by cohort, stage 05 and [print_tables.py](scripts/print_tables.py) | [Kaplan–Meier steps](outputs/full/descriptive/D4_KM.csv), day zero and final observation |

## Paper figures

| Figure | Drawing code | Inputs, plotted values and generated filename |
|---|---|---|
| 1 | [draw_workflow.py](scripts/draw_workflow.py) | [Frame counts used for the bands](outputs/full/review/data_flow_table.csv) → `fig_method_workflow.drawio` |
| 2 | [draw_extra_figures.py](scripts/draw_extra_figures.py) | [Work-year strata](outputs/full/review/workyear_strata.csv), [agreement](outputs/full/validation/agreement/agreement.csv), [plotted values](outputs/figure_values/fig_extra_validation_values.csv) → `fig_extra_validation.pdf` |
| 3 | [draw_results_figures.py](scripts/draw_results_figures.py) | [Nine-month estimates](outputs/full/descriptive/D2_D3_estimates.csv), [plotted values](outputs/figure_values/results_figures_values.csv) with figure ID `1` → `fig1_editions.pdf` |
| 4 | [draw_extra_figures.py](scripts/draw_extra_figures.py) | [Annual feed counts](outputs/full/review/bulk_feed_by_year.csv), [plotted values](outputs/figure_values/fig_extra_feed_values.csv) → `fig_extra_feed.pdf` |
| 5 | [draw_extra_figures.py](scripts/draw_extra_figures.py) | [Publisher classes](outputs/full/review/publisher_selfpub.csv), [plotted values](outputs/figure_values/fig_extra_publishers_values.csv) → `fig_extra_publishers.pdf` |
| 6 | [draw_results_figures.py](scripts/draw_results_figures.py) | [Kaplan–Meier steps](outputs/full/descriptive/D4_KM.csv), [plotted values](outputs/figure_values/results_figures_values.csv) with figure ID `S1` → `figS1_free_copies.pdf` |

## Citation

Please cite *New editions, publishers and free digital copies after US Public Domain Days, 2019–2025*. The journal reference and DOI will be added on publication. Cite the catalogue providers when using their data.

## Licence

The [MIT licence](LICENSE) covers the code. The [data guide](data/README.md) describes the source terms. The workflow icons retain their [Tabler MIT notice](scripts/icons/LICENSE).
