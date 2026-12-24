# ADR 0001: Separate the source code from the evaluation workspace

- Status: Accepted
- Date: 2026-09-10

## Context

Runners, benchmark configs, datasets and outputs used to live in several root folders. This made Docker/Make
paths hard to follow and made it easy to confuse runtime code with experiment data.

## Decision

All importable logic and the CLI live in `src/vietraglab`. Experiment-only assets live in `eval`: datasets,
configs, runners and outputs. The test package stays in `tests`; documents in `docs`; secrets stay separate at
the root and are not committed.

Dependencies are managed with `pyproject.toml` + `uv.lock`. Local work uses `uv sync` and `uv run`; Docker uses
`uv sync --frozen` on the same lockfile.

## Consequences

- There is one place to look for runtime code and one place to look for evaluation.
- Datasets are not baked into the Docker image; Compose mounts them read-only.
- Evaluation outputs are mounted writable and ignored by Git.
- Every old command that used `data/`, `scripts/`, `configs/` or `outputs/` must switch to the paths under `eval/`.
