# Vietnamese retrieval comparison demo

Three functions: enter a query (F1), view the ranked list (F2), compare two methods (F3).

| Method | Source of the results | Supported queries |
|---|---|---|
| BM25, E5, E5+BM25 | computed live | any |
| E5+BM25 with R+E (original text and extractions) | computed live on the extractions of the main campaign | any |
| E5+BM25 with R+C (original text and chunks) | computed live on the chunks from `build_chunks.py` | any |
| E5+BM25+Q, proposed configuration Q+R+E+A+M | saved rankings | the 9041 evaluation queries |

The last two need Qwen3-4B, and the proposed configuration also needs OpenAI embeddings, so they are not run live on new queries.

## Usage

Requires [uv](https://docs.astral.sh/uv/), git, a network connection and about 4 GB of disk space for the first run. No API key is needed.

```sh
uv sync                               # install the libraries from uv.lock
sh download_data.sh                   # download the ViRE data, commit dfd092cf
uv run python build_index.py          # encode the ten corpora with E5, writes cache/*.npz
uv run python build_chunks.py         # build the chunks for R+C, writes cache/chunks/
uv run python server.py               # open http://127.0.0.1:8017
uv run python check_demo.py --quick   # functional tests, under a minute
uv run python check_demo.py           # also compares 9041 queries through the API and measures time
```

To try a small dataset first: `build_index.py EduCoQA` and `build_chunks.py EduCoQA`. `check_demo.py` needs all ten datasets. On an Apple M4, encoding the VlogQA chunks takes about 21 minutes; the other datasets take under 4 minutes each.

**R+E needs `cache/extractions/`**, which is not in this repository because the extractions derive from third-party data. Without it, R+E reports missing data and `check_demo.py` skips its tests. To get them, regenerate the extractions with `viet-rag`, which costs money.

`rankings/*.json.gz` holds query IDs, row numbers in the ViRE files, relevant documents and the top 100 document IDs of six configurations of the main campaign, without text. The two saved configurations therefore show ranks but not the rewritten query.

The page is in Vietnamese. Its texts are in `static/strings.vi.json`.

## Demo script

1. Dataset CSConDa, type `1595` in the sample box, compare E5+BM25 with R+E (needs `cache/extractions/`). The relevant document moves from rank 9 to rank 1, both columns computed live. The best-matching extraction of each document is shown below it.
2. Change method B to the proposed configuration. The relevant document is also at rank 1, read from the saved rankings.
3. Type a question of your own and compare BM25 with R+C.
4. Dataset ViRHE4QA, sample `818`, compare E5+BM25 with E5+BM25+Q. Rewriting the query drops the relevant document from rank 1 to rank 40, a case where the method hurts.

## Files

| File | Role |
|---|---|
| `core.py` | Rebuilds the q1000 corpora, tokenization, unit score pooling, normalization and fusion |
| `bm25.py` | Exact BM25, IDF `ln(1 + (N-n+0.5)/(n+0.5))` |
| `build_index.py` | Encodes with `intfloat/multilingual-e5-large`, pinned revision |
| `build_chunks.py` | Cuts the original text into short chunks and encodes them, used by R+C |
| `server.py`, `static/` | API server and web page |
| `export_rankings.py` | Creates `rankings/` from the full export |
| `check_demo.py` | Tests through the API, writes `results_check.json` |

When a sample is selected, the page sends its query ID. There are 40 groups of queries with identical text but different relevant documents; if such a text is typed by hand, the program asks for an ID.

CSConDa and EduCoQA are licensed under CC BY-NC 4.0. The server only listens on 127.0.0.1.

## Supplementary experiments

`SUPPLEMENTARY_PROTOCOL.md` records the design written before the runs. The scripts below need `cache/extractions/`. `supplementary.py` and `supplementary_chunks.py` also need the full run export (`VIETRAGLAB_EXPORT`) and `analysis/Tables/used_runs.tsv` from `gen_tables.py`. Their results are included.

| Script | Result |
|---|---|
| `supplementary.py`: R+C versus R+E, unseen queries | `results_supplementary.json` |
| `supplementary_chunks.py`: unaccented queries, time and storage | `results_chunks.json` |
| `analyze_truncation.py`: split by the 512-token limit of E5 | `results_truncation.json` |
| `analyze_language.py`: approximate count of English extractions | `results_language.json` |

In the first two files, `q` is a hash of the normalized question. `analyze_truncation.py` compares words, so it needs the file with question texts that `supplementary.py` writes. `python3 -I ../analysis/gen_supplementary.py` regenerates the tables from them.
