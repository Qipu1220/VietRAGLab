# Giao thức hai thực nghiệm bổ sung

Ghi ngày 24/12/2026, trước khi chạy. Mọi tham số được cố định tại đây; mỗi phép chỉ chạy để lấy kết quả một lần và báo cáo cho mọi bộ đủ điều kiện, kể cả khi bất lợi.

Thành phần chung: kho, mã hóa E5 (phiên bản đã ghim), BM25, chuẩn hóa min-max, trọng số 0.7/0.3 và cách hợp nhất hai biểu diễn như `loi.py`. Độ đo chính MRR@10. Chênh lệch theo cặp truy vấn, bootstrap theo cụm 10 000 lượt (seed 42, hàm của `gen_extra.py`), hiệu chỉnh Holm trong từng họ (một họ = một phép so sánh trên các bộ).

## A. Đối chứng chia đoạn (C)
- Câu hỏi: lợi ích của R+E đến từ nội dung sinh hay từ đơn vị ngắn?
- C: cắt văn bản gốc của mỗi tài liệu theo câu, gộp các câu liên tiếp đến khi đạt độ dài trung bình (đơn vị khoảng trắng) của các đoạn trích thuộc chính tài liệu đó; tài liệu không có đoạn trích dùng trung bình của bộ. Câu dài hơn hai lần đích thì cắt cứng theo đích. Các đoạn phủ toàn bộ văn bản, không chồng lấn.
- So trên các truy vấn của đợt chính: R+C với R (E5+BM25), và R+E với R+C.

## B. Truy vấn chưa quan sát
- Truy vấn: các dòng của tệp nguồn có ngữ cảnh (sau cắt 8192 token và chuẩn hóa) nằm trong kho đã lập chỉ mục, câu hỏi không trùng (sau chuẩn hóa, gộp hoa thường) câu nào trong mẫu đợt chính; loại câu hỏi trùng nhau; nhiều hơn 1000 thì lấy ngẫu nhiên 1000 (seed 42).
- Bộ có từ 100 truy vấn trở lên mới được tính.
- So R+E với E5+BM25 (phép khẳng định), và R+E với R+C (phép phụ).
- Giới hạn biết trước: kho giữ nguyên, nên chỉ truy vấn là mới; cấu hình đề xuất không chạy được vì cần dịch vụ OpenAI và Qwen.

## C. Chia đoạn với truy vấn không dấu, và chi phí của R+C
Ghi ngày 24/12/2026, sau khi đã có kết quả A và B, trước khi chạy phần này.
- Câu hỏi: R+C có bền hơn R+E khi truy vấn mất dấu không, và tốn bao nhiêu thời gian, dung lượng?
- Truy vấn: bản bỏ dấu đã lưu của đợt chính (trường `input` của lượt `unacc / <bộ> / p1-e5-bm25`), cả mười bộ. Kho, đoạn C, đoạn trích E và cách hợp nhất như phần A.
- So R+C với R, và R+E với R+C; thống kê như phần A, mỗi phép một họ mười bộ. R và R+E tính lại phải khớp số đã lưu ở Bảng truy vấn không dấu trong 0.1 điểm; lệch hơn thì báo cáo.
- Chi phí: thời gian mã hóa đoạn C khi lập chỉ mục; dung lượng véc-tơ float32; thời gian mỗi truy vấn (mã hóa truy vấn, tính điểm, hợp nhất, xếp hạng) của R, R+C, R+E, tuần tự trên 100 truy vấn đầu có dấu của mỗi bộ sau 10 truy vấn khởi động, báo cáo trung vị.
