# ADR 0001: Tách source code và evaluation workspace

- Trạng thái: Accepted
- Ngày: 2026-09-10

## Bối cảnh

Runner, benchmark config, dataset và output trước đây nằm ở nhiều thư mục root.
Điều này làm đường dẫn Docker/Make khó theo dõi và dễ nhầm code runtime với dữ
liệu thí nghiệm.

## Quyết định

Toàn bộ logic có thể import và CLI nằm trong `src/vietraglab`. Tài sản dành riêng
cho thí nghiệm nằm trong `eval`: dataset, config, runner và output. Test package
vẫn ở `tests`; tài liệu ở `docs`; secrets giữ riêng tại root và không commit.

Dependency được quản lý bằng `pyproject.toml` + `uv.lock`. Local dùng `uv sync`
và `uv run`; Docker dùng `uv sync --frozen` trên cùng lockfile.

## Hệ quả

- Có một nơi duy nhất để tìm code chạy chính và một nơi duy nhất để tìm eval.
- Dataset không được đóng vào Docker image; Compose mount read-only.
- Output eval được mount writable và bị Git bỏ qua.
- Mọi lệnh cũ dùng `data/`, `scripts/`, `configs/` hoặc `outputs/` phải đổi sang
  đường dẫn dưới `eval/`.

