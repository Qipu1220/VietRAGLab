# Nguồn của các tệp số liệu trong thư mục này

Lấy ngày 04/12/2026 từ kho VietRAGLab trên máy thực nghiệm (chỉ đọc).

- `index_sizes.csv`: số bản ghi (chiều đầu của `embeddings.npy`) và dung lượng
  từng thư mục chỉ mục trong `eval/outputs/paper-q1000-seed42-2026-10-10/<bộ>/assets/`
  (`indexes/<mô hình>-raw`, `<mô hình>-{extraction,anchors}-model-output-v8`).
- `transform_stats.csv`: `manifest.json` và `units.jsonl`, `anchors.jsonl` trong
  `.../assets/transform-model-output-v8/`. Token chỉ tính cho yêu cầu gọi mới
  trong đợt này; phần dùng lại bộ đệm không ghi token.

Sinh bảng: `python3 -I analysis/gen_offline.py`.
