# Docker + Make

The image uses Python 3.11 and the environment locked by `uv.lock`. The Dockerfile takes `uv` 0.12.12, installs
CPU Torch with `uv pip` from the Linux wheel cache, then syncs the rest with `uv sync --frozen`. Torch is locked
from the CPU index in `pyproject.toml`; the image has no CUDA. The cache is only bound during the build step and
is not part of the final image.

## Quick start

```powershell
make build
make test
make smoke
make pipeline FORMULA_MODE=reformulated RERANK_MODE=none
```

- `build`: creates the image `vietraglab:cpu`.
- `test`: imports every integration dependency and runs the tests in the image.
- `smoke`: uses a real Elasticsearch to check index creation/reuse, rejection of a wrong corpus, BM25, metrics
  and artifacts; it downloads no model and calls no API.
- `pipeline`: prepare, two indexes, query formula, all 7 retrieval runs, optional rerank, verify and summary. The
  first run downloads E5.

## Mounts and data

| Host | Container | Mode |
|---|---|---|
| `eval/datasets/` | `/app/eval/datasets` | read-only |
| `eval/configs/` | `/app/eval/configs` | read-only |
| `eval/outputs/` | `/app/eval/outputs` | writable |
| `secrets/` | `/app/secrets` | read-only |

`.env`, secrets, datasets and outputs never enter the build context. The Hugging Face cache and Elasticsearch
data use named volumes; `make down` keeps both.

Elasticsearch runs locally without authentication and binds to `127.0.0.1:19200` on the host; the app calls
`http://elasticsearch:9200`. This setup is for benchmarks on a personal machine, not for a public service on
the Internet.

## Operating commands

```powershell
make up
make status
make logs
make config
make down
```

`make config` only validates Compose and does not print values from `.env`. If the Elastic registry is slow, add
this line to `.env` and run `make up` again:

```dotenv
ELASTICSEARCH_IMAGE=docker.io/library/elasticsearch:8.19.21
```

## API keys

The OpenAI key goes in `.env`:

```dotenv
OPENAI_API_KEY=...
```

Cohere keys go in `secrets/cohere.txt`, one key per line. Compose loads `.env` into the environment and mounts
`secrets/` read-only; build args are never used for credentials.

## Evaluation with Make

```powershell
make pipeline FORMULA_MODE=reformulated RERANK_MODE=none
make pipeline-rerank FORMULA_MODE=reformulated RERANK_MODE=cohere
make pipeline-rerank FORMULA_MODE=reformulated RERANK_MODE=all
make benchmark MULTI_CONFIG=eval/configs/benchmark.multi-vector.example.json
```

Main overrides: `DATASET`, `CSV`, `EXPERIMENT`, `MAX_QUERIES`, `MODEL`, `BACKEND`, `FORMULA_MODE`, `RERANK_MODE`,
`CANDIDATE_K`, `KS`, `ALPHA` and `FORCE=1`. The standard protocol is in
[`docs/evaluation-pipeline.md`](../docs/evaluation-pipeline.md).

## Docker Desktop socket errors on Windows

The errors `initializing Inference manager ... dockerInference` and `initializing Secrets Engine ... engine.sock`
occur before Compose. On the development machine, Docker recovered after stopping the exact hung Docker processes
and renaming the two runtime folders that held stale sockets, so that Desktop could recreate them:

```text
%LOCALAPPDATA%\Docker\run
%LOCALAPPDATA%\docker-secrets-engine
```

The `*-stale-*` copies are kept; do not factory reset, and do not delete images, volumes or the WSL disk. Check the
content of both folders before applying this on another machine.

The repository has a Windows command that performs exactly this path-limited procedure:

```powershell
make docker-repair
```

The script only stops executables under `C:\Program Files\Docker`, only backs up a runtime directory when it finds
the exact socket `dockerInference` or `engine.sock`, checks that the parent is not a reparse point, then reopens
Desktop. It does not delete the backups.

References: [Docker Compose services](https://docs.docker.com/reference/compose-file/services/),
[Elasticsearch Docker 8.19](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/docker.html),
[Docker Desktop issue #448](https://github.com/docker/desktop-feedback/issues/448).
