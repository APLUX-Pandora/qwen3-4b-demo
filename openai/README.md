# OpenAI API

Chat with Qwen3-4B, with or without thinking, from any OpenAI client.
The same server also shows the Web page.

## Quick start

On the device, from the Demo root, after [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model):

```bash
sh openai/start.sh                # API + Web page (default)
sh openai/start.sh --no-web       # API only
sh openai/start.sh --async-init   # faster multi-shard model loading (off by default)
```

Leave it running. In a second terminal on the device, enter the Demo root, activate the environment and call it with curl:

```bash
cd qwen3-4b-demo
source .venv/bin/activate
sh openai/examples/curl/text_chat.sh
```

```text
POST http://localhost:7860/v1/chat/completions
{"model": "qwen3-4b", "max_tokens": 512, "temperature": 0.7, "top_p": 0.8, "top_k": 20, "messages": [{"role": "user", "content": "Give me a short introduction to large language models."}]}

answer: Large language models (LLMs) are advanced artificial intelligence systems designed to understand and generate human-like text. They are trained on vast amounts of text data, enabling them to perform tasks such as answering questions, writing essays, coding, and creating content. LLMs like GPT-3, GPT-4, and others have revolutionized fields like natural language processing, making interactions with AI more intuitive and powerful. These models can engage in conversations, summarize texts, translate languages, and even create art, all while learning from the data they are trained on. Their ability to generate coherent and contextually relevant responses has made them invaluable tools in education, business, and creative industries.
usage: {'prompt_tokens': 27, 'completion_tokens': 137, 'total_tokens': 164, 'prompt_tokens_details': {'cached_tokens': 1}}
```

Or with the OpenAI Python client:

```bash
pip install -r openai/requirements.txt
python openai/examples/python/text_chat.py
```

```text
models: ['qwen3-4b']
answer: Large language models (LLMs) are advanced artificial intelligence systems designed to understand and generate human-like text. They are trained on vast amounts of text data, enabling them to perform tasks such as answering questions, writing essays, coding, and creating content. …
```

## Examples

Each example asks the same question as the [SDK example](../examples/README.md) of the same name, with the same recommended settings.
Run them the same way as `text_chat.py`.

| Example | What it does |
| --- | --- |
| [python/text_chat.py](examples/python/text_chat.py) | Text, streamed |
| [python/thinking_chat.py](examples/python/thinking_chat.py) | Thinking on with `reasoning_effort`; streams `reasoning_content`, then the answer |
| [python/conversation.py](examples/python/conversation.py) | Multi-turn; save the conversation and load it later (SDK: `kv_cache_chat.py`) |
| [python/context_control.py](examples/python/context_control.py) | Inspect per-turn tokens, reset KV context while keeping saved history, and continue with new instructions |
| [python/concurrent_chat.py](examples/python/concurrent_chat.py) | Two conversations at the same time (start the server with `--max-concurrency 2`) |
| [python/async_init.py](examples/python/async_init.py) | Stream a text reply against a server started with `--async-init` |
| [curl/text_chat.sh](examples/curl/text_chat.sh) | Text with curl |

The SDK's C example has no HTTP counterpart. Token counting and cache rebuilding are SDK features without an HTTP example.

`top_k` and `repetition_penalty` are extension fields: the OpenAI Python client sends them with `extra_body={"top_k": 20}`. The standard fields `seed`, `presence_penalty` and `frequency_penalty` work as in the [Python API](../sdk/PYTHON_API.md#generate-and-generate_stream); without `seed` sampling uses 42.

## Save and load a conversation

Calls are not saved by default. A request that names a conversation is: the server keeps its messages and KV cache under
`run/`, and restores the KV cache by itself, also after a restart.

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:7860/v1", api_key="local")
conversation = client.conversations.create()  # start saving

client.responses.create(model="qwen3-4b", conversation=conversation.id, input="My name is Lin and I live in Shanghai.",
                        temperature=0.7, top_p=0.8, extra_body={"top_k": 20})

# load: use the same id, any time later
client.responses.create(model="qwen3-4b", conversation=conversation.id, input="What is my name?",
                        temperature=0.7, top_p=0.8, extra_body={"top_k": 20})
client.conversations.items.list(conversation.id)  # read the messages
client.conversations.delete(conversation.id)  # delete everything
```

Runnable: [conversation.py](examples/python/conversation.py) saves one and prints its id; run it again with that id to load it.

## Web page

Open the printed `https://<device-ip>:7860/?token=…` address on your computer and accept the certificate warning once.
The page takes text, streams the reply, shows the reasoning when thinking is switched on, lets you reset the model context while keeping the chat log on screen, and keeps your conversations.
It sends the recommended settings without thinking, `temperature 0.7`, `top_p 0.8` and `top_k 20`, set in [serve.py](serve.py); you can change them on the page.
`--max-tokens N` sets the longest reply on the page (default `0`): `--max-tokens 0` lets a reply run to its end or to the
remaining context.

## Call it from another machine

Start the server with an API key of your choice in a file:

```text
sh openai/start.sh --api-key-file <key-file>
```

Copy `run/tls/cert.pem` from the device to the other machine, then run any example there:

```text
export SSL_CERT_FILE=<path-to>/cert.pem
export OPENAI_BASE_URL=https://<device-ip>:7860/v1
export OPENAI_API_KEY=<your-key>
python openai/examples/python/text_chat.py
```

## Limits

- Context: 8,192 tokens, 8,160 usable. Text only: no images, audio, speech output, tools or structured output. Unsupported parameters are rejected with `unsupported_parameter`.
- Thinking: `reasoning_effort` (Chat Completions) or `reasoning.effort` (Responses) other than `none` switches it on; the model has no effort levels. Earlier reasoning is not given to the model again.
- System prompt: empty by default. Set one with a first `system` or `developer` message in Chat Completions, or `instructions` in Responses.
- Sampling and length: requests without sampling fields or `max_tokens` decode greedily without a length limit. Recommended values are in the table below.
- One request at a time by default; up to 16 wait in order for 300 s. `--max-concurrency N` (up to 64) runs up to N conversations at the same time on one loaded model. Only one conversation stays on the NPU at a time; the others wait in CPU memory and take turns, so total speed does not grow with N.
- Asynchronous loading is off by default. Pass `--async-init` to `sh openai/start.sh` (or `openai/serve.py`) to load with `async_init=True` and speed up multi-shard model initialization.

Recommended sampling settings:

| Mode | `temperature` | `top_p` | `top_k` |
| --- | --- | --- | --- |
| Without thinking | 0.7 | 0.8 | 20 |
| Thinking (`reasoning_effort` other than `none`) | 0.6 | 0.95 | 20 |

See [HTTP_API.md](HTTP_API.md) for every endpoint, field and error.
