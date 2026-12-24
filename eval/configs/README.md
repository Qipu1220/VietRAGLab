# Legacy raw-corpus evaluation configs

These legacy configs are not the active dataset run list. For new experiments,
use only the [10 active datasets — Table 10/11](../../docs/dataset-scope.md);
exclude [archived datasets](../../docs/archive-datasets.md) unless explicitly requested.

These JSON files configure the historical baseline matrix. They do not perform
corpus extraction/anchors or guarantee the four-model transformed Full Solution.
Read [`../../docs/evaluation-pipeline.md`](../../docs/evaluation-pipeline.md)
before using them.

Chỉ dùng schema benchmark multi-vector chuẩn:

- `benchmark.multi-vector.example.json`: một dataset, đủ ba reranker.
- `benchmark.multi-vector.all.json`: nhiều dataset, đủ ba reranker.
- `benchmark.multi-vector.extended.json`: lựa chọn riêng gồm 7 run cũ và 8 run
  AITeamVN/Jina mới; mặc định retrieval-only.

Config cũ phải có:

- `query_mode`: `original` hoặc `reformulated`;
- đúng hai index `e5` và `openai`;
- đúng bảy retrieval run theo legacy matrix;
- `rerankers`: mảng rỗng hoặc tối đa một cấu hình cho mỗi backend Cohere,
  Nemotron và Qwen3.

Khi có reranker, runner chỉ chấm lại ba run hybrid: `e5-hybrid`,
`openai-hybrid` và `multi-hybrid`. BM25 và các run dense-only luôn chỉ là
baseline để không tiêu quota/API cho các ablation đó.

Các schema cũ `models` + `methods` đã bị loại bỏ vì cho phép bỏ qua query formula
stage, chạy thiếu bảy retrieval baseline hoặc gắn rerank vào một method riêng.
Muốn retrieval-only, sao chép config chuẩn và đặt:

```json
{
  "query_mode": "original",
  "rerankers": []
}
```

Config mở rộng khai báo bốn index, multi-run dùng `indexes` + `weights`, và chọn
nguồn rerank bằng `rerank_runs`. Weight phải ứng với từng index; runner chuyển
chúng thành các cờ `--dense-index-dir`/`--dense-weight` và chạy index/model tuần
tự để không giữ cả bốn model trong RAM/VRAM.
