# Active benchmark datasets

Effective 05 October 2026, experiment plans and batch runs are limited to the
following **10 datasets**, unless the user explicitly requests a different scope.
This list is the dataset scope of the [canonical protocol](evaluation-pipeline.md).

## Low-performing datasets — Table 10

| # | Dataset | Local source | CLI / transformation profile |
|---|---|---|---|
| 1 | CSConDa | `eval/datasets/CSConDa.csv` | `CSConDa` |
| 2 | EduCoQA | `eval/datasets/EduCoQA.csv` | `EduCoQA` |
| 3 | VlogQA | `eval/datasets/VlogQA_2.csv` | `VlogQA` |
| 4 | ViRe4MRC | `eval/datasets/ViRe4MRC_v2.csv` | `ViRe4MRC` |

## High-performing datasets — Table 11

| # | Dataset | Local source | CLI / transformation profile |
|---|---|---|---|
| 5 | ViRHE4QA | `eval/datasets/ViRHE4QA_v2.csv` | `ViRHE4QA` |
| 6 | ALQAC | `eval/datasets/ALQAC.csv` | `ALQAC` |
| 7 | ZaloLegalQA | `eval/datasets/ZaloLegalQA/dataset.csv`; qrels `all.jsonl` in the same directory | `ZaloLegalQA` |
| 8 | ViNewsQA | `eval/datasets/ViNewsQA.csv` | `ViNewsQA` |
| 9 | ViMedAQA | `eval/datasets/ViMedAQA_v2.csv` | `ViMedAQA` |
| 10 | UIT-ViQuAD | `eval/datasets/UIT-ViQuAD2.csv` | `UIT-ViQuAD2` |

Table membership follows the user's requested grouping; it is not a new metric
calculation. Use **UIT-ViQuAD** in the table and **UIT-ViQuAD2** for the existing
local file/profile. No dataset file, ID, qrels or artifact is renamed.

## Execution and reporting

- “All datasets” means these 10 active datasets. Do not discover the run list
  from every folder, registered profile or legacy benchmark config.
- Run the full required stages within each chosen dataset according to the
  [pipeline](evaluation-pipeline.md) and [runbook](../RUNBOOK.md).
- Keep Table 10 and Table 11 separate and preserve the order above. Compare
  methods within a dataset and compatible protocol; do not average metrics
  across different qrels/protocols.
- Scope membership does not imply completion. UIT-ViQuAD currently has no
  retained retrieval artifact; report PARTIAL until the required evidence exists.
- Dataset information outside this scope is in [Archived datasets](archive-datasets.md).
  Their existing data, code support, caches and artifacts are preserved, but no
  new run or resume is scheduled for them without an explicit user request.
