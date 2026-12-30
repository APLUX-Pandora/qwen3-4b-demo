# Examples

## Overview

| Example | What it shows |
| --- | --- |
| [python/01_text_chat.py](python/01_text_chat.py) | One question, streamed answer, with optional `--thinking` mode (`models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu`) |
| [python/02_multi_turn.py](python/02_multi_turn.py) | Multi-turn chat with `DynamicCache`: KV reuse, `query()`, `save()`/`load()`/`rebuild()`, and `reset()` |
| [python/03_concurrency.py](python/03_concurrency.py) | Two conversations at the same time on one loaded model |
| [python/04_tool_calling.py](python/04_tool_calling.py) | Two-turn tool calling with `DynamicCache` KV reuse and `json_schema` structured output |

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

## Python examples

### 01_text_chat.py

One question, streamed answer, with the recommended settings without thinking (`temperature=0.7, top_p=0.8, top_k=20`). Pass `--thinking` to switch thinking mode on (`temperature=0.6, top_p=0.95, top_k=20`) and stream reasoning before the answer. Parallel initialization (`async_init=True`) is enabled by default; pass `async_init=False` to disable.

| Option | Default | Effect |
| --- | --- | --- |
| `--thinking` | off | Enable thinking mode and stream reasoning before the answer |

```bash
python examples/python/01_text_chat.py
```

Output:

```text
Assistant: Large language models (LLMs) are advanced artificial intelligence systems that can understand and generate human-like text. They are trained on vast amounts of text data from the internet, books, articles, and other sources, allowing them to recognize patterns, context, and meaning in language. LLMs can perform a wide range of tasks, such as answering questions, writing stories, coding, translating languages, and even engaging in conversations. These models are typically based on deep learning techniques, using neural networks with many layers to process and generate text. Examples include models like GPT, BERT, and others developed by companies like Google, Microsoft, and Alibaba. LLMs have revolutionized fields like natural language processing, customer service, content creation, and more, by providing powerful tools for understanding and generating human language.
[stop] 162 tokens
```

With `--thinking` (reasoning shortened):

```bash
python examples/python/01_text_chat.py --thinking
```

```text
Thinking: Okay, let's see. The problem says a farmer has 17 sheep. All but 9 run away. How many are left?

Hmm, "All but 9 run away." So, "all but" usually means that the rest are remaining. …

Answer: The farmer has 17 sheep. The phrase "all but 9 run away" means that 9 sheep remain, as the rest (17 - 9 = 8) are the ones that ran away.

**Answer:** 9 sheep are left.
[stop] thinking 3572 characters, answer 168 characters
```

### 02_multi_turn.py

Multi-turn chat with `DynamicCache`: KV reuse across turns, `query()` token accounting, saving and loading a snapshot, rebuilding with a new system prompt, and clearing the KV cache with `reset()`.

```bash
python examples/python/02_multi_turn.py
```

Output:

```text
User: My name is Lin and I live in Shanghai.
Assistant: Hello, Lin. Nice to meet you. How can I assist you today?
  (cached 0, new 33, turns=1, system=11, turn_tokens=[35], total=46/8192)
User: What is my name?
Assistant: Your name is Lin.
  (cached 46, new 18, turns=2, system=11, turn_tokens=[35, 20], total=66/8192)
Saved 66 tokens in 5172483 bytes
User: Which city do I live in?
Assistant: Vous vivez à Shanghai.
  (cached 0, new 85, turns=3, system=10, turn_tokens=[35, 20, 23], total=88/8192)
After reset: turns=0, total=0, system=0, turn_tokens=[], valid=True
User: What is the capital of France?
Assistant: Paris.
  (cached 0, new 30, turns=1, system=11, turn_tokens=[18], total=29/8192)
User: Where do I live? Answer in one word.
Assistant: Shanghai.
  (cached 66, new 23, turns=3, system=11, turn_tokens=[35, 20, 23], total=89/8192)
```

### 03_concurrency.py

Two concurrent conversations on one loaded model (`max_concurrency=2`), each with its own `DynamicCache`.

```bash
python examples/python/03_concurrency.py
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

### 04_tool_calling.py

Two-turn tool calling with `DynamicCache` KV reuse, followed by `json_schema` grammar-constrained structured output.

```bash
python examples/python/04_tool_calling.py
```

Output:

```text
=== Part 1: Two-turn tool calling (DynamicCache) ===
User: What is the current weather in Shanghai in celsius?
Tool delta: {'index': 0, 'id': 'call_000000000001', 'name': 'get_weather', 'arguments': '{"city":"Shanghai","unit":"celsius"}'}
Turn 1 finish_reason: tool_calls
Turn 1 tool_calls: [{'id': 'call_000000000001', 'name': 'get_weather', 'arguments': '{"city":"Shanghai","unit":"celsius"}'}]
Tool result (get_weather): {"city": "Shanghai", "temperature": 22, "unit": "celsius", "condition": "sunny"}
Assistant: The current weather in Shanghai is 22 degrees Celsius, and the condition is sunny.
Turn 2 finish_reason: stop (cached 184, new 44)

=== Part 2: Structured output (json_schema) ===
User: Extract the city, country, and population_millions for Tokyo.
JSON: {"city": "Tokyo", "country": "Japan", "population_millions": 37.4}
Parsed: {'city': 'Tokyo', 'country': 'Japan', 'population_millions': 37.4} [stop]
```
