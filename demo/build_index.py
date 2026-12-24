"""Encode the corpus of each dataset with E5 and save it to cache/.

Usage: uv run python build_index.py [dataset ...]   (default: all ten datasets)
"""
import os
import sys
import time

import numpy as np

import loi as core

MODEL_NAME = "intfloat/multilingual-e5-large"
MODEL_REVISION = "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3"


def load_e5():
    import torch
    from sentence_transformers import SentenceTransformer
    device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    try:  # no network access needed if the model is already downloaded
        model = SentenceTransformer(MODEL_NAME, revision=MODEL_REVISION, device=device, local_files_only=True)
    except OSError:
        model = SentenceTransformer(MODEL_NAME, revision=MODEL_REVISION, device=device)
    model.max_seq_length = 512
    return model


def encode(model, texts, prefix, batch_size=16):
    return model.encode([prefix + text for text in texts], batch_size=batch_size, normalize_embeddings=True,
                        convert_to_numpy=True, show_progress_bar=False).astype(np.float32)


def main():
    os.makedirs(core.CACHE, exist_ok=True)
    runs = core.danh_sach_run()
    model = load_e5()
    print("Device:", model.device, flush=True)
    for dataset in sys.argv[1:] or core.TEP:
        queries = core.du_doan(runs[dataset, "p1-bm25"])
        doc_ids, texts, _ = core.doc_kho(dataset, queries)
        start = time.time()
        doc_vectors = encode(model, texts, "passage: ")
        query_vectors = encode(model, [q["input"] for q in queries.values()], "query: ")
        # The array names are part of the cache format read by the other demo modules.
        np.savez(os.path.join(core.CACHE, dataset + ".npz"), D=doc_vectors, Q=query_vectors, ma=np.array(doc_ids),
                 vb=np.array(texts, dtype=object), qid=np.array(list(queries)))
        print(f"{dataset}: {len(doc_ids)} documents, {len(queries)} queries, {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
