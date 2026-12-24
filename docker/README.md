# Docker + Make

Image dùng Python 3.11 và môi trường khóa bởi `uv.lock`. Dockerfile lấy `uv`
0.12.12, cài Torch CPU bằng `uv pip` từ wheel cache Linux rồi đồng bộ phần còn
lại bằng `uv sync --frozen`. Torch được khóa từ CPU index trong
`pyproject.toml`; image không có CUDA. Cache chỉ bind trong build step và không
nằm trong image cuối.

## Chạy nhanh

```powershell
make build
make test
make smoke
make pipeline FORMULA_MODE=reformulated RERANK_MODE=none
```

- `build`: tạo image `vietraglab:cpu`.
- `test`: import toàn bộ integration dependency và chạy test trong image.
- `smoke`: dùng Elasticsearch thật để kiểm tra create/reuse index, từ chối
  corpus sai, BM25, metric và artifact; không tải model hoặc gọi API.
- `pipeline`: prepare, hai index, query formula, đủ 7 retrieval, rerank tùy chọn,
  verify và summary. Lần đầu sẽ tải E5.

## Mount và dữ liệu

| Host | Container | Chế độ |
|---|---|---|
| `eval/datasets/` | `/app/eval/datasets` | read-only |
| `eval/configs/` | `/app/eval/configs` | read-only |
| `eval/outputs/` | `/app/eval/outputs` | writable |
| `secrets/` | `/app/secrets` | read-only |

`.env`, secrets, dataset và output không đi vào build context. Hugging Face cache
và Elasticsearch data dùng named volumes; `make down` giữ lại cả hai.

Elasticsearch chạy local, tắt auth, bind host tại `127.0.0.1:19200`; app gọi
`http://elasticsearch:9200`. Cấu hình này dùng cho benchmark trên máy cá nhân,
không dùng để public service ra Internet.

## Lệnh vận hành

```powershell
make up
make status
make logs
make config
make down
```

`make config` chỉ validate Compose và không in giá trị từ `.env`. Nếu registry
Elastic chậm, đặt dòng sau trong `.env` rồi chạy `make up` lại:

```dotenv
ELASTICSEARCH_IMAGE=docker.io/library/elasticsearch:8.19.21
```

## API keys

OpenAI key nằm trong `.env`:

```dotenv
OPENAI_API_KEY=...
```

Cohere keys nằm trong `secrets/cohere.txt`, mỗi dòng chỉ có một key. Compose
nạp `.env` vào environment và mount `secrets/` read-only; không dùng build args
cho credentials.

## Eval bằng Make

```powershell
make pipeline FORMULA_MODE=reformulated RERANK_MODE=none
make pipeline-rerank FORMULA_MODE=reformulated RERANK_MODE=cohere
make pipeline-rerank FORMULA_MODE=reformulated RERANK_MODE=all
make benchmark MULTI_CONFIG=eval/configs/benchmark.multi-vector.example.json
```

Các override chính: `DATASET`, `CSV`, `EXPERIMENT`, `MAX_QUERIES`, `MODEL`,
`BACKEND`, `FORMULA_MODE`, `RERANK_MODE`, `CANDIDATE_K`, `KS`, `ALPHA` và
`FORCE=1`. Xem protocol chuẩn tại
[`docs/evaluation-pipeline.md`](../docs/evaluation-pipeline.md).

## Docker Desktop lỗi socket trên Windows

Lỗi `initializing Inference manager ... dockerInference` hoặc `initializing
Secrets Engine ... engine.sock` xảy ra trước Compose. Trên máy này Docker đã
chạy lại sau khi dừng đúng tiến trình Docker bị treo và đổi tên hai thư mục
runtime chứa socket cũ để Desktop tạo lại:

```text
%LOCALAPPDATA%\Docker\run
%LOCALAPPDATA%\docker-secrets-engine
```

Các bản `*-stale-*` được giữ lại; không factory reset, không xóa image, volume
hay WSL disk. Không áp dụng máy khác trước khi kiểm tra nội dung hai thư mục.

Repo có lệnh Windows thực hiện đúng quy trình có giới hạn đường dẫn này:

```powershell
make docker-repair
```

Script chỉ dừng executable nằm dưới `C:\Program Files\Docker`, chỉ backup runtime
directory khi thấy đúng socket `dockerInference` hoặc `engine.sock`, kiểm tra
parent không phải reparse point, rồi mở Desktop lại. Nó không xóa bản backup.

Tham khảo: [Docker Compose services](https://docs.docker.com/reference/compose-file/services/),
[Elasticsearch Docker 8.19](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/docker.html),
[Docker Desktop issue #448](https://github.com/docker/desktop-feedback/issues/448).
