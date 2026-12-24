#!/bin/sh
# Download the ten source files from the public ViRE repository at the commit used in the thesis.
set -e
cd "$(dirname "$0")"
COMMIT=dfd092cf
[ -d source_data/.git ] || git clone --filter=blob:none --no-checkout https://github.com/longstnguyen/ViRE.git source_data
git -C source_data checkout -q "$COMMIT"
echo "Source data is available in source_data/data (commit $COMMIT)"
