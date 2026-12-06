#!/bin/sh
# Plain HTTP chat request with curl. Start the server first: sh openai/start.sh
# Usage: sh openai/examples/curl/text_chat.sh ["your question"]
set -eu
BASE_URL=${OPENAI_BASE_URL:-http://localhost:7860/v1}
QUESTION=${1:-Give me a short introduction to large language models.}
BODY=$(python3 -c 'import json,sys; print(json.dumps({"model": sys.argv[1], "max_tokens": 512,
  "temperature": 0.7, "top_p": 0.8, "top_k": 20,
  "messages": [{"role": "user", "content": sys.argv[2]}]}, ensure_ascii=False))' "qwen3-4b" "$QUESTION")
echo "POST $BASE_URL/chat/completions"
echo "$BODY"
echo
curl -sS "$BASE_URL/chat/completions" -H "Content-Type: application/json" \
  ${OPENAI_API_KEY:+-H "Authorization: Bearer $OPENAI_API_KEY"} -d "$BODY" \
  | python3 -c 'import json,sys; r=json.load(sys.stdin); print("answer:", r["choices"][0]["message"]["content"]); print("usage:", r["usage"])'
