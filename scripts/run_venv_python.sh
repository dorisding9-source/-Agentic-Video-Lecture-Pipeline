#!/usr/bin/env bash
# Run Python from the repo .venv so packages from requirements.txt (e.g. edge-tts) resolve.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="${ROOT}/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "No .venv found. Create it and install deps:" >&2
  echo "  python3 -m venv .venv" >&2
  echo "  ./scripts/install_deps.sh" >&2
  exit 1
fi
exec "$PY" "$@"
