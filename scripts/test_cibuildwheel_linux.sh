#!/bin/bash
# Test cibuildwheel Linux build locally.
# Requires Docker to be installed and running.
#
# Usage:
#   ./scripts/test_cibuildwheel_linux.sh [IDENTIFIER]
#
# Examples:
#   ./scripts/test_cibuildwheel_linux.sh                    # build cp313-manylinux_x86_64
#   ./scripts/test_cibuildwheel_linux.sh cp312-manylinux_x86_64
set -euo pipefail

cd "$(dirname "$0")/.."

IDENTIFIER="${1:-cp313-manylinux_x86_64}"

# Clean any previously built binaries so the container builds from scratch
rm -rf upstream/Binaries upstream/_build src/mystran/_data/bin/mystran

echo "=== Testing cibuildwheel for $IDENTIFIER ==="
echo "=== Docker must be running ==="

python -m cibuildwheel \
    --config-file pyproject.toml \
    --output-dir wheelhouse \
    --only "$IDENTIFIER" \
    .

echo ""
echo "=== Built wheels ==="
ls -la wheelhouse/*.whl 2>/dev/null || echo "No wheels found!"

echo ""
echo "=== Wheel contents ==="
for whl in wheelhouse/*.whl; do
    echo "--- $whl ---"
    python -m zipfile -l "$whl" | grep -E '(mystran|WHEEL|RECORD)'
done
