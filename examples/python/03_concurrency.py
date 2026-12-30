"""Serve several conversations at once on one loaded model (max_concurrency=2)."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pandora_qwen3_4b import DynamicCache, LanguageModel

MODEL_FILE = Path(__file__).resolve().parents[2] / "models" / "targets" / "pnpu" / "Qwen3-4B-Q4_K_M.pnpu"
SESSIONS = {
    "A": ["Remember that my favourite colour is green. Reply with OK.", "What is my favourite colour? Answer in one word."],
    "B": ["Remember that my favourite colour is purple. Reply with OK.", "What is my favourite colour? Answer in one word."],
}


def chat(model, label, turns):
    lines = []
    with DynamicCache() as cache:
        for text in turns:
            result = model.generate(
                [{"role": "user", "content": text}],
                past_key_values=cache,
                max_new_tokens=64,
                do_sample=True,
                temperature=0.7,
                top_p=0.8,
                top_k=20,
            )
            lines.append(f"[{label}] User: {text}\n[{label}] Assistant: {result.text}")
    return lines


with (
    LanguageModel.from_pretrained(MODEL_FILE, max_concurrency=2) as model,
    ThreadPoolExecutor(max_workers=len(SESSIONS)) as pool,
):
    futures = [pool.submit(chat, model, label, turns) for label, turns in SESSIONS.items()]
    for future in futures:
        print("\n".join(future.result()))
