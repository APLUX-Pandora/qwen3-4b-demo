"""Multi-turn conversation over the OpenAI API: save/resume/delete, context query, and KV reset.

Start the server first:
    sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu

Usage:
    python openai/examples/python/02_multi_turn.py               # save a conversation, inspect context, demo /reset
    python openai/examples/python/02_multi_turn.py <id>          # resume the saved conversation
    python openai/examples/python/02_multi_turn.py <id> --delete # delete the saved conversation
"""
import os
import sys

import httpx
from openai import OpenAI

BASE_URL = os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1").rstrip("/")
API_KEY = os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost")
MODEL = "qwen3-4b"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


def ask(conversation_id, question, instructions=None, max_output_tokens=128):
    if instructions is not None:
        response = client.responses.create(
            model=MODEL,
            conversation=conversation_id,
            input=question,
            instructions=instructions,
            max_output_tokens=max_output_tokens,
            temperature=0.7,
            top_p=0.8,
            extra_body={"top_k": 20},
        )
    else:
        response = client.responses.create(
            model=MODEL,
            conversation=conversation_id,
            input=question,
            max_output_tokens=max_output_tokens,
            temperature=0.7,
            top_p=0.8,
            extra_body={"top_k": 20},
        )
    print(f"User: {question}")
    print(f"Assistant: {response.output_text}")
    print(f"  (cached_tokens={response.usage.input_tokens_details.cached_tokens})")


if len(sys.argv) == 1:
    with httpx.Client(headers={"Authorization": f"Bearer {API_KEY}"}, timeout=60.0) as http:
        conversation = client.conversations.create()
        ask(conversation.id, "My name is Lin and I live in Shanghai.", instructions="You are a concise assistant.")
        ask(conversation.id, "What is my name?")
        ctx = http.get(f"{BASE_URL}/edge_extension/conversations/{conversation.id}/context").json()
        print(
            f"Context: turns={ctx['turns']}, system={ctx['system_tokens']}, "
            f"turn_tokens={ctx['turn_tokens']}, used={ctx['used_tokens']}/{ctx['usable_tokens']}"
        )
        print(f"saved: {conversation.id}")

        # Demonstrate /reset on an independent temporary conversation so the saved one stays intact.
        temp = client.conversations.create()
        try:
            ask(temp.id, "My favourite fruit is mango. Reply with OK.", instructions="You are a concise assistant.", max_output_tokens=32)
            http.post(f"{BASE_URL}/edge_extension/conversations/{temp.id}/reset").raise_for_status()
            after = http.get(f"{BASE_URL}/edge_extension/conversations/{temp.id}/context").json()
            items = client.conversations.items.list(temp.id, order="asc").data
            print(
                f"After reset (temp): turns={after['turns']}, used={after['used_tokens']}, "
                f"resets={after['resets']}, saved_items={len(items)}"
            )
            ask(temp.id, "What is the capital of France?", instructions="Always reply in one word.", max_output_tokens=32)
        finally:
            client.conversations.delete(temp.id)
elif "--delete" in sys.argv:
    client.conversations.delete(sys.argv[1])
    print("deleted")
else:
    for item in client.conversations.items.list(sys.argv[1], order="asc"):
        print(f"saved {item.role}: {item.content[0].text}")
    ask(sys.argv[1], "Where do I live? Answer in one word.", max_output_tokens=32)
