#!/bin/sh
# Tải mười tệp nguồn từ kho công khai ViRE, đúng commit khóa luận sử dụng.
set -e
cd "$(dirname "$0")"
C=dfd092cf
[ -d nguon/.git ] || git clone --filter=blob:none --no-checkout https://github.com/longstnguyen/ViRE.git nguon
git -C nguon checkout -q "$C"
echo "Đã có dữ liệu nguồn tại nguon/data (commit $C)"
