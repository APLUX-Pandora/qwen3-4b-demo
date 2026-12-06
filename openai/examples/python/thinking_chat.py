"""Turn thinking on with reasoning_effort and stream the reasoning and the answer.
Start the server first: sh openai/start.sh"""
import os

from openai import OpenAI

client = OpenAI(
    base_url=os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1"),
    api_key=os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost"),
)
MODEL = "qwen3-4b"
QUESTION = "A farmer has 17 sheep. All but 9 run away. How many sheep are left?"

stream = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": QUESTION}],
    reasoning_effort="medium",
    max_tokens=2048,
    temperature=0.6,
    top_p=0.95,
    extra_body={"top_k": 20},
    stream=True,
)
print("thinking: ", end="", flush=True)
answering = False
for chunk in stream:
    if not chunk.choices:
        continue
    delta = chunk.choices[0].delta
    reasoning = getattr(delta, "reasoning_content", None) or (delta.model_extra or {}).get("reasoning_content")
    if reasoning:
        print(reasoning, end="", flush=True)
    if delta.content:
        if not answering:
            print("\n\nanswer: ", end="", flush=True)
            answering = True
        print(delta.content, end="", flush=True)
print()
