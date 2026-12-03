#!/usr/bin/env bash
# Start the ADK web UI on port 8000, connected to Memory Bank if MEMORY_BANK is set.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -f .env ]]; then
  set -a; source .env; set +a
fi

ARGS=(--port 8000 --allow_origins="*")
if [[ -n "${MEMORY_BANK:-}" ]]; then
  ARGS+=(--memory_service_uri="agentengine://${MEMORY_BANK}")
fi

exec uv run adk web "${ARGS[@]}" app
