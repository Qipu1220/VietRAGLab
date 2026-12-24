"""Build cache/chunks from the original texts and the target lengths released in rankings/.

Usage: uv run python build_chunks.py [dataset ...]   (after build_index.py)
Produces the same chunks C as supplementary_chunks.py without the extractions of the commercial model.
"""
import json
import os
import sys

import numpy as np

import core
from supplementary import split_chunks


def chunks_of(dataset):
    index = core.load_index(dataset)
    target = core.compact_rankings(dataset)["chunk_target_length"]
    return [(doc_id, chunk) for doc_id, text in zip(index["doc_ids"].tolist(), index["texts"].tolist())
            for chunk in split_chunks(text, target[doc_id])]


def main():
    from build_index import encode, load_e5
    folder = os.path.join(core.CACHE, "chunks")
    os.makedirs(folder, exist_ok=True)
    model = load_e5()
    for dataset in sys.argv[1:] or core.DATASETS:
        chunks = chunks_of(dataset)
        np.save(os.path.join(folder, dataset + ".npy"), encode(model, [text for _, text in chunks], "passage: "))
        with open(os.path.join(folder, dataset + ".json"), "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False)
        print(dataset, len(chunks), "chunks", flush=True)


if __name__ == "__main__":
    main()
