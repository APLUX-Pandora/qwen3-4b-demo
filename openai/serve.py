"""Qwen3-4B Web Demo and OpenAI-compatible API, served by pandora-openai.

Usage:
    sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu [--port 7860]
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


def _context_length(value):
    if value == "auto":
        return "auto"
    n = int(value)
    if n < 512:
        raise argparse.ArgumentTypeError('must be "auto" or an integer >= 512')
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model-file", required=True,
                        help="explicit encrypted .pnpu model file path (e.g. models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu)")
    parser.add_argument("--context-length", type=_context_length, default="auto",
                        help='context window in tokens: "auto" (8192) or integer >= 512')
    parser.add_argument("--kv-cache-type", choices=("auto", "q8_0", "f16"), default="auto",
                        help='KV cache precision: "auto" (q8_0), "q8_0", or "f16"')
    parser.add_argument("--load-threads", type=_positive_int, default=3,
                        help="parallel initialization threads when async_init is on (default: 3)")
    parser.add_argument("--host", default="0.0.0.0", help="bind address; 127.0.0.1 serves this machine only")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--store-dir", default=str(ROOT / "run"), help="private conversation storage")
    parser.add_argument("--no-web", action="store_true", help="serve the API only, without the Web page")
    parser.add_argument("--max-tokens", type=_non_negative_int, default=0,
                        help="longest Web page reply in tokens (0: unlimited; default: 0)")
    parser.add_argument("--max-concurrency", type=_positive_int, default=1,
                        help="maximum concurrent sessions/requests on one loaded model (default: 1)")
    parser.add_argument("--async-init", action=argparse.BooleanOptionalAction, default=True,
                        help="enable parallel model initialization (default: on; pass --no-async-init to disable)")
    parser.add_argument("--api-key-file", default=None, help="file holding the API key for OpenAI clients on other machines")
    parser.add_argument("--tls-cert", default=None, help="your own certificate instead of the automatic one")
    parser.add_argument("--tls-key", default=None)
    args = parser.parse_args()

    model_cm = LanguageModel.from_pretrained(
        args.model_file,
        context_length=args.context_length,
        kv_cache_type=args.kv_cache_type,
        max_concurrency=args.max_concurrency,
        async_init=args.async_init,
        load_threads=args.load_threads,
    )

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
    with model_cm as model:
        serve(model, model_id="qwen3-4b", host=args.host, port=args.port, web=None if args.no_web else web,
              store_dir=args.store_dir, api_key_file=args.api_key_file, tls_cert=args.tls_cert, tls_key=args.tls_key)


if __name__ == "__main__":
    main()
