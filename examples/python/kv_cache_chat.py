"""Multi-turn chat with a DynamicCache: each turn sends only the new message, then save, load and rebuild."""
from pathlib import Path
import shutil
import tempfile

from pandora_qwen3_4b import DynamicCache, LanguageModel

MODELS = Path(__file__).resolve().parents[2] / "models"


def ask(model, cache, text, system=None):
    messages = ([{"role": "system", "content": system}] if system is not None else []) + [{"role": "user", "content": text}]
    plan = model.count_tokens(messages, past_key_values=cache)
    result = model.generate(
        messages,
        past_key_values=cache,
        max_new_tokens=128,
        do_sample=True,
        temperature=0.7,
        top_p=0.8,
        top_k=20,
    )
    print(f"User: {text}")
    print(f"Assistant: {result.text}")
    print(f"  (cached {plan['cached_tokens']} tokens, new {plan['new_prefill_tokens']}, "
          f"history now {cache.query()['logical_history_tokens']} of {cache.query()['context_usable_tokens']})")


folder = Path(tempfile.mkdtemp()) / "conversation"
with LanguageModel.from_pretrained(MODELS) as model:
    with DynamicCache() as cache:
        ask(model, cache, "My name is Lin and I live in Shanghai.", system="You are a concise assistant.")
        ask(model, cache, "What is my name?")
        saved = cache.save(folder)
        print(f"Saved {saved['history_tokens']} tokens in {saved['total_bytes']} bytes")
        with cache.rebuild(system="Always answer in French.", retain_from_turn=0) as french:
            ask(model, french, "Which city do I live in?")
    with DynamicCache.load(folder, model) as restored:
        ask(model, restored, "Where do I live? Answer in one word.")
shutil.rmtree(folder.parent)
