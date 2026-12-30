"""Stream a text reply with optional thinking mode (--thinking).

Parallel initialization is enabled by default (async_init=True); pass async_init=False to disable.
"""
import argparse
from pathlib import Path

from pandora_qwen3_4b import LanguageModel

MODEL_FILE = Path(__file__).resolve().parents[2] / "models" / "targets" / "pnpu" / "Qwen3-4B-Q4_K_M.pnpu"
TEXT_QUESTION = "Give me a short introduction to large language models."
THINKING_QUESTION = "A farmer has 17 sheep. All but 9 run away. How many sheep are left?"


def main():
    parser = argparse.ArgumentParser(description="Stream a text reply, optionally with thinking mode.")
    parser.add_argument("--thinking", action="store_true", help="enable thinking mode and stream reasoning first")
    args = parser.parse_args()

    question = THINKING_QUESTION if args.thinking else TEXT_QUESTION
    # Parallel initialization is enabled by default (async_init=True).
    with LanguageModel.from_pretrained(MODEL_FILE) as model:
        messages = [{"role": "user", "content": question}]
        if args.thinking:
            print("Thinking: ", end="", flush=True)
            answering = False
            with model.generate_stream(
                messages, thinking=True, max_new_tokens=2048, do_sample=True, temperature=0.6, top_p=0.95, top_k=20
            ) as stream:
                for update in stream:
                    if update.thinking_delta:
                        print(update.thinking_delta, end="", flush=True)
                    if update.delta:
                        if not answering:
                            print("\n\nAnswer: ", end="", flush=True)
                            answering = True
                        print(update.delta, end="", flush=True)
                result = stream.result
            print(f"\n[{result.finish_reason}] thinking {len(result.thinking)} characters, answer {len(result.text)} characters")
        else:
            print("Assistant: ", end="", flush=True)
            with model.generate_stream(
                messages, max_new_tokens=512, do_sample=True, temperature=0.7, top_p=0.8, top_k=20
            ) as stream:
                for update in stream:
                    print(update.delta, end="", flush=True)
                result = stream.result
            print(f"\n[{result.finish_reason}] {result.statistics['generated_tokens']} tokens")


if __name__ == "__main__":
    main()
