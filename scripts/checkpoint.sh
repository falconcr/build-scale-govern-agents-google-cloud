#!/usr/bin/env bash
# Jump to the finished code of any step.
#
#   ./scripts/checkpoint.sh 04          # show what changes, then apply step 04
#   ./scripts/checkpoint.sh 04 --diff   # only show what changes
#
# Use it if you fall behind, if something breaks, or to skip ahead.
set -euo pipefail

cd "$(dirname "$0")/.."

STEP="${1:-}"
DIR=$(ls -d steps/"${STEP}"-* 2>/dev/null | head -1 || true)
if [[ -z "${STEP}" || -z "${DIR}" ]]; then
  echo "Usage: $0 <step> [--diff]   e.g. $0 04"
  echo "Available steps:"; ls steps
  exit 1
fi

FILES=(agent.py tools.py guardrails.py)

echo "=== Changes to reach ${DIR} ==="
for f in "${FILES[@]}"; do
  diff -u --color=auto "app/${f}" "${DIR}/app/${f}" \
    --label "app/${f} (yours)" --label "app/${f} (${DIR})" 2>/dev/null || true
done

[[ "${2:-}" == "--diff" ]] && exit 0

for f in "${FILES[@]}"; do
  if [[ -f "${DIR}/app/${f}" ]]; then
    cp "${DIR}/app/${f}" "app/${f}"
  else
    rm -f "app/${f}"
  fi
done
echo
echo "✅ app/ now matches ${DIR}. Restart the web UI: ./scripts/web.sh"
