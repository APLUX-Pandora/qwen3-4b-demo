"""Stream a text reply with the OpenAI Python client, optionally with thinking (--thinking).

Start the server first:
    sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu
"""
import argparse
import os

from openai import OpenAI

MODEL = "qwen3-4b"
TEXT_QUESTION = "Give me a short introduction to large language models."
THINKING_QUESTION = "A farmer has 17 sheep. All but 9 run away. How many sheep are left?"


def main():
    parser = argparse.ArgumentParser(description="Stream a text reply via the OpenAI API, optionally with thinking.")
    parser.add_argument("--thinking", action="store_true", help="enable thinking via reasoning_effort and stream reasoning first")
    args = parser.parse_args()

    client = OpenAI(
        base_url=os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1"),
        api_key=os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost"),
    )
    print("models:", [m.id for m in client.models.list()])

    if args.thinking:
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": THINKING_QUESTION}],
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
    else:
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": TEXT_QUESTION}],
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


if __name__ == "__main__":
    main()
