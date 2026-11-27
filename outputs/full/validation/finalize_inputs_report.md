# J5 stage 04 finalize inputs

**Inputs written.**

The in-memory CSV round-tripped through the notebook reader. All 1,508 blind IDs matched both readers, including five blind rereads. The 69 disagreements matched the approved proposals. The second adjudication covered 152 renewals and 39 work-years. Its evidence basis is in the adjudication_note column.

| Sheet | Rows | Coder 1 | Coder 2 | Adjudicated | Rows with any U |
|---|---:|---|---|---|---:|
| renewal | 300 | 1=143, U=157 | 0=3, 1=145, U=152 | 0=152, 1=148 | 157 |
| work_links | 408 | IDs=257, NONE=149, U=2 | IDs=256, NONE=149, U=3 | IDs=257, NONE=148, U=3 | 5 |
| edition_links | 400 | 0=7, 1=393 | 0=6, 1=394 | 0=6, 1=393, U=1 | 1 |
| workyears | 400 | 0=171, 1=192, U=37 | 0=170, 1=190, U=40 | 0=205, 1=194, U=1 | 52 |

Across the four sheets, 215 distinct rows contain U in at least one judgment, including 5 adjudicated U answers.

Each work-link answer marked IDs contains at least one work ID. The 2018 extract contained 996 of 996 distinct IDs from both runs.

## Indeterminate after adjudication

- renewal (0) — none
- work_links (3) — cfedaa335dec23daa7c8ee7fcc0c2652, 09b13b112ee68bb4435d41b6d9ed71e5, 7de5997eefd2b8cf7aaa132cecc9f89b
- edition_links (1) — 58865ceb2fc729907fd961ab7dcefbac
- workyears (1) — c40e4598b0b655b273289151eb5a6aa3

## Pilot round 1

| Sheet | Exact matches | Observed agreement | Kappa | Largest class | Gwet’s AC1 | Decision | Rows with U | Rows differing from full coding |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| renewal | 20/20 | 1.0 | 1.0 | 60.0% | 1.000 | pass | 8 | 0 |
| work_links | 19/20 | 0.95 | 0.9410029498525073 | 35.0% | 0.947 | pass | 0 | 1 |
| edition_links | 19/20 | 0.95 | 0.0 | 97.5% | 0.947 | pass | 1 | 1 |
| workyears | 20/20 | 1.0 | 1.0 | 55.0% | 1.000 | pass | 0 | 1 |

The pilot agreement rule requires at least 16 exact matches in 20 rows. When the largest class exceeds 90% of both readers’ pooled answers, observed agreement and Gwet’s AC1 must each reach 0.80. Otherwise Cohen’s kappa must reach 0.80. The pilot brief for each sheet supplies its instruction digest. The table uses the original pilot answers.

- work_links d2a1583159a4befa9ea4ae3856b88fad (coder_2), full coding adds none and drops OL14917789W, OL16287033W.
- edition_links 8e3149bdc8d94e3a421e38fd2e690046 (coder_1), pilot U, full 1.
- workyears 88e950b7ca684002a3693061a0e75ac0 (coder_1), pilot 0, full U.

Finalize's pilot check accepted the original 20 rows of each sheet and reported the differences above.

## Work-year evidence

Both readers answered 1 with different edition-ID sets on 83 rows. The following blind-ID prefixes are unique across the full audit. Positive work-years use the second adjudication’s edition IDs when supplied. All other positives use the union of both readers’ citations.

- No shared ID (16) — 32af5620, 32ba0c1a, 410bd233, 4124a760, 414b6f5f, 4ba78c61, 72f151be, 81f62823, 894943ea, 92bc48be, 97dfe879, 9fffb371, a2db8208, b19be521, d2a42261, ed0cd0a6.
- At least one shared ID (67) — 01206323, 081b0774, 0894327b, 09bf2644, 0d0be117, 0d112f4d, 18ada508, 1c1c97da, 24a54c18, 2c1e5e2f, 33a3077e, 34a82cfc, 36ad6c73, 377e1088, 39743d16, 39e228af, 4243fa96, 437e3d5d, 458b5f43, 4d5648f8, 4fd44599, 5959f44b, 5aae51c0, 64d91fb7, 6549b9d6, 69c6bdf2, 6a53f5df, 718f2e18, 7bdd5c88, 80067f84, 81f93c89, 82103f27, 838594fd, 85b1ef76, 88786531, 8b437330, 8da0776e, 927840f8, 9362bb23, 97c49d09, a0ab74df, a435641c, aa47a61c, aa8975bd, aa89e2d1, b16aea76, bae506f1, bafc3968, be8758cf, c0061291, ccd9df3a, ce66f9ff, d7728d10, da56c425, dd342290, df056cca, e0d7db7d, e3ed3e03, e70227b0, e954e915, edcc2d3b, eee45a53, ef3bf7dc, efe3f9ab, f09c7544, f1f24575, f9e343a1.

Edition dates were checked against the two retained extracts and, where a live lookup would be needed, captured OL records. 0 row/edition pairs lack sufficient cached metadata for this check. Finalize requests every qualifying ID from Open Library, reports failed IDs with their blind row and evidence field, and stops before estimates on verification failure.

