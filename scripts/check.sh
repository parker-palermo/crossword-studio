#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== Linting ==="
python -m ruff check backend

echo ""
echo "=== Formatting ==="
python -m ruff format --check backend

echo ""
echo "=== Static Type Checking ==="
python -m mypy

echo ""
echo "=== Unit Tests ==="
python -m pytest \
    --cov=app \
    --cov-report=term-missing \
    -v

echo ""
echo "=== All checks passed ==="
