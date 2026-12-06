"""Stream a text reply with the OpenAI Python client. Start the server first: sh openai/start.sh"""
import os

from openai import OpenAI

client = OpenAI(
    base_url=os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1"),
    api_key=os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost"),
)
MODEL = "qwen3-4b"
QUESTION = "Give me a short introduction to large language models."

print("models:", [m.id for m in client.models.list()])
stream = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": QUESTION}],
    max_tokens=512,
    temperature=0.7,
    top_p=0.8,
    extra_body={"top_k": 20},
    stream=True,
)
print("answer: ", end="", flush=True)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
print()
