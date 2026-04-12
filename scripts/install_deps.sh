#!/usr/bin/env bash
# Install Python dependencies from this repo with sane timeouts and cache location.
#
# Why this exists:
# - Cursor/agent terminals often set PIP_CACHE_DIR to a sandbox temp (cursor-sandbox-cache).
#   Pip then resumes partial downloads there; on slow networks that can loop with timeouts.
# - pip's default per-read timeout is low; large wheels (pypdfium2, PyMuPDF) need more time.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VENV="${VENV:-$ROOT/.venv}"
PIP_BIN="${PIP_BIN:-$VENV/bin/pip}"

if [[ ! -x "$PIP_BIN" ]]; then
  echo "Expected venv pip at: $PIP_BIN" >&2
  echo "Create it first: python3 -m venv .venv" >&2
  exit 1
fi

# Prefer a stable on-disk cache under the repo (not the sandbox temp).
if [[ -n "${PIP_CACHE_DIR:-}" ]] && [[ "$PIP_CACHE_DIR" == *cursor-sandbox-cache* ]]; then
  unset PIP_CACHE_DIR
fi
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-$ROOT/.pip-cache}"
mkdir -p "$PIP_CACHE_DIR"

export PIP_CONFIG_FILE="${PIP_CONFIG_FILE:-$ROOT/pip.conf}"

exec "$PIP_BIN" install \
  --trusted-host pypi.org \
  --trusted-host files.pythonhosted.org \
  --trusted-host pypi.pythonhosted.org \
  -r "$ROOT/requirements.txt" \
  "$@"
