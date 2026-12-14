# Examples

## Overview

| Example | What it shows |
| --- | --- |
| [python/01_text_chat.py](python/01_text_chat.py) | One question, streamed answer, with optional `--thinking` mode |
| [python/05_multi_turn.py](python/05_multi_turn.py) | Multi-turn chat with `DynamicCache`: KV reuse, `query()`, `save()`/`load()`/`rebuild()`, and `reset()` |
| [python/06_concurrency.py](python/06_concurrency.py) | Two conversations at the same time on one loaded model |
| [python/07_tool_calling.py](python/07_tool_calling.py) | Two-turn tool calling with `DynamicCache` KV reuse and `json_schema` structured output |
| [c/text_chat.c](c/text_chat.c) | One question through the C ABI |

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

## Python examples

### 01_text_chat.py

One question, streamed answer, with the recommended settings without thinking (`temperature=0.7, top_p=0.8, top_k=20`). Pass `--thinking` to switch thinking mode on (`temperature=0.6, top_p=0.95, top_k=20`) and stream reasoning before the answer. Pass `async_init=True` to `LanguageModel.from_pretrained()` for faster multi-shard loading (off by default).

```bash
python examples/python/01_text_chat.py
```

| Option | Default | Effect |
| --- | --- | --- |
| `--thinking` | off | Enable thinking mode and stream reasoning before the answer |

Output:

```text
Assistant: Large language models (LLMs) are advanced artificial intelligence systems designed to understand and generate human-like text. They are trained on vast amounts of text data, enabling them to perform tasks such as answering questions, writing essays, coding, and creating content. LLMs like GPT-3, GPT-4, and others have revolutionized fields like natural language processing, making interactions with AI more intuitive and powerful. These models can engage in conversations, summarize texts, translate languages, and even create art, all while learning from the data they are trained on. Their ability to generate coherent and contextually relevant responses has made them invaluable tools in education, business, and creative industries.
[stop] 137 tokens
```

With `--thinking` (reasoning shortened):

```bash
python examples/python/01_text_chat.py --thinking
```

```text
Thinking: Okay, let's see. The problem says a farmer has 17 sheep. All but 9 run away. How many sheep are left? Hmm, I need to figure out how many sheep remain after the ones that ran away.

First, let me parse the sentence. "All but 9 run away." So, "all" refers to all the sheep, right? So, if there are 17 sheep total, and all except 9 run away, that means 9 sheep didn't run away. …

Answer: The farmer has 17 sheep. The phrase "all but 9 run away" means that **9 sheep remain** (since "all but 9" refers to the 9 that did not run away).

**Answer:** 9 sheep are left.

**Step-by-Step Explanation:**
1. Total sheep = 17.
2. "All but 9" implies that 9 are not running away.
3. Therefore, the number of sheep left = 9.

**Final Answer:** \boxed{9}
[stop] thinking 3712 characters, answer 355 characters
```

### 05_multi_turn.py

A conversation in a `DynamicCache`: each turn sends only the new message and reuses the cached history. The example counts tokens before each turn, inspects per-turn counts with `query()`, saves the conversation, rebuilds it with another system prompt, resets the cache without touching the NPU, and loads the saved copy.

```bash
python examples/python/05_multi_turn.py
```

Output:

```text
User: My name is Lin and I live in Shanghai.
Assistant: Hello, Lin. I'm glad to meet you. I'm new to Shanghai, but I'm excited to learn more about your city. What's your favorite part of Shanghai?
  (cached 1, new 32, turns=1, system=11, turn_tokens=[55], total=66/8160)
User: What is my name?
Assistant: Your name is Lin.
  (cached 65, new 19, turns=2, system=11, turn_tokens=[55, 20], total=86/8160)
Saved 86 tokens in 6268335 bytes
User: Which city do I live in?
Assistant: Tu habites à Shanghai.
  (cached 84, new 21, turns=3, system=10, turn_tokens=[55, 20, 23], total=108/8160)
After reset: turns=0, total=0, system=0, turn_tokens=[], valid=True
User: What is the capital of France?
Assistant: Paris.
  (cached 1, new 29, turns=1, system=11, turn_tokens=[18], total=29/8160)
User: Where do I live? Answer in one word.
Assistant: Shanghai.
  (cached 85, new 24, turns=3, system=11, turn_tokens=[55, 20, 23], total=109/8160)
```

### 06_concurrency.py

Two conversations at the same time on one model loaded with `max_concurrency=2`, each in its own cache.

```bash
python examples/python/06_concurrency.py
```

Output:

```text
[A] User: Remember that my favourite colour is green. Reply with OK.
[A] Assistant: OK.
[A] User: What is my favourite colour? Answer in one word.
[A] Assistant: Green.
[B] User: Remember that my favourite colour is purple. Reply with OK.
[B] Assistant: OK.
[B] User: What is my favourite colour? Answer in one word.
[B] Assistant: Purple.
```

### 07_tool_calling.py

Two-turn tool calling loop with `DynamicCache` (Turn 1 emits a streamed tool call with `finish_reason="tool_calls"`; Turn 2 sends `role="tool"` and reuses the cached KV prefix), followed by a `json_schema` grammar-constrained structured output call.

```bash
python examples/python/07_tool_calling.py
```

Output:

```text
=== Part 1: Two-turn tool calling (DynamicCache) ===
User: What is the current weather in Shanghai in celsius?
Tool delta: {'index': 0, 'id': 'call_90a1b2c30001', 'name': 'get_weather', 'arguments': '{"city":"Shanghai","unit":"celsius"}'}
Turn 1 finish_reason: tool_calls
Turn 1 tool_calls: [{'id': 'call_90a1b2c30001', 'name': 'get_weather', 'arguments': '{"city":"Shanghai","unit":"celsius"}'}]
Tool result (get_weather): {"city": "Shanghai", "temperature": 22, "unit": "celsius", "condition": "sunny"}
Assistant: The current weather in Shanghai is 22°C and sunny.
Turn 2 finish_reason: stop (cached 183, new 45)

=== Part 2: Structured output (json_schema) ===
User: Extract the city, country, and population_millions for Tokyo.
JSON: {"city": "Tokyo", "country": "Japan", "population_millions": 37.4}
Parsed: {'city': 'Tokyo', 'country': 'Japan', 'population_millions': 37.4} [stop]
```

## C example

### text_chat.c

One question through the C ABI, streamed through the update callback. The optional arguments are the model folder and the question.

Build against the headers and prebuilt library in `sdk/`:

```bash
runtime_dir=$(python -c "import pathlib,pandora_runtime; print(pathlib.Path(pandora_runtime.__file__).parent)")
cc -std=c99 -Wall -Wextra -Werror -I sdk/include examples/c/text_chat.c -L sdk/lib -L"$runtime_dir" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -Wl,--as-needed -Wl,-rpath,"$runtime_dir" -lqwen3_4b -Wl,-rpath,'$ORIGIN/../../sdk/lib' -o examples/c/text_chat
examples/c/text_chat models
```

Output:

```text
User: Name three primary colors.
Assistant: The three primary colors are **red**, **blue**, and **yellow**. These are the fundamental colors used in traditional color theory, particularly in painting and art.
"finish_reason":"stop"
```

See [C ABI](../docs/C_ABI.md) for ownership and error handling.
