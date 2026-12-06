"""Explicit KV cache context control: inspect per-turn tokens, reset the cache, and seed a trimmed history."""
from pathlib import Path

from pandora_qwen3_4b import DynamicCache, LanguageModel

MODELS = Path(__file__).resolve().parents[2] / "models"


def ask(model, cache, messages):
    result = model.generate(
        messages,
        past_key_values=cache,
        max_new_tokens=64,
        do_sample=True,
        temperature=0.7,
        top_p=0.8,
        top_k=20,
    )
    info = cache.query()
    print(f"User: {messages[-1]['content']}")
    print(f"Assistant: {result.text}")
    print(f"  (turns={info['turns']}, system={info['system_tokens']}, turn_tokens={list(info['turn_tokens'])}, "
          f"total={info['logical_history_tokens']}/{info['context_usable_tokens']})")
    return result.text


with LanguageModel.from_pretrained(MODELS) as model:
    with DynamicCache() as cache:
        t1_user = "My favourite fruit is mango. Reply with OK."
        t1_assistant = ask(model, cache, [
            {"role": "system", "content": "You are a concise assistant."},
            {"role": "user", "content": t1_user},
        ])
        t2_user = "My favourite city is Suzhou. Reply with OK."
        t2_assistant = ask(model, cache, [{"role": "user", "content": t2_user}])

        cache.reset()
        after_reset = cache.query()
        print(f"After reset: turns={after_reset['turns']}, total={after_reset['logical_history_tokens']}, "
              f"system={after_reset['system_tokens']}, turn_tokens={list(after_reset['turn_tokens'])}, "
              f"valid={after_reset['valid']}")

        # Seed only the second turn with a new system prompt and ask a follow-up.
        ask(model, cache, [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": t2_user},
            {"role": "assistant", "content": t2_assistant},
            {"role": "user", "content": "What is my favourite city? Answer in one word."},
        ])
