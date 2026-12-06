# Examples

## Overview

| Example | What it shows |
| --- | --- |
| [python/text_chat.py](python/text_chat.py) | One question, streamed answer, with the recommended settings |
| [python/thinking_chat.py](python/thinking_chat.py) | Thinking mode: the reasoning, then the answer |
| [python/kv_cache_chat.py](python/kv_cache_chat.py) | Multi-turn chat with a `DynamicCache`; token counting, save, load and rebuild |
| [python/context_control.py](python/context_control.py) | Inspect per-turn tokens, reset a `DynamicCache`, and continue with new instructions |
| [python/concurrent_chat.py](python/concurrent_chat.py) | Two conversations at the same time on one loaded model |
| [python/async_init.py](python/async_init.py) | Load the model with `async_init=True`, print the load time, and stream a reply |
| [c/text_chat.c](c/text_chat.c) | One question through the C ABI |

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

## Python examples

### text_chat.py

One question, streamed answer, with the recommended settings without thinking (`temperature=0.7, top_p=0.8, top_k=20`).

```bash
python examples/python/text_chat.py
```

Output:

```text
Assistant: Large language models (LLMs) are advanced artificial intelligence systems designed to understand and generate human-like text. They are trained on vast amounts of text data, enabling them to perform tasks such as answering questions, writing essays, coding, and creating content. LLMs like GPT-3, GPT-4, and others have revolutionized fields like natural language processing, making interactions with AI more intuitive and powerful. These models can engage in conversations, summarize texts, translate languages, and even create art, all while learning from the data they are trained on. Their ability to generate coherent and contextually relevant responses has made them invaluable tools in education, business, and creative industries.
[stop] 137 tokens
```

### thinking_chat.py

Thinking mode with the recommended thinking settings (`temperature=0.6, top_p=0.95, top_k=20`). The reasoning arrives first, then the answer.

```bash
python examples/python/thinking_chat.py
```

Output (reasoning shortened):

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

### kv_cache_chat.py

A conversation in a `DynamicCache`: each turn sends only the new message and reuses the cached history. The example counts tokens before each turn, saves the conversation, rebuilds it with another system prompt, and loads the saved copy.

```bash
python examples/python/kv_cache_chat.py
```

Output:

```text
User: My name is Lin and I live in Shanghai.
Assistant: Hello, Lin. I'm glad to meet you. I'm new to Shanghai, but I'm excited to learn more about your city. What's your favorite part of Shanghai?
  (cached 1 tokens, new 32, history now 66 of 8160)
User: What is my name?
Assistant: Your name is Lin.
  (cached 65 tokens, new 19, history now 86 of 8160)
Saved 86 tokens in 6268335 bytes
User: Which city do I live in?
Assistant: Tu habites à Shanghai.
  (cached 84 tokens, new 21, history now 108 of 8160)
User: Where do I live? Answer in one word.
Assistant: Shanghai.
  (cached 85 tokens, new 24, history now 109 of 8160)
```

### context_control.py

Inspect per-turn token counts on a `DynamicCache`, reset the KV cache without touching the NPU, and rebuild or continue a conversation with updated instructions.

```bash
python examples/python/context_control.py
```

Output:

```text
User: My favourite fruit is mango. Reply with OK.
Assistant: OK.
  (turns=1, system=11, turn_tokens=[21], total=32/8160)
User: My favourite city is Suzhou. Reply with OK.
Assistant: OK.
  (turns=2, system=11, turn_tokens=[21, 23], total=55/8160)
After reset: turns=0, total=0, system=0, turn_tokens=[], valid=True
User: What is my favourite city? Answer in one word.
Assistant: Suzhou.
  (turns=2, system=11, turn_tokens=[22, 25], total=58/8160)
```

### concurrent_chat.py

Two conversations at the same time on one model loaded with `max_concurrency=2`, each in its own cache.

```bash
python examples/python/concurrent_chat.py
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

### async_init.py

Loads the model with `async_init=True` to speed up multi-shard initialization in memory, prints the active flag and load time, and streams a reply. Asynchronous loading is off by default.

```bash
python examples/python/async_init.py
```

Output:

```text
async_init=True, load_ms=3365.7
Assistant: Large language models (LLMs) are advanced artificial intelligence systems designed to understand and generate human-like text. They are trained on vast amounts of text data, enabling them to perform tasks such as answering questions, writing essays, coding, and creating content. LLMs like GPT-3, GPT-4, and others have revolutionized fields like natural language processing, making interactions with AI more intuitive and powerful. These models can engage in conversations, summarize texts, translate languages, and even create art, all while learning from the data they are trained on. Their ability to generate coherent and contextually relevant responses has made them invaluable tools in education, business, and creative industries.
[stop] 137 tokens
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
