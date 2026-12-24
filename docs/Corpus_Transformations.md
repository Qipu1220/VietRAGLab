# Pipeline transformation corpus

Tài liệu này chỉ định nghĩa **stage transformation**. Hoàn tất transform/index
không đồng nghĩa hoàn tất Full Solution. Query reformulation, bốn dense model,
BM25, rerank và verification bắt buộc nằm trong protocol ở
[`evaluation-pipeline.md`](evaluation-pipeline.md).

Đây là implementation của đúng hai kỹ thuật:

1. trích xuất thông tin grounded từ corpus;
2. sinh câu hỏi neo grounded để mở rộng đường truy xuất.

`src/vietraglab/transformations/` dùng chung runner, schema/provenance validator, tokenizer adapter, cache, SQLite checkpoint, retry có giới hạn, failure registry, serializer và parent-aware retrieval. Phạm vi chạy hiện tại chỉ gồm [10 dataset — Table 10/11](dataset-scope.md): `CSConDa`, `EduCoQA`, `VlogQA`, `ViRe4MRC`, `ViRHE4QA`, `ALQAC`, `ZaloLegalQA`, `ViNewsQA`, `ViMedAQA`, `UIT-ViQuAD` (file/profile `UIT-ViQuAD2`). Profile ngoài phạm vi vẫn được giữ để đọc artifact cũ; thông tin riêng nằm trong [archive](archive-datasets.md).

Schema production là canonical và provider-strict: `source_id`, `units`, `unit.text`, `unit.context`, `unit.evidence`, `unit.context_evidence`, `unit.anchors`; mỗi anchor có câu hỏi và evidence riêng. Không có đường tương thích cho quote/string anchor/schema cũ. Offset phải khớp chính xác source bất biến; không có fuzzy/high-overlap recovery. Request kèm một `source.spans` catalog được tính deterministic từ raw text để model chọn offset thay vì tự đếm. Extraction được phép paraphrase: validator cấm đưa vào số/đơn vị không có trong evidence và yêu cầu giữ nguyên các nhóm nghĩa phủ định/cấm đoán, điều kiện, ngoại lệ, nghĩa vụ và ngưỡng. Context không rỗng vẫn phải là bản sao source chỉ khác whitespace.

## Luồng và hợp đồng dữ liệu

Sampled-campaign exception authorized by the user, 2026-10-13:
`model-output-observational-v1` retains generated text with quality warnings and
does not require paid semantic audit or manual repair. Canonical JSON, source
identity and evidence-offset validity remain technical requirements. Empty
anchors remain empty; publish exact representation gaps and preserve all source
parents/qrels for scoring. The standard strict contract below remains the default
for grounded Full Solution runs. Observational indexes use separate paths and
`model-output-validation.json`; their metadata must not certify semantic fidelity.

Implementation correction,2026-10-13: unpunctuated VlogQA transcripts are valid
source input. The audited sampled VlogQA profile uses `numeric-parent-coverage-v1`:
per-unit and per-anchor checks reject numbers/units absent from their own evidence,
while whole-window and whole-parent checks reject numbers/units omitted from
the entire extraction collection. An extraction citing a paragraph need not
repeat unrelated facts assigned to other units. Mandatory semantic auditing
still verifies entailment, entity/role relationships, qualifiers and complete
substantive coverage. Uncertain ASR number phrases must be retained as uncertain,
not silently corrected. Equivalent number-unit spacing is accepted; changes to
values, units or scale remain errors. This opt-in policy requires a semantic
auditor; other profiles and unaudited callers retain conservative per-unit checks.
Each unit and transformed index records the policy. v6/VlogQA output paths and
caches are distinct from v5; corpus content, parent IDs and qrels are unchanged.

Implementation update, 2026-10-11: the sampled background producer now uses
`EncoderBudget` for common lossless segmentation against all four actual encoder
tokenizers, document prefixes, Jina prompts and special tokens. Transformed
encoding rejects oversized inputs. It requires a cached separate-call semantic
audit of extraction entailment, qualifiers, source coverage and each anchor's
own evidence, in addition to numeric/context/offset checks. Automated LLM
judgments are not human factuality ground truth. Legacy callers without that
auditor retain conservative lexical guards and must not claim semantic-audit
certification. See fixes and evidence.

```text
raw source catalog
  -> LLM extraction (chỉ source + metadata allowlist)
  -> evidence/source-span validation
  -> serialize embedding text
  -> tokenizer của encoder, gồm prefix/context/special tokens
       <= 512: giữ nguyên extraction unit
       >  512: chia extraction theo nhóm câu/từ, không truncate
  -> extraction records và anchor records riêng
  -> embed/index
  -> max-pool về parent_doc_id
  -> trả evidence span từ raw source
```

`SourceReference` dùng offset Unicode `[start_char, end_char)`, `quote_hash` và `source_hash`. Mọi index record đều truy được theo chuỗi:

```text
index record -> extraction/anchor -> source span -> parent source document -> dataset
```

Anchor là record độc lập; câu hỏi không được nối vào extraction record. Retrieval gom score về `parent_doc_id` trước top-k và fusion. Điểm âm được khởi tạo bằng `-inf`, không dùng zero. Reranker/generation nên nhận `ParentResult.evidence`, không nhận synthetic text làm bằng chứng.

Qrels và evaluation IDs không đi qua transformation. `parent_doc_id` phải giữ nguyên evaluation parent ID của prepared dataset; không thay bằng source-family ID.

## Bốn arm kiểm chứng

`transform --arm` hỗ trợ:

- `raw`: baseline raw, không gọi LLM;
- `extraction`: chỉ index extraction;
- `anchors`: chỉ index anchors (LLM vẫn phải tạo extraction grounded để làm nguồn cho anchors);
- `extraction-anchors`: hai nhánh.

Smoke test offline dùng mock LLM và whitespace tokenizer:

```bash
PYTHONPATH=src python -m vietraglab.cli transform \
  --dataset ALQAC --source /path/to/frozen-source.csv \
  --text-col context --id-col doc_id --arm extraction-anchors \
  --llm-backend mock --output-dir eval/outputs/corpus-transformations/ALQAC/smoke
```

Trước một full paid run, chạy một paid smoke có giới hạn với `--max-sources 5` và output riêng. Có thể dùng chung cache production vì prompt/schema/model nằm trong cache key; chỉ response đã validation pass mới được tái sử dụng:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform \
  --dataset ZaloLegalQA \
  --source /app/eval/datasets/ZaloLegalQA/dataset.csv \
  --text-col context --id-col doc_id --title-col title \
  --arm extraction-anchors --llm-backend openai \
  --tokenizer-backend tiktoken --env-file .env \
  --max-sources 5 \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/smoke-v2 \
  --cache-dir /app/eval/outputs/docker/ZaloLegalQA/cache \
  --checkpoint /app/eval/outputs/docker/ZaloLegalQA/smoke-v2-checkpoint.sqlite
```

## Chạy thật bằng Docker

`compose.yaml` truyền `.env` vào service `app`, nên `OPENAI_API_KEY`,
`OPENAI_LLM_MODEL` và `OPENAI_EMBEDDING_MODEL` được dùng tự động. Build image
một lần:

```bash
docker compose build app
```

Chạy Zalo extraction + anchors thật:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform \
  --dataset ZaloLegalQA \
  --source /app/eval/datasets/ZaloLegalQA/dataset.csv \
  --text-col context --id-col doc_id --title-col title \
  --arm extraction-anchors --llm-backend openai \
  --tokenizer-backend tiktoken --env-file .env \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/transform \
  --cache-dir /app/eval/outputs/docker/ZaloLegalQA/cache \
  --checkpoint /app/eval/outputs/docker/ZaloLegalQA/checkpoints/transform.sqlite
```

Embed hai nhánh bằng `OPENAI_EMBEDDING_MODEL` trong `.env`:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform-index \
  --run-dir /app/eval/outputs/docker/ZaloLegalQA/transform \
  --arm extraction --dense-backend openai --env-file .env \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/index-extraction

docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform-index \
  --run-dir /app/eval/outputs/docker/ZaloLegalQA/transform \
  --arm anchors --dense-backend openai --env-file .env \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/index-anchors
```

Đánh giá bằng qrels gốc:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform-eval \
  --dataset ZaloLegalQA \
  --csv /app/eval/datasets/ZaloLegalQA/dataset.csv \
  --qrels /app/eval/datasets/ZaloLegalQA/all.jsonl \
  --qrels-qid-col query-id --qrels-docid-col corpus-id --qrels-rel-col score \
  --extraction-index /app/eval/outputs/docker/ZaloLegalQA/index-extraction \
  --anchor-index /app/eval/outputs/docker/ZaloLegalQA/index-anchors \
  --dense-backend openai --env-file .env --candidate-k 100 \
  --output /app/eval/outputs/docker/ZaloLegalQA/metrics-extraction-anchors.json
```

Hoặc chạy toàn bộ chuỗi trên trong một phiên `tmux` bằng một lệnh Make:

```bash
make zalo-transform-eval-tmux
```

Lệnh này chạy nền, tự build image, chạy transform → hai index → eval và lưu log
tại `eval/outputs/docker/ZaloLegalQA/pipeline.log`. Phiên chạy giữ lại sau khi
hoàn tất; xem tiến trình/kết quả bằng:

```bash
make zalo-transform-eval-attach
```

Metrics cuối cùng nằm ở
`eval/outputs/docker/ZaloLegalQA/metrics-extraction-anchors.json`. Nếu chạy
dở dang hoặc muốn ghi đè artifact cũ, dùng `FORCE=1 make zalo-transform-eval-tmux`.

Production phải truyền tokenizer đúng encoder bằng `--tokenizer-model`; fallback whitespace chỉ dành cho offline smoke test, không dùng để tuyên bố giới hạn 512 của encoder thật.

Với OpenAI embeddings, dùng `--tokenizer-backend tiktoken`; tokenizer này đếm đúng encoding của `--tokenizer-model`.

Embed từng arm bằng một encoder cố định:

```bash
PYTHONPATH=src python -m vietraglab.cli transform-index \
  --run-dir eval/outputs/corpus-transformations/ALQAC/smoke \
  --arm extraction --model <fixed-embedding-model> \
  --output-dir eval/outputs/corpus-transformations/ALQAC/smoke/index-extraction
```

Tạo index `anchors` tương tự. Retrieval cả hai nhánh và trả raw evidence:

```bash
PYTHONPATH=src python -m vietraglab.cli transform-rag \
  --extraction-index .../index-extraction \
  --anchor-index .../index-anchors \
  --query-file queries.txt --candidate-k 10
```

Đánh giá trên benchmark chỉ đọc question/qrels ở bước evaluation:

```bash
PYTHONPATH=src python -m vietraglab.cli transform-eval \
  --dataset ZaloLegalQA \
  --csv eval/datasets/ZaloLegalQA/dataset.csv \
  --qrels eval/datasets/ZaloLegalQA/all.jsonl \
  --qrels-qid-col query-id --qrels-docid-col corpus-id --qrels-rel-col score \
  --extraction-index .../index-extraction \
  --anchor-index .../index-anchors \
  --dense-backend openai --candidate-k 100 \
  --output eval/outputs/corpus-transformations/ZaloLegalQA/metrics.json
```

Mặc định output được version theo source fingerprint và transformation version dưới `eval/outputs/corpus-transformations/<dataset>/...`. Checkpoint mặc định nằm tại `.cache/vietraglab/transformations/checkpoints/...`, ngoài artifact output. Writer vẫn cho phép checkpoint/cache transient đặt cạnh output trong lúc chạy, nhưng một artifact đã có `manifest.json` hoặc file artifact khác luôn cần `--force`. Cache chỉ nhận response sau parse, schema, source ID và provenance validation; checkpoint chỉ `succeeded` sau canonical merge. Response validation fail được yêu cầu sửa lại tối đa một lần (`--max-validation-retries`); response bị loại được lưu audit-only dưới `cache/rejected/` với `cacheable: false`, không bao giờ được resume như cache. Mặc định pipeline dừng sau 20 source fail liên tiếp (`--max-consecutive-failures`) để bảo vệ chi phí API. Progress được in cả cho source thất bại.

## Realtime workers và OpenAI Batch API

Chế độ realtime có thể xử lý nhiều source độc lập đồng thời. Số worker chỉ thay
đổi wall-clock time, không thay đổi nội dung request hoặc số token cơ sở:

```bash
python -m vietraglab.cli transform ... \
  --llm-mode realtime --workers 4
```

Runner chỉ giữ tối đa `workers` source đang chạy, giữ thứ tự artifact theo source
catalog, ghi SQLite checkpoint ở main thread và dùng usage counters riêng theo
thread. Cache key không chứa `workers` hoặc `llm-mode`, vì vậy response đã
validation pass được dùng chung giữa realtime và Batch.

Với workload offline, dùng Batch API:

```bash
python -m vietraglab.cli transform ... \
  --llm-mode batch --workers 4 \
  --batch-poll-seconds 60 \
  --batch-state /app/eval/outputs/docker/ZaloLegalQA/cache/batch-state.json
```

Mỗi source window là một dòng JSONL `/v1/responses` với `custom_id` duy nhất.
Output được ghép bằng `custom_id`, không dựa vào thứ tự dòng. `batch-state.json`
lưu batch ID trước khi bắt đầu polling: nếu terminal/tmux bị dừng, chạy lại đúng
lệnh sẽ retrieve batch cũ thay vì submit trùng. Response chỉ vào cache sau schema,
offset, provenance và factual validation. Response sai được quarantine rồi gom vào
một correction batch có giới hạn. Batch API failure ở cấp request cũng được retry
có giới hạn; batch terminal `failed`/`expired`/`cancelled` được lưu vào
`failed_batches`. Khi resume một batch terminal, runner tự submit batch thay thế.

OpenAI Batch có completion window `24h`. Trong batch mode, `--workers 4` chia
mỗi lượt thành tối đa bốn JSONL shard cân bằng và submit/poll chúng đồng thời.
Mỗi request chỉ nằm trong đúng một shard nên không nhân token cơ sở; file state
chung được khóa khi cập nhật để cả bốn batch đều resume an toàn. Việc chia shard
có thể giảm wall-clock time nhưng OpenAI vẫn quản lý lịch xử lý và chỉ cam kết
trong cửa sổ 24 giờ.

Hai lệnh tmux production:

```bash
# Nhanh trong ngày, mặc định 4 workers
make zalo-transform-eval-tmux

# Rẻ hơn, 4 Batch API shard bất đồng bộ (vẫn có cửa sổ tối đa 24 giờ)
make zalo-transform-eval-batch-tmux
make zalo-transform-eval-batch-attach
```

Có thể chỉnh realtime worker hoặc số Batch shard bằng `ZALO_WORKERS=2` hay
`ZALO_WORKERS=8`. Không chạy realtime và Batch đồng thời trên cùng corpus/cache;
chọn một chế độ cho một full run.

Production target dùng `ZALO_MAX_VALIDATION_RETRIES=2`: nếu một run cũ đã dừng
sau correction đầu tiên, chạy lại cùng target sẽ giữ response hợp lệ trong cache,
dựng lại correction request từ `cache/rejected/` và chỉ submit các window còn lỗi.
Có thể ghi đè biến này khi cần audit nghiêm ngặt hơn; không dùng `FORCE=1` cho
resume.

Khi corpus đã đi qua `prepare`, dùng `transform --prepared-dataset <dataset.json.gz>` thay cho CSV thô để tái sử dụng đúng deduplication và `doc_ids` của `RetrievalDataset`. Đây là bắt buộc cho paired QA/corpus datasets; ZaloLegalQA giữ `doc_id`. Quy tắc native ID cho các dataset ngoài phạm vi được ghi trong [archive](archive-datasets.md). Transformation request chỉ chứa `source_id`, source text và metadata allowlist, không chứa trường QA/qrels.

Index manifest lưu source/transform fingerprint, embedding model/backend/dimension, embedding contract, embedding/LLM tokenizer + revision, LLM context limit, embedding limit/prefix, query prefix, normalization và serialization version. Cùng một serialization artifact có thể được index bởi nhiều embedding model; mỗi model vẫn áp dụng và lưu contract/prefix/giới hạn riêng. Fusion từ chối extraction và anchor không cùng vector space, hoặc các model branch không cùng source/serialization contract. Mặc định fusion extraction/anchor là 0.5/0.5. Mỗi parent result chỉ trả argmax record/evidence thực sự tạo score cho query, không trả mọi evidence cùng parent.

Với encoder E5, CLI tự lưu và áp dụng `passage: ` cho document/extraction/anchor và `query: ` khi truy vấn (có thể ghi đè rõ bằng `--embedding-prefix`/`--query-prefix`). OpenAI embeddings không tự nhận E5 prefix.

## Offline verification

```bash
PYTHONPATH=/tmp/vietraglab-audit-deps:src python -m unittest discover -s tests/unit -q
```

Các test transformation kiểm tra ranh giới 511/512/513 token với context/special tokens, bảo toàn facts khi chia, provenance/hash/offset, anchor record độc lập, cache/resume, parent aggregation khi score âm, qrels/parent ID bất biến và end-to-end retrieval bằng mock index.

Paid smoke chỉ chứng minh contract của transformation, không tự chứng minh gain
retrieval. Xem danh mục báo cáo để tìm snapshot theo
ngày; phân loại từng run theo [protocol](evaluation-pipeline.md) và artifact thực tế.

## Zalo transformed multi-vector và Cohere

Khi `eval/outputs/docker/ZaloLegalQA/transform` và hai OpenAI index hiện có đã
hoàn tất, chạy toàn bộ phần còn lại trong `tmux`:

```bash
make zalo-transform-multi-cohere-tmux
make zalo-transform-multi-cohere-attach
```

Target này không gọi lại LLM transformation và không dựng lại OpenAI index. Nó
dựng extraction + anchor index cho E5, `AITeamVN/Vietnamese_Embedding_v2` và
`jinaai/jina-embeddings-v3`, sau đó tạo đúng hai retrieval artifact:

- `aiteamvn-jina-multi-dense`: AITeamVN + Jina, trọng số `0.5/0.5`.
- `all-models-multi-dense`: E5 + OpenAI + AITeamVN + Jina, mỗi model `0.25`.

Cohere chỉ rerank hai artifact này. Output nằm dưới
`eval/outputs/docker/ZaloLegalQA/transformed-multi/`; log đầy đủ nằm ở
`transformed-multi/pipeline-cohere.log`. Mặc định chạy embedding local trên CPU
với batch 8; có thể giảm bằng `ZALO_LOCAL_EMBED_BATCH_SIZE=4`. Nếu bị ngắt ở bước
index/retrieval, chạy lại pipeline với `FORCE=1` để dùng embedding cache. Nếu đã
tới Cohere, resume checkpoint mà không viết lại source artifact bằng
`make zalo-transform-multi-rerank-only FORCE=1`. Việc index toàn bộ corpus bằng
Jina trên CPU có thể kéo dài nhiều giờ, nên target `tmux` là lựa chọn mặc định.
