# OpenAI API

Chat with Qwen3-4B, with or without thinking, from any OpenAI client.
The same server also shows the Web page.

## Quick start

On the device, from the Demo root, after [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model):

```bash
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu                # API + Web page
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu --no-web       # API only
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu --load-threads 3 --context-length 8192 --kv-cache-type auto
```

### CLI options

`openai/start.sh` forwards all arguments to `openai/serve.py`:

| Option | Type | Default | Meaning |
| --- | --- | --- | --- |
| `--model-file` | path | required | Encrypted `.pnpu` model file path |
| `--context-length` | `auto` \| int ≥ 512 | `auto` (`8192`) | Context window size in tokens |
| `--kv-cache-type` | `auto` \| `q8_0` \| `f16` | `auto` (`q8_0`) | KV cache precision |
| `--load-threads` | int ≥ 1 | `3` | Parallel initialization threads when `--async-init` is enabled |
| `--async-init` / `--no-async-init` | flag | `--async-init` | Enable or disable parallel model initialization |
| `--max-concurrency` | int ≥ 1 | `1` | Maximum concurrent sessions/requests on one loaded model (up to 64) |
| `--max-tokens` | int ≥ 0 | `0` (unlimited) | Maximum Web page reply length in tokens (`0`: unlimited) |
| `--no-web` | flag | off | Serve the OpenAI HTTP API only, without the Web page |
| `--host` | str | `0.0.0.0` | Bind address (`127.0.0.1` serves this machine only) |
| `--port` | int | `7860` | TCP port for the HTTP/HTTPS server |
| `--store-dir` | path | `./run` | Private directory for saved conversations and TLS certificates |
| `--api-key-file` | path | `None` | File holding the API key required for remote OpenAI clients |
| `--tls-cert` | path | `None` | Custom TLS certificate path (replaces the automatic self-signed certificate) |
| `--tls-key` | path | `None` | Custom TLS private key path paired with `--tls-cert` |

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
usage: {'prompt_tokens': 27, 'completion_tokens': 137, 'total_tokens': 164, 'prompt_tokens_details': {'cached_tokens': 0}}
```

Or with the OpenAI Python client:

```bash
pip install -r openai/requirements.txt
python openai/examples/python/01_text_chat.py
```

```text
models: ['qwen3-4b']
answer: Large language models (LLMs) are advanced artificial intelligence systems designed to understand and generate human-like text. They are trained on vast amounts of text data, enabling them to perform tasks such as answering questions, writing essays, coding, and creating content. …
```

## Examples

Each example asks the same question as the [SDK example](../examples/README.md) of the same name, with the same recommended settings.
Run them the same way as `01_text_chat.py`.

| Example | What it does |
| --- | --- |
| [python/01_text_chat.py](examples/python/01_text_chat.py) | Text, streamed; pass `--thinking` for `reasoning_effort` (`reasoning_content`, then answer) |
| [python/02_multi_turn.py](examples/python/02_multi_turn.py) | Multi-turn; save/resume/delete a conversation, inspect context tokens, and reset KV context |
| [python/03_concurrency.py](examples/python/03_concurrency.py) | Two conversations at the same time (start the server with `--max-concurrency 2`) |
| [python/04_tool_calling.py](examples/python/04_tool_calling.py) | Two-turn tool calling (`tools` / `role="tool"`) and `json_schema` structured output |
| [curl/text_chat.sh](examples/curl/text_chat.sh) | Text with curl |

Example `04_tool_calling.py` output:

```text
=== Part 1: Two-turn tool calling ===
User: What is the current weather in Shanghai in celsius?
Turn 1 finish_reason: tool_calls
Turn 1 tool_calls: [{'id': 'call_000000000001', 'name': 'get_weather', 'arguments': '{"city":"Shanghai","unit":"celsius"}'}]
Tool result (get_weather): {"city": "Shanghai", "temperature": 22, "unit": "celsius", "condition": "sunny"}
Assistant: The current weather in Shanghai is 22°C and sunny.
Turn 2 finish_reason: stop

=== Part 2: Structured output (json_schema) ===
User: Extract the city, country, and population_millions for Tokyo.
JSON: {"city": "Tokyo", "country": "Japan", "population_millions": 37.4}
Parsed: {'city': 'Tokyo', 'country': 'Japan', 'population_millions': 37.4} [stop]
```

The SDK's C example has no HTTP counterpart. Token counting and cache rebuilding are SDK features without an HTTP example.

`top_k`, `repetition_penalty`, and `prefill_error_threshold` are extension fields: the OpenAI Python client sends them with `extra_body={"top_k": 20}`. The standard fields `seed`, `presence_penalty` and `frequency_penalty` work as in the [Python API](../sdk/PYTHON_API.md#generate-and-generate_stream); without `seed` sampling uses 42.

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

Runnable: [02_multi_turn.py](examples/python/02_multi_turn.py) saves one and prints its id (and demonstrates `/reset` on a separate temporary conversation); run it again with that id to load it, or with `<id> --delete` to delete it.

## Web page

Open the printed `https://<device-ip>:7860/?token=…` address on your computer and accept the certificate warning once.
The page takes text, streams the reply, renders Markdown offline, shows the reasoning when thinking is switched on, lets you reset the model context while keeping the chat log on screen, and keeps your conversations.
It sends the recommended Non-Thinking settings (`temperature 0.7`, `top_p 0.8`, `top_k 20`) by default and switches automatically to the Thinking preset (`temperature 0.6`, `top_p 0.95`, `top_k 20`) when you toggle Thinking on, configured in [serve.py](serve.py); you can also override them on the page.
`--max-tokens N` sets the longest reply on the page (default `0`): `--max-tokens 0` lets a reply run to its end or to the
remaining context.

## Call it from another machine

Start the server with an API key of your choice in a file:

```text
sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu --api-key-file <key-file>
```

Copy `run/tls/cert.pem` from the device to the other machine, then run any example there:

```text
export SSL_CERT_FILE=<path-to>/cert.pem
export OPENAI_BASE_URL=https://<device-ip>:7860/v1
export OPENAI_API_KEY=<your-key>
python openai/examples/python/01_text_chat.py
```

## Limits

- Context: default 8,192 tokens (configurable via `--context-length`). Text only (no images, audio or speech output); supports native tool calling (`tools`, `tool_choice`, `parallel_tool_calls`) and structured output (`json_object`, `json_schema`). Unsupported parameters are rejected with `unsupported_parameter`.
- Thinking: `reasoning_effort` (Chat Completions) or `reasoning.effort` (Responses) other than `none` switches it on; the model has no effort levels. Earlier reasoning is not given to the model again.
- System prompt: empty by default (`""`). Send a leading `system` / `developer` message (Chat Completions) or `instructions` (Responses) to set one.
- Sampling defaults: omitting sampling parameters uses greedy decoding with no output limit and `seed=42`. Recommended sampling values for Qwen3-4B (from [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) `README.md` Best Practices and `generation_config.json`, recorded in `models.json` under `recommended_generation`) are `temperature=0.7, top_p=0.8, top_k=20` for Non-Thinking and `temperature=0.6, top_p=0.95, top_k=20` for Thinking.
- Concurrency: `--max-concurrency N` (default `1`, up to `64`) runs up to `N` concurrent requests on one loaded model.

For the full HTTP specification, see [HTTP_API.md](HTTP_API.md).
