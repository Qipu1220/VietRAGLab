"""Stable CLI entry point; stage implementations live in commands."""

import sys

from .commands.dataset import _index, _prepare
from .commands.parser import parse_args
from .commands.reformulation import _reformulate, _reformulate_dataset
from .commands.rerank import _rerank
from .commands.retrieval import _rag
from .commands.transformation import _transform, _transform_index, _transform_rag
from .commands.transformed_eval import _transform_eval
from .observability import LOGGER


def main() -> int:
    args = parse_args()
    LOGGER.reset(args.command)
    LOGGER.event("execution.started")
    try:
        {
            "prepare": _prepare,
            "index": _index,
            "transform": _transform,
            "transform-index": _transform_index,
            "transform-rag": _transform_rag,
            "transform-eval": _transform_eval,
            "rag": _rag,
            "rerank": _rerank,
            "reformulate": _reformulate,
            "reformulate-dataset": _reformulate_dataset,
        }[args.command](args)
    except KeyboardInterrupt as exc:
        LOGGER.finish("FAILED", exc)
        print("ERROR [KeyboardInterrupt]: execution cancelled", file=sys.stderr)
        return 130
    except Exception as exc:
        LOGGER.finish("FAILED", exc)
        print(f"ERROR [{exc.__class__.__name__}]: {exc}", file=sys.stderr)
        return 1
    LOGGER.finish("SUCCEEDED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
