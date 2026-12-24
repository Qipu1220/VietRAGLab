# Kiến trúc kỹ thuật VietRAGLab

## Mục tiêu

Mục tiêu chính của VietRAGLab là đánh giá một solution retrieval tiếng Việt
end-to-end: biến đổi corpus thành extraction và anchor grounded, lập index hai
representation bằng bốn embedding model, reformulate query một lần, fusion dense
với BM25, rerank candidate đã lưu và truy ngược kết quả về evidence gốc.

Thiết kế tách chuẩn bị dữ liệu, transformation, indexing, query formulation,
retrieval, rerank và verification thành các stage có artifact riêng. Một corpus
đã đóng băng được dùng lại cho mọi ablation, nhờ đó chênh lệch metric phản ánh
thay đổi phương pháp thay vì thay đổi mẫu dữ liệu. Ma trận raw-corpus bảy method
là baseline legacy, không phải full solution; định nghĩa chuẩn nằm tại
[`../evaluation-pipeline.md`](../evaluation-pipeline.md).

## Sơ đồ xử lý

```mermaid
flowchart LR
    A[CSV và qrels] --> B[prepare]
    B --> C[dataset.json.gz]
    C --> T[grounded extraction + anchors]
    C --> Q[shared query reformulation]
    T --> D1[E5 extraction/anchor indexes]
    T --> D2[OpenAI extraction/anchor indexes]
    T --> D3[AITeamVN extraction/anchor indexes]
    T --> D4[Jina extraction/anchor indexes]
    C --> F[BM25 over frozen parent corpus]
    D1 --> G[4-model dense fusion by parent doc_id]
    D2 --> G
    D3 --> G
    D4 --> G
    Q --> G
    Q --> H
    F --> H[BM25]
    G --> I[hybrid fusion]
    H --> I
    I --> J[artifact và metrics]
    J --> K[Cohere Pro rerank top 50]
    K --> L[comparison, bootstrap, status và report]
```

`prepare` là ranh giới đóng băng query, corpus, qrels, document ID, seed và cách
sampling. `transform` không nhận answer/qrels và chỉ tạo nội dung grounded từ
source. Mỗi `transform-index` encode extraction/anchor trong một không gian
vector độc lập. Query reformulation là một artifact dùng chung cho dense, BM25
và rerank. Retrieval gom score record về parent trước fusion; rerank chỉ sắp lại
phần đầu ranking đã lưu, không retrieval lại.

## Ranh giới thư mục

```text
VietRAGLab/
├── src/vietraglab/          # package, CLI và toàn bộ logic chạy chính
├── eval/
│   ├── datasets/            # dữ liệu benchmark và thông tin giấy phép
│   ├── configs/             # cấu hình benchmark nhiều dataset/model
│   ├── scripts/             # runner, summary và smoke test eval
│   ├── outputs/             # artifact sinh ra, không commit
│   └── Makefile             # target prepare/index/eval/rerank
├── tests/
│   ├── unit/                # unit/regression test cho package và runner
│   └── integration/         # service-level integration tests
├── docs/                    # kiến trúc và quyết định thiết kế
├── docker/                  # tài liệu vận hành container
├── make/                    # target Docker và môi trường
├── Dockerfile
├── compose.yaml
├── pyproject.toml
└── uv.lock
```

Mã trong `src/` không phụ thuộc đường dẫn dataset cụ thể. `eval/` là lớp
orchestration: nó chọn dataset, model, cutoff, seed và nơi ghi kết quả.

## Vai trò từng module

| Module | Trách nhiệm |
|---|---|
| `data.py` | Đọc CSV/JSONL qrels, deduplicate corpus, multi-gold, sampling và lưu dataset đóng băng |
| `transformations/` | Grounded extraction/anchors, validation, serialization, transformed index và parent retrieval |
| `retrieval/e5.py` | Backend local E5/Sentence Transformers: load model và encode batch chuẩn hóa L2 |
| `retrieval/openai.py` | Backend OpenAI embeddings: key, giới hạn token, batch, retry, usage và chuẩn hóa L2 |
| `retrieval/store.py` | Điều phối backend, cache embedding và lưu/đọc/kiểm tra vector store |
| `retrieval/elasticsearch.py` | Tạo BM25 index và kiểm tra index cũ trước khi tái sử dụng |
| `retrieval/bm25.py`, `fusion.py`, `ranking.py` | BM25 local, xếp hạng từ score và các phép chuẩn hóa score |
| `retrieval/pipeline.py` | Điều phối BM25, dense, hybrid và multi-vector trên cùng dataset/index |
| `query_formula/reformulation.py` | Một lần gọi OpenAI tạo một query Việt chuẩn dùng chung cho dense/BM25/rerank |
| `rerank/cohere.py` | Cohere client, đọc file key và round robin theo query |
| `rerank/nemotron.py` | Adapter local NVIDIA Nemotron Rerank 1B |
| `rerank/qwen3.py` | Adapter local Qwen3-Reranker-0.6B theo recipe causal-LM |
| `rerank/core.py` | Window document, gom score và reorder candidate head |
| `metrics.py` | Recall, MRR, MAP và nDCG, có kiểm tra shape đầu vào |
| `significance.py` | Paired bootstrap để đo độ tin cậy của delta |
| `artifacts.py` | Data contract giữa retrieval, rerank và summary |
| `cli.py`, `commands/` | Entry point ổn định `viet-rag`; parser và handler tách theo stage |
| `evaluation/` | Selection 5 metric, kiểm tra stage và Full Solution offline |

## Query reformulation tiếng Việt dùng chung

Pipeline chuẩn chọn `FORMULA_MODE=original|reformulated`. `original` không gọi
LLM; `reformulated` thực hiện luồng dưới đây. `bilingual` chỉ là alias cũ.

Một prompt chỉ nhận query gốc và trả về JSON có đúng một trường:

```json
{
  "vietnamese_query": "Học phí UIT năm 2025 là bao nhiêu?"
}
```

Luồng định tuyến cố định:

```text
query gốc ──OpenAI/cache── vietnamese_query ─┬─ dense
                                       ├─ BM25/Elasticsearch
                                       └─ Cohere/Nemotron/Qwen3 rerank
```

Prompt yêu cầu bỏ teencode, chuẩn hóa chính tả, giữ nguyên phủ định, số liệu và
tên riêng, không tự trả lời hoặc thêm dữ kiện. OpenAI không nhận corpus, answer
hay qrels. File `query_reformulations.json` được ghi trước retrieval và chứa
query gốc, qid, một bản viết lại tiếng Việt, model, prompt version/hash và dataset/corpus
hash. Khi tái sử dụng file, loader kiểm tra đủ số lượng, đúng qid, đúng thứ tự,
query gốc và toàn bộ hash trước khi bất kỳ API trả phí nào được gọi. Cache
content-addressed cho phép experiment root khác dùng lại cùng kết quả.

Schema chỉ đảm bảo response có cấu trúc. Chất lượng chuẩn hóa và bảo toàn ý nghĩa vẫn
cần được audit theo mẫu, sau đó so sánh baseline query gốc với baseline reformulation.

## BM25, dense và hybrid

Dense document/query được chuẩn hóa L2; dot product vì thế tương đương cosine.
E5 dùng `passage: ` cho document và `query: ` cho query. OpenAI embeddings không
dùng hai prefix này.

Hybrid chuẩn hóa score theo từng query rồi tính:

```text
hybrid_score = alpha * dense_score + (1 - alpha) * bm25_score
```

**Legacy baseline hai mô hình:** dùng hai embedding riêng, chỉ kết hợp score sau khi remap theo
`doc_id` và min–max từng query trên toàn corpus:

```text
multi_dense = beta * norm(E5) + (1 - beta) * norm(OpenAI)
multi_hybrid = alpha * multi_dense + (1 - alpha) * norm(BM25)
```

Nhánh có score hằng được chuẩn hóa thành toàn số 0. `multi_dense` không được
normalize lại. Tie giữ thứ tự corpus E5 ổn định; mỗi `doc_id` chỉ xuất hiện một
lần. Mặc định `alpha=0.7`, `beta=0.5`, tức 35% E5 + 35% OpenAI + 30% BM25.

**Full Solution transformed:** max-pool record về parent trong từng representation,
chuẩn hóa và kết hợp extraction/anchors ở 0.5/0.5, sau đó kết hợp bốn model ở
0.25 mỗi model. Nhánh NumPy chuẩn hóa dense đã fusion trước hybrid; Qdrant fusion
trên các candidate đã prefetch. Không coi hai backend tương đương nếu chưa kiểm
tra ranking. Trọng số hybrid mặc định là dense 0.7/BM25 0.3; không ghép vector
khác không gian embedding.

`alpha=0.7` là cấu hình baseline, không phải hằng số tối ưu cho mọi domain. Khi
tuning alpha phải dùng validation split; test split chỉ dùng để báo cáo cuối.

## Cohere round robin

`secrets/cohere.txt` chứa một key mỗi dòng. Loader bỏ dòng trống, loại key trùng
nhưng giữ thứ tự đầu tiên. Query thứ `i` dùng key `i mod số_key`; toàn bộ window
của cùng document/query ở cùng request dùng chung client đó. Lỗi API được trả
thẳng lên và dừng run, không thử key tiếp theo, tránh biến quota failure thành
kết quả eval thiếu mà không báo.

## Các guard bảo vệ tính đúng của eval

1. Elasticsearch index cũ chỉ được dùng lại khi số document, analyzer, BM25
   `k1/b`, document ID, nội dung và thứ tự đều khớp. Nội dung được kiểm tra theo
   batch 256; cùng số lượng nhưng khác corpus bị từ chối.
2. `metrics.py` yêu cầu số ranking bằng số gold list và không chấp nhận tập query
   rỗng. Dữ liệu lệch shape gây lỗi thay vì tạo metric sai.
3. Rerank kiểm tra output directory trước khi đọc key hoặc tạo API client, tránh
   gọi API rồi mới phát hiện output đã tồn tại.
4. Candidate ranking lưu integer position cùng `doc_ids`; artifact là nguồn duy
   nhất cho rerank và comparison, tránh join lại bằng text.
5. Summary chỉ gom các run có đủ `metrics.json` và artifact. Nó không tự lấy
   trung bình chéo dataset/domain.
6. Hai vector index phải có cùng dataset/corpus hash và cùng ánh xạ `doc_id` →
   nội dung, query, qrels. Thứ tự document và dimension được phép khác.
7. Cache embedding keyed bởi backend, model, nội dung, prefix, dimension và cấu
   hình chuẩn hóa; metadata usage tách request hiện tại khỏi dữ liệu cache.

## Artifact contract

Mỗi run retrieval có:

```text
artifact.json.gz              corpus, qrels, query, ranking, score, metadata
ranks.json                    qid -> ordered document IDs
metrics.json                  aggregate retrieval metrics
timing.json                   retrieval latency và milliseconds/query
usage.json                    API usage hiện tại và cache reuse
query_reformulations.json     chỉ có khi bật reformulation
```

Run rerank thêm `comparison.json`, `timing.json` và `rank_changes.csv`. Với query
đã formulation, `questions` và `dense_questions` cùng là tiếng Việt chuẩn hóa,
còn `original_questions` giữ nguyên input. Artifact cũ không có hai field mới vẫn
đọc được.

## Dependency và runtime

`pyproject.toml` là khai báo dependency; `uv.lock` khóa toàn bộ graph. `uv sync
--extra all --dev` tạo `.venv` có thể tái lập. Docker cài wheel Torch CPU bằng
`uv pip`, sau đó `uv sync --frozen` phần còn lại từ cùng lockfile. Build sẽ dừng
nếu manifest và lock không đồng bộ. Torch lấy từ index CPU riêng trong cấu hình
uv.
