#!/usr/bin/env python3
"""Download pinned public Qwen weights and run a small local query-only smoke."""

import argparse
import json
import os
import threading
from pathlib import Path

from vietraglab.evaluation.campaign_progress import ProcessLog, WriterLock, atomic_json
from vietraglab.query_formula.qwen import QwenQueryReformulator, contract


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text())
    with WriterLock(args.output), ProcessLog(args.output, query_rewriter_contract=contract(config)) as process:
        stop = threading.Event()
        def heartbeat():
            while not stop.wait(5):
                process.update()
        thread = threading.Thread(target=heartbeat, daemon=True)
        thread.start()
        try:
            process.update(stage="cached-model-validation" if args.local_files_only else "public-model-download", model_bytes=8044982000)
            from huggingface_hub import snapshot_download
            path = snapshot_download(config["model"], revision=config["revision"], token=False,
                cache_dir=os.environ["HF_HUB_CACHE"], max_workers=2,
                local_files_only=args.local_files_only,
                allow_patterns=["*.json", "*.safetensors", "*.jinja", "tokenizer*", "vocab*", "merges*"])
            process.update(stage="local-query-smoke", model_path=path)
            rewriter = QwenQueryReformulator(config)
            queries = ["cho mk hoi hoc phi UIT 2025 bn v?", "sv ko co bhyt thi dc dang ky k?",
                       "Không đăng ký trước ngày 15/08/2025 thì có được hoàn phí không?",
                       "Trên điện thoại xuất hiện 1 công ty không phải của mình tạo, còn trên PC thì không có.",
                       "mình muốn tham khảo gói vĩnh viên lớn. và khúc mắc chút là shopee đang cấm liên kết tài khoản shopee với các ứng dụng thứ 3 không chính thức để gửi tin nhắn. xài bên mình để liên kết với shopee hiện tại có ok k.",
                       "Mình đăng ký 1th và muốn thêm 2 tài khoản, phí là 990k hay 1990k?",
                       "Nhấn Ctrl+F5 không được, ngày 12/8 vẫn báo hết hạn 12/7.",
                       "Từ 21h đến 7 giờ 29 phút, còn pin 8%, có đúng không?"]
            samples = []
            for number, query in enumerate(queries, 1):
                sample = rewriter.reformulate(query)
                samples.append({"original_query": query, **sample})
                process.update(completed=number, total=len(queries))
                atomic_json(args.output / "smoke.json", {"contract": rewriter.contract, "samples": samples,
                    "scope": "eight synthetic/dataset-query schema, cardinal, ordinal, unit, date and identifier smoke cases; not benchmark quality or retrieval performance"})
            process.update(status="SUCCEEDED", stage="model-and-query-smoke-ready")
            process.event("query-model-ready", samples=len(samples))
            return 0
        except Exception as exc:
            if hasattr(exc, "evidence"):
                atomic_json(args.output / "failed-query.json", {"query": query,
                    "contract": contract(config), "error": str(exc), "evidence": exc.evidence, "cacheable": False})
            process.update(status="BLOCKED", error=f"{type(exc).__name__}: {exc}")
            process.event("query-model-blocked", error=str(exc))
            return 1
        finally:
            stop.set()
            thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--local-files-only", action="store_true")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
