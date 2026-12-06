"""Let the model think before it answers, with the recommended thinking-mode sampling settings."""
from pathlib import Path

from pandora_qwen3_4b import LanguageModel

MODELS = Path(__file__).resolve().parents[2] / "models"

with LanguageModel.from_pretrained(MODELS) as model:
    messages = [{"role": "user", "content": "A farmer has 17 sheep. All but 9 run away. How many sheep are left?"}]
    with model.generate_stream(messages, thinking=True, max_new_tokens=2048,
                               do_sample=True, temperature=0.6, top_p=0.95, top_k=20) as stream:
        print("Thinking: ", end="", flush=True)
        answering = False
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
