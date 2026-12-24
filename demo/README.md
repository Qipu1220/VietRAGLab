# Chương trình minh họa so sánh truy xuất tiếng Việt

Ba chức năng theo đề cương: nhập truy vấn (F1), xem danh sách đã xếp hạng (F2), so sánh hai phương pháp (F3).

| Phương pháp | Nguồn kết quả | Truy vấn dùng được |
|---|---|---|
| BM25, E5, E5+BM25 | tính trực tiếp | bất kỳ |
| E5+BM25 với R+E (văn bản gốc và đoạn trích) | tính trực tiếp trên đoạn trích đã sinh ở đợt chính | bất kỳ |
| E5+BM25 với R+C (văn bản gốc và đoạn cắt) | tính trực tiếp trên đoạn cắt do `bo_sung_rc.py` tạo | bất kỳ |
| E5+BM25+Q, cấu hình đề xuất Q+R+E+A+M | bảng xếp hạng đã lưu | 9041 truy vấn của mẫu đánh giá |

Hai cấu hình cuối cần Qwen3-4B và dịch vụ véc-tơ của OpenAI nên chưa chạy trực tiếp được với truy vấn mới.

## Chạy

Cần [uv](https://docs.astral.sh/uv/), git, mạng và khoảng 4 GB đĩa cho lần đầu. Không cần khóa API.

```sh
uv sync                               # cài thư viện theo uv.lock
sh tai_nguon.sh                       # tải dữ liệu ViRE, commit dfd092cf
uv run python lap_chi_muc.py          # mã hóa mười kho bằng E5, ghi cache/*.npz
uv run python tao_doan_cat.py         # tạo đoạn cắt cho R+C, ghi cache/chia_doan/
uv run python may_chu.py              # mở http://127.0.0.1:8017
uv run python kiem_tra.py --nhanh     # kiểm thử chức năng, dưới một phút
uv run python kiem_tra.py             # thêm đối chiếu 9041 truy vấn qua API và đo thời gian
```

Có thể thử trước với một bộ nhỏ: `lap_chi_muc.py EduCoQA` và `tao_doan_cat.py EduCoQA`. Riêng `kiem_tra.py` cần đủ mười bộ. Trên Apple M4, mã hóa đoạn cắt của VlogQA mất khoảng 21 phút, các bộ khác dưới 4 phút mỗi bộ.

**R+E cần `cache/doan_trich/`**, không có trong kho vì đoạn trích dẫn xuất từ dữ liệu của bên thứ ba. Thiếu thư mục này, phương pháp R+E báo chưa có dữ liệu và `kiem_tra.py` bỏ qua các phép thử của nó. Muốn có đủ phải sinh lại đoạn trích bằng `viet-rag`, có tính phí.

`xep_hang/*.json.gz` chứa mã truy vấn, số dòng trong tệp ViRE, nhãn và 100 mã tài liệu đầu của sáu cấu hình trong đợt chính, không kèm văn bản. Vì vậy hai cấu hình đã lưu chỉ hiện thứ hạng, không hiện nội dung truy vấn sau viết lại.

## Kịch bản trình diễn

1. Bộ CSConDa, nhập `1595` ở ô truy vấn mẫu, so E5+BM25 với R+E (cần `cache/doan_trich/`). Tài liệu đúng từ hạng 9 lên hạng 1, cả hai cột tính trực tiếp. Dòng "Đoạn trích khớp nhất" cho biết đoạn trích nào của tài liệu gần truy vấn nhất.
2. Đổi phương pháp B sang cấu hình đề xuất. Tài liệu đúng cũng ở hạng 1, đọc từ bảng đã lưu.
3. Nhập một câu hỏi tự nghĩ ra và so sánh BM25 với R+C.
4. Bộ ViRHE4QA, mẫu `818`, so E5+BM25 với E5+BM25+Q. Viết lại truy vấn đưa tài liệu đúng từ hạng 1 xuống hạng 40, là trường hợp phương pháp gây hại.

## Tệp

| Tệp | Vai trò |
|---|---|
| `loi.py` | Dựng kho q1000, tách từ, gom điểm đoạn trích, chuẩn hóa và kết hợp điểm |
| `bm25.py` | BM25 chính xác, IDF `ln(1 + (N-n+0.5)/(n+0.5))` |
| `lap_chi_muc.py` | Mã hóa bằng `intfloat/multilingual-e5-large`, đã ghim phiên bản |
| `may_chu.py`, `static/index.html` | Máy chủ API và giao diện |
| `tao_doan_cat.py` | Cắt văn bản gốc thành đoạn ngắn và mã hóa, dùng cho R+C |
| `xuat_xep_hang.py` | Tạo `xep_hang/` từ bản xuất đầy đủ |
| `kiem_tra.py` | Kiểm thử qua API, sinh `ket_qua_kiem_tra.json` |

Khi chọn truy vấn mẫu, giao diện gửi kèm mã truy vấn. Có 40 nhóm truy vấn trùng nội dung nhưng khác nhãn; nếu nhập tay một nội dung như vậy, chương trình yêu cầu chọn mã.

Dữ liệu CSConDa và EduCoQA theo giấy phép CC BY-NC 4.0. Máy chủ chỉ mở trên 127.0.0.1.
Mã trong thư mục này được viết với sự hỗ trợ của Claude Code.

## Thực nghiệm bổ sung

`GIAO_THUC_BO_SUNG.md` ghi thiết kế trước khi chạy. Các chương trình dưới đây cần `cache/doan_trich/`; `bo_sung.py` và `bo_sung_rc.py` còn cần bản xuất đầy đủ của từng lượt chạy (biến `VIETRAGLAB_EXPORT`). Kho kèm sẵn kết quả của chúng.

| Chương trình | Kết quả |
|---|---|
| `bo_sung.py`: so R+C với R+E, truy vấn chưa quan sát | `ket_qua_bo_sung.json` |
| `bo_sung_rc.py`: truy vấn bỏ dấu, thời gian và dung lượng | `ket_qua_rc.json` |
| `phan_tich_cat.py`: tách theo giới hạn 512 token của E5 | `ket_qua_cat.json` |
| `phan_tich_ngon_ngu.py`: đếm gần đúng đoạn trích tiếng Anh | `ket_qua_ngon_ngu.json` |

Trong hai tệp đầu, trường `q` là mã băm của câu hỏi đã chuẩn hóa. `python3 -I ../analysis/gen_bosung.py` sinh lại các bảng từ hai tệp này.
