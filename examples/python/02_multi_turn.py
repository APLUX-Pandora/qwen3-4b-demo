"""Multi-turn chat with DynamicCache: KV reuse, query(), save/load/rebuild, and reset()."""
import shutil
import tempfile
from pathlib import Path

from pandora_qwen3_4b import DynamicCache, LanguageModel

MODEL_FILE = Path(__file__).resolve().parents[2] / "models" / "targets" / "pnpu" / "Qwen3-4B-Q4_K_M.pnpu"


def ask(model, cache, text, system=None, max_new_tokens=128):
    messages = ([{"role": "system", "content": system}] if system is not None else []) + [{"role": "user", "content": text}]
    plan = model.count_tokens(messages, past_key_values=cache)
    result = model.generate(
        messages,
        past_key_values=cache,
        max_new_tokens=max_new_tokens,
        do_sample=True,
        temperature=0.7,
        top_p=0.8,
        top_k=20,
    )
    info = cache.query()
    print(f"User: {text}")
    print(f"Assistant: {result.text}")
    print(
        f"  (cached {plan['cached_tokens']}, new {plan['new_prefill_tokens']}, "
        f"turns={info['turns']}, system={info['system_tokens']}, turn_tokens={list(info['turn_tokens'])}, "
        f"total={info['logical_history_tokens']}/{info['context_usable_tokens']})"
    )
    return result.text


folder = Path(tempfile.mkdtemp()) / "conversation"
try:
    with LanguageModel.from_pretrained(MODEL_FILE) as model:
        with DynamicCache() as cache:
            ask(model, cache, "My name is Lin and I live in Shanghai.", system="You are a concise assistant.")
            ask(model, cache, "What is my name?")

            saved = cache.save(folder)
            print(f"Saved {saved['history_tokens']} tokens in {saved['total_bytes']} bytes")

            with cache.rebuild(system="Always answer in French.", retain_from_turn=0) as french:
                ask(model, french, "Which city do I live in?")

            cache.reset()
            after_reset = cache.query()
            print(
                f"After reset: turns={after_reset['turns']}, total={after_reset['logical_history_tokens']}, "
                f"system={after_reset['system_tokens']}, turn_tokens={list(after_reset['turn_tokens'])}, "
                f"valid={after_reset['valid']}"
            )
            ask(model, cache, "What is the capital of France?", system="Always reply in one word.", max_new_tokens=32)

        with DynamicCache.load(folder, model) as restored:
            ask(model, restored, "Where do I live? Answer in one word.", max_new_tokens=32)
finally:
    shutil.rmtree(folder.parent, ignore_errors=True)
