"""Qwen3-4B Web Demo and OpenAI-compatible API, served by pandora-openai.

    sh openai/start.sh [--no-web] [--port 7860] [--max-tokens 0] [--max-concurrency 1] [--async-init] [--api-key-file FILE] [--host 127.0.0.1]
"""
import argparse
from pathlib import Path

from pandora_openai import WebConfig, serve
from pandora_qwen3_4b import LanguageModel

ROOT = Path(__file__).resolve().parents[1]


def _non_negative_int(value):
    n = int(value)
    if n < 0:
        raise argparse.ArgumentTypeError("must be 0 (unlimited) or a positive integer")
    return n


def _positive_int(value):
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="0.0.0.0", help="bind address; 127.0.0.1 serves this machine only")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--models", default=str(ROOT / "models"))
    parser.add_argument("--store-dir", default=str(ROOT / "run"), help="private conversation storage")
    parser.add_argument("--no-web", action="store_true", help="serve the API only, without the Web page")
    parser.add_argument("--max-tokens", type=_non_negative_int, default=0,
                        help="longest Web page reply in tokens (0: unlimited; default: 0)")
    parser.add_argument("--max-concurrency", type=_positive_int, default=1,
                        help="maximum concurrent sessions/requests on one loaded model (default: 1)")
    parser.add_argument("--async-init", action=argparse.BooleanOptionalAction, default=True,
                        help="enable asynchronous multi-shard model initialization (default: on; pass --no-async-init to disable)")
    parser.add_argument("--api-key-file", default=None, help="file holding the API key for OpenAI clients on other machines")
    parser.add_argument("--tls-cert", default=None, help="your own certificate instead of the automatic one")
    parser.add_argument("--tls-key", default=None)
    args = parser.parse_args()

    # The page sends the recommended non-thinking sampling settings of Qwen3-4B by default
    # (temperature 0.7, top_p 0.8, top_k 20) and switches to the recommended thinking preset
    # (temperature 0.6, top_p 0.95, top_k 20) when Thinking is toggled on;
    # API requests that omit them use the SDK defaults (greedy decoding, unlimited length).
    web = WebConfig(
        title="Qwen3-4B",
        description="Text chat with an optional thinking mode; text replies.",
        max_tokens=args.max_tokens or None,
        temperature=0.7,
        top_p=0.8,
        top_k=20,
        thinking_generation={
            "temperature": 0.6,
            "top_p": 0.95,
            "top_k": 20,
        },
        examples=[
            {"title": "Introduce LLMs", "text": "Give me a short introduction to large language models."},
            {"title": "Logic puzzle", "text": "A farmer has 17 sheep. All but 9 run away. How many sheep are left?"},
            {"title": "Write a haiku", "text": "Write a haiku about the first snow of winter."},
            {"title": "Translate", "text": "Translate into Chinese: The early bird catches the worm."},
        ],
    )
    with LanguageModel.from_pretrained(
        args.models, max_concurrency=args.max_concurrency, async_init=args.async_init
    ) as model:
        serve(model, model_id="qwen3-4b", host=args.host, port=args.port, web=None if args.no_web else web,
              store_dir=args.store_dir, api_key_file=args.api_key_file, tls_cert=args.tls_cert, tls_key=args.tls_key)


if __name__ == "__main__":
    main()
