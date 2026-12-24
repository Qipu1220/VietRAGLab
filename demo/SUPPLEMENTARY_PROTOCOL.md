# Protocol of the two supplementary experiments

Written on 2026-12-24, before the runs. All parameters are fixed here; each comparison is run once for its result and reported for every eligible dataset, including unfavorable outcomes.

This is an English translation of the Vietnamese original, which is kept in the Git history (`demo/GIAO_THUC_BO_SUNG.md`). Only file names were updated.

Common parts: corpora, E5 encoding (pinned revision), BM25, min-max normalization, 0.7/0.3 weights and the fusion of two representations as in `core.py`. Main metric: MRR@10. Differences are paired by query, with a cluster bootstrap of 10,000 resamples (seed 42, functions of `analysis/stats_utils.py`) and Holm correction within each family (one family = one comparison across datasets).

## A. Chunking control (C)
- Question: does the benefit of R+E come from the generated content or from the short units?
- C: split the original text of each document into sentences and merge consecutive sentences until they reach the mean length (in whitespace-separated units) of the extractions of that same document; documents without extractions use the dataset mean. Sentences longer than twice the target are hard-split at the target. The chunks cover the whole text and do not overlap.
- Compared on the queries of the main campaign: R+C with R (E5+BM25), and R+E with R+C.

## B. Unseen queries
- Queries: rows of the source file whose context (after truncation to 8192 tokens and normalization) is in the indexed corpus and whose question does not match (after normalization, ignoring case) any question of the main sample; duplicate questions are removed; above 1000, a random 1000 are taken (seed 42).
- Only datasets with at least 100 such queries count.
- Comparisons: R+E with E5+BM25 (confirmatory), and R+E with R+C (secondary).
- Known limitation: the corpora are unchanged, so only the queries are new; the proposed configuration cannot be run because it needs the OpenAI service and Qwen.

## C. Chunking with unaccented queries, and the cost of R+C
Written on 2026-12-24, after the results of A and B, before running this part.
- Question: is R+C more robust than R+E when queries lose their accents, and how much time and storage does it take?
- Queries: the saved unaccented version of the main campaign (field `input` of the runs `unacc / <dataset> / p1-e5-bm25`), all ten datasets. Corpora, chunks C, extractions E and fusion as in part A.
- Comparisons: R+C with R, and R+E with R+C; statistics as in part A, each comparison being one family of ten datasets. Recomputed R and R+E must match the saved numbers in the unaccented query table within 0.1 points; larger gaps are reported.
- Cost: time to encode the chunks C at indexing; size of the float32 vectors; time per query (query encoding, scoring, fusion, ranking) of R, R+C and R+E, sequential over the first 100 accented queries of each dataset after 10 warm-up queries, reported as medians.
