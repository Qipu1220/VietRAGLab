# Dataset manifest

The dataset files are **not included** in this repository. Download them from
[ViRE](https://github.com/longstnguyen/ViRE) at commit
`dfd092cf0750f304f67264455aa91b4723618f51` and copy the contents of its `data/`
directory here. `SHA256SUMS` lists the files used in the experiments.

`VlogQA_2.csv` had a local modification in our experiments, so its checksum
differs from the upstream file.

## Active files — Table 10/11

Only the [10 active datasets](../../docs/dataset-scope.md) are in the default
experiment scope. Source files follow the requested table order:

| Group | Dataset | File |
|---|---|---|
| Table 10 — Low-performing | CSConDa | `CSConDa.csv` |
| Table 10 — Low-performing | EduCoQA | `EduCoQA.csv` |
| Table 10 — Low-performing | VlogQA | `VlogQA_2.csv` |
| Table 10 — Low-performing | ViRe4MRC | `ViRe4MRC_v2.csv` |
| Table 11 — High-performing | ViRHE4QA | `ViRHE4QA_v2.csv` |
| Table 11 — High-performing | ALQAC | `ALQAC.csv` |
| Table 11 — High-performing | ZaloLegalQA | `ZaloLegalQA/dataset.csv`; qrels `ZaloLegalQA/all.jsonl` |
| Table 11 — High-performing | ViNewsQA | `ViNewsQA.csv` |
| Table 11 — High-performing | ViMedAQA | `ViMedAQA_v2.csv` |
| Table 11 — High-performing | UIT-ViQuAD | `UIT-ViQuAD2.csv` (profile `UIT-ViQuAD2`) |

Out-of-scope dataset inventory is in [Archived datasets](../../docs/archive-datasets.md).

## Licence and redistribution

The MIT licence at the repository root applies to VietRAGLab **code only**.
It does not relicense any dataset in this directory.

- `EduCoQA.csv` and `CSConDa.csv` are CC BY-NC 4.0 (non-commercial research).
- Every other dataset remains under its original upstream terms. Check and
  comply with each upstream licence before redistributing or using commercially.

The migration source is [ViRE](https://github.com/longstnguyen/ViRE), whose
README identifies the original benchmark sources and licence policy. Keeping
this manifest, the checksums, attribution, and restrictions in public forks is
required for a responsible release.
