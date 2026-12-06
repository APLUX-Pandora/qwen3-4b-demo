"""Explicit context reset over the OpenAI API: inspect per-turn tokens, reset KV while keeping history, and continue.

Start the server first: sh openai/start.sh
"""
import os

import httpx
from openai import OpenAI

BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1").rstrip("/")
API_KEY = os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost")
MODEL = "qwen3-4b"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)
http = httpx.Client(headers={"Authorization": f"Bearer {API_KEY}"}, timeout=60.0)


def ask(conversation_id, question, instructions=None):
    kwargs = {
        "model": MODEL,
        "conversation": conversation_id,
        "input": question,
        "max_output_tokens": 64,
        "temperature": 0.7,
        "top_p": 0.8,
        "extra_body": {"top_k": 20},
    }
    if instructions is not None:
        kwargs["instructions"] = instructions
    response = client.responses.create(**kwargs)
    print(f"User: {question}")
    print(f"Assistant: {response.output_text}")
    print(f"  (cached_tokens={response.usage.input_tokens_details.cached_tokens})")


conversation = client.conversations.create()
try:
    ask(conversation.id, "My favourite fruit is mango. Reply with OK.", instructions="You are a concise assistant.")
    ask(conversation.id, "My favourite city is Suzhou. Reply with OK.")

    ctx = http.get(f"{BASE_URL}/edge_extension/conversations/{conversation.id}/context").json()
    print(f"Before reset: turns={ctx['turns']}, system={ctx['system_tokens']}, "
          f"turn_tokens={ctx['turn_tokens']}, used={ctx['used_tokens']}/{ctx['usable_tokens']}")

    http.post(f"{BASE_URL}/edge_extension/conversations/{conversation.id}/reset").raise_for_status()
    after = http.get(f"{BASE_URL}/edge_extension/conversations/{conversation.id}/context").json()
    items = client.conversations.items.list(conversation.id, order="asc").data
    print(f"After reset: turns={after['turns']}, used={after['used_tokens']}, resets={after['resets']}, "
          f"saved_items={len(items)}")

    ask(conversation.id, "What is the capital of France?", instructions="Always reply in one word.")
finally:
    client.conversations.delete(conversation.id)
    http.close()
