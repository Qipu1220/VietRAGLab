# VietRAGLab

Mã nguồn thực nghiệm và chương trình minh họa của khóa luận tốt nghiệp *"Nghiên cứu các phương pháp để nâng cao hiệu suất cho hệ thống truy vấn thông tin tiếng Việt"*, Trường Đại học Công nghệ Thông tin, ĐHQG-HCM.

*Source code and demo for a bachelor's thesis on Vietnamese information retrieval: query rewriting, document representations, multi-encoder fusion with BM25, and reranking, evaluated on ten Vietnamese datasets.*

## Kết quả chính

MRR@10 (%) trên 9041 truy vấn. Q: truy vấn viết lại, R: văn bản gốc, E: đoạn trích do LLM sinh, A: câu hỏi neo, M: bốn bộ mã hóa.

| Bộ dữ liệu | E5+BM25 | E5+BM25 với R+E | Đề xuất Q+R+E+A+M |
|---|---:|---:|---:|
| CSConDa | 41.96 | 42.87 | 49.71 |
| EduCoQA | 35.02 | 35.19 | 33.39 |
| VlogQA | 43.14 | 47.99 | 46.56 |
| ViRe4MRC | 18.46 | 20.47 | 21.41 |
| ViRHE4QA | 79.27 | 83.72 | 83.45 |
| ALQAC | 95.85 | 96.52 | 97.25 |
| ZaloLegalQA | 90.72 | 91.50 | 91.67 |
| ViNewsQA | 75.17 | 80.38 | 83.34 |
| ViMedAQA | 89.08 | 89.20 | 88.71 |
| UIT-ViQuAD | 93.66 | 95.00 | 94.88 |

Cấu hình đề xuất được chọn sau khi đã xem điểm trên chính mẫu này, nên đây là kết quả hậu nghiệm. Số liệu của mọi cấu hình nằm ở [`results/retrieval_metrics.csv`](results/retrieval_metrics.csv).

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `src/vietraglab/` | Thư viện và lệnh `viet-rag`: chuẩn bị dữ liệu, sinh biểu diễn, lập chỉ mục, viết lại truy vấn, truy xuất, xếp hạng lại |
| `corpus_transformations/` | Lời nhắc và lược đồ sinh đoạn trích, câu hỏi neo theo từng bộ dữ liệu |
| `eval/` | Cấu hình, kế hoạch và chương trình chạy các đợt thực nghiệm |
| `results/` | Năm độ đo của mọi cấu hình trên từng bộ (`orig`: có dấu, `unacc`: bỏ dấu, `restored`: khôi phục dấu tự động) |
| `analysis/` | Chương trình sinh bảng, kiểm định thống kê và phân tích lỗi của khóa luận |
| `demo/` | Chương trình minh họa so sánh các phương pháp truy xuất, xem [`demo/README.md`](demo/README.md) |
| `docs/`, `RUNBOOK.md` | Giao thức đánh giá, kiến trúc và hướng dẫn vận hành (tiếng Anh) |
| `tests/` | Kiểm thử của thư viện |

## Chạy chương trình minh họa

Cần [uv](https://docs.astral.sh/uv/), git và khoảng 4 GB đĩa. Không cần khóa API.

```sh
cd demo
uv sync
sh tai_nguon.sh                    # tải dữ liệu ViRE
uv run python lap_chi_muc.py       # mã hóa mười kho bằng E5
uv run python tao_doan_cat.py      # tạo đoạn cắt cho phương pháp R+C
uv run python may_chu.py           # mở http://127.0.0.1:8017
```

## Chạy thực nghiệm

```sh
uv sync --extra all --dev
uv pip install pyvi==0.1.1        # dùng cho thực nghiệm bỏ dấu
uv run --no-sync python -m unittest discover -s tests
cp .env.example .env               # điền khóa OpenAI, Cohere nếu dùng
uv run viet-rag --help
```

Chép dữ liệu ViRE vào `eval/datasets/` theo [`eval/datasets/README.md`](eval/datasets/README.md), rồi làm theo [`RUNBOOK.md`](RUNBOOK.md). Sinh đoạn trích và mã hóa bằng OpenAI, xếp hạng lại bằng Cohere là các bước **có tính phí**. Các tệp `*_background.sh` trong `eval/scripts/runners/` cần biến `VIETRAGLAB_ROOT` trỏ đến thư mục này.

Kiểm tra bảng của thực nghiệm chia đoạn từ kết quả có sẵn, không cần dữ liệu gốc:

```sh
python3 -I analysis/gen_bosung.py  # ghi analysis/Tables/
```

Các chương trình còn lại trong `analysis/` cần bản xuất đầy đủ của từng lượt chạy (khoảng 28 GB, không kèm trong kho); đặt đường dẫn qua biến `VIETRAGLAB_EXPORT`.

## Những gì không có trong kho

- Dữ liệu của mười bộ: tải từ [ViRE](https://github.com/longstnguyen/ViRE), commit `dfd092cf`, theo giấy phép của từng bộ. CSConDa và EduCoQA là CC BY-NC 4.0.
- Đoạn trích, câu hỏi neo và truy vấn viết lại do mô hình sinh, vì chúng dẫn xuất từ dữ liệu trên. Thiếu chúng, demo không chạy trực tiếp được R+E; các phương pháp khác vẫn chạy.
- Bảng xếp hạng đầy đủ của mọi lượt. `demo/xep_hang/` có 100 mã tài liệu đầu của sáu cấu hình, không kèm văn bản.

## Giấy phép

Mã nguồn theo giấy phép [MIT](LICENSE). Giấy phép này không áp dụng cho dữ liệu và mô hình của bên thứ ba. Một phần mã, gồm `demo/` và một số chương trình trong `analysis/`, được viết với sự hỗ trợ của Claude Code.
