#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

if ! command -v python >/dev/null 2>&1 ||
    [ "${CONDA_DEFAULT_ENV:-}" != "crossword-studio" ]; then
    printf '[FAIL] Crossword Studio environment is not active.\n'
    printf 'Run: conda activate crossword-studio\n'
    exit 1
fi

run_check() {
    local name="$1"
    shift
    local output
    local status

    if output=$("$@" 2>&1); then
        printf '[PASS] %s\n' "$name"
    else
        status=$?
        printf '[FAIL] %s (exit %s)\n' "$name" "$status"
        printf '%s\n' "$output"
        exit "$status"
    fi
}

run_check "Linting" python -m ruff check backend
run_check "Formatting" python -m ruff format --check backend
run_check "Type checking" python -m mypy

if output=$(python -m pytest \
    -q \
    --cov=app \
    --cov-report=term \
    --color=no 2>&1); then

    printf '[PASS] Unit tests\n'
    printf '%s\n' "$output" | tail -n 1

    printf '%s\n' "$output" | awk '
        $1 == "TOTAL" {
            printf "Coverage: %s (%s statements, %s missed)\n",
                $4, $2, $3
        }
    '
else
    status=$?
    printf '[FAIL] Unit tests (exit %s)\n' "$status"
    printf '%s\n' "$output"
    exit "$status"
fi

run_check "Frontend type checking" npm --prefix frontend run typecheck
run_check "Frontend unit tests" npm --prefix frontend test
run_check "Frontend production build" npm --prefix frontend run build
run_check "Frontend security audit" npm --prefix frontend audit
printf '[PASS] All checks passed\n'
