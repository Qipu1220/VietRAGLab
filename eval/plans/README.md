# Experiment plans

Each campaign has a dated directory containing its design, exact method inventory
and execution checklist. Configuration remains under `eval/configs/`; generated
results remain under `eval/outputs/`. Plans do not establish experiment completion.

[Performance audit and proposed protocol](retrieval-ablation-2026-10-10/PERFORMANCE_PROTOCOL.md)
separates current quality/search timings from missing online/resource/cost
measurements and links primary-paper efficiency examples.

| Campaign | Design | Checklist | Inventory |
|---|---|---|---|
| Retrieval ablations, 2026-10-10 | [Three-plan protocol](retrieval-ablation-2026-10-10/README.md) | [4,231 experiments](retrieval-ablation-2026-10-10/CHECKLIST.md) | [methods.csv](retrieval-ablation-2026-10-10/methods.csv) |

The current v3 campaign includes unchanged paper controls, independent single-model
branches and every combined model/representation solution on the ten active datasets,
without reranking. Core axes: 15 model subsets × 7 representation subsets × two
query modes × dense/dense+BM25, plus two shared BM25 controls per dataset.
[coverage.csv](retrieval-ablation-2026-10-10/coverage.csv) records the complete core grid.
The [v2 snapshot](retrieval-ablation-2026-10-10/archive/v2/README.md) is superseded. The config is
[research-campaign.json](../configs/research-campaign.json).
