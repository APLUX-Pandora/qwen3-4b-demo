"""Run two conversations at the same time on one server.

Start the server with concurrency enabled first:
    sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu --no-web --max-concurrency 2
"""
import os
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAI

BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1")
API_KEY = os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost")
MODEL = "qwen3-4b"
SESSIONS = {
    "A": ("Remember that my favourite colour is green. Reply with OK.", "What is my favourite colour? Answer in one word."),
    "B": ("Remember that my favourite colour is purple. Reply with OK.", "What is my favourite colour? Answer in one word."),
}


def chat(label, turns):
    client = OpenAI(base_url=BASE_URL, api_key=API_KEY)
    conversation = client.conversations.create()
    lines = []
    try:
        for text in turns:
            response = client.responses.create(
                model=MODEL,
                conversation=conversation.id,
                input=text,
                max_output_tokens=64,
                temperature=0.7,
                top_p=0.8,
                extra_body={"top_k": 20},
            )
            lines.append(f"[{label}] User: {text}\n[{label}] Assistant: {response.output_text}")
    finally:
        client.conversations.delete(conversation.id)
    return lines


with ThreadPoolExecutor(max_workers=len(SESSIONS)) as pool:
    futures = [pool.submit(chat, label, turns) for label, turns in SESSIONS.items()]
    for future in futures:
        print("\n".join(future.result()))
