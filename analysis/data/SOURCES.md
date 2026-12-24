# Origin of the data files in this folder

Collected on 2026-12-04 from the VietRAGLab checkout on the experiment host (read-only).

- `index_sizes.csv`: number of records (first dimension of `embeddings.npy`) and size of each index folder in
  `eval/outputs/paper-q1000-seed42-2026-10-10/<dataset>/assets/`
  (`indexes/<model>-raw`, `<model>-{extraction,anchors}-model-output-v8`).
- `transform_stats.csv`: `manifest.json`, `units.jsonl` and `anchors.jsonl` in
  `.../assets/transform-model-output-v8/`. Tokens only cover new requests of this campaign; cached responses
  do not record tokens.

Generate the table with `python3 -I analysis/gen_offline.py`.
