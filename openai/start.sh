#!/bin/sh
# Starts the OpenAI-compatible server and the Web page:
#   sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu [--port P] [--no-web] [--max-concurrency K]
set -eu
DEMO_REPO=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
Q3_PYTHON=${Q3_PYTHON:-$DEMO_REPO/.venv/bin/python}
RUN_DIR=${Q3_RUN_DIR:-$DEMO_REPO/run}
if [ ! -x "$Q3_PYTHON" ]; then
  echo "Create the Demo environment first (see README: Install)." >&2
  exit 1
fi
cd "$DEMO_REPO"
exec "$Q3_PYTHON" "$DEMO_REPO/openai/serve.py" --store-dir "$RUN_DIR" "$@"
