"""Ask one question and stream the answer, with the recommended non-thinking sampling settings."""
from pathlib import Path

from pandora_qwen3_4b import LanguageModel

MODELS = Path(__file__).resolve().parents[2] / "models"

with LanguageModel.from_pretrained(MODELS) as model:
    messages = [{"role": "user", "content": "Give me a short introduction to large language models."}]
    print("Assistant: ", end="", flush=True)
    with model.generate_stream(messages, max_new_tokens=512,
                               do_sample=True, temperature=0.7, top_p=0.8, top_k=20) as stream:
        for update in stream:
            print(update.delta, end="", flush=True)
        result = stream.result
    print(f"\n[{result.finish_reason}] {result.statistics['generated_tokens']} tokens")
