# OpenAI API

Chat with Qwen3-4B, with or without thinking, from any OpenAI client.
The same server also shows the Web page.

## Quick start

On the device, from the Demo root, after [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model):

```bash
sh openai/start.sh                # API + Web page (default)
sh openai/start.sh --no-web       # API only
sh openai/start.sh --no-async-init   # disable asynchronous multi-shard loading (on by default)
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
| [python/05_multi_turn.py](examples/python/05_multi_turn.py) | Multi-turn; save/resume/delete a conversation, inspect context tokens, and reset KV context |
| [python/06_concurrency.py](examples/python/06_concurrency.py) | Two conversations at the same time (start the server with `--max-concurrency 2`) |
| [python/07_tool_calling.py](examples/python/07_tool_calling.py) | Two-turn tool calling (`tools` / `role="tool"`) and `json_schema` structured output |
| [curl/text_chat.sh](examples/curl/text_chat.sh) | Text with curl |

Example `07_tool_calling.py` output:

```text
=== Part 1: Two-turn tool calling ===
User: What is the current weather in Shanghai in celsius?
Turn 1 finish_reason: tool_calls
Turn 1 tool_calls: [{'id': 'call_90a1b2c30001', 'name': 'get_weather', 'arguments': '{"city":"Shanghai","unit":"celsius"}'}]
Tool result (get_weather): {"city": "Shanghai", "temperature": 22, "unit": "celsius", "condition": "sunny"}
Assistant: The current weather in Shanghai is 22°C and sunny.
Turn 2 finish_reason: stop

=== Part 2: Structured output (json_schema) ===
User: Extract the city, country, and population_millions for Tokyo.
JSON: {"city": "Tokyo", "country": "Japan", "population_millions": 37.4}
Parsed: {'city': 'Tokyo', 'country': 'Japan', 'population_millions': 37.4} [stop]
```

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

Runnable: [05_multi_turn.py](examples/python/05_multi_turn.py) saves one and prints its id (and demonstrates `/reset` on a separate temporary conversation); run it again with that id to load it, or with `<id> --delete` to delete it.

## Web page

Open the printed `https://<device-ip>:7860/?token=…` address on your computer and accept the certificate warning once.
The page takes text, streams the reply, renders Markdown offline, shows the reasoning when thinking is switched on, lets you reset the model context while keeping the chat log on screen, and keeps your conversations.
It sends the recommended Non-Thinking settings (`temperature 0.7`, `top_p 0.8`, `top_k 20`) by default and switches automatically to the Thinking preset (`temperature 0.6`, `top_p 0.95`, `top_k 20`) when you toggle Thinking on, configured in [serve.py](serve.py); you can also override them on the page.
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
python openai/examples/python/01_text_chat.py
```

## Limits

- Context: 8,192 tokens, 8,160 usable. Text only (no images, audio or speech output); supports native tool calling (`tools`, `tool_choice`, `parallel_tool_calls`) and structured output (`json_object`, `json_schema`). Unsupported parameters are rejected with `unsupported_parameter`.
- Thinking: `reasoning_effort` (Chat Completions) or `reasoning.effort` (Responses) other than `none` switches it on; the model has no effort levels. Earlier reasoning is not given to the model again.
- System prompt: empty by default. Set one with a first `system` or `developer` message in Chat Completions, or `instructions` in Responses.
- Sampling and length: requests without sampling fields or `max_tokens` decode greedily without a length limit. Recommended values are in the table below.
- One request at a time by default; up to 16 wait in order for 300 s. `--max-concurrency N` (up to 64) runs up to N conversations at the same time on one loaded model. Only one conversation stays on the NPU at a time; the others wait in CPU memory and take turns, so total speed does not grow with N.
- Asynchronous loading (`async_init=True`) is enabled by default to speed up multi-shard model initialization. Pass `--no-async-init` to `sh openai/start.sh` (or `openai/serve.py`) to force synchronous loading.

Recommended sampling settings from [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) (`README.md` Best Practices and `generation_config.json`, also recorded in `models.json` under `recommended_generation`):

| Mode | `temperature` | `top_p` | `top_k` |
| --- | --- | --- | --- |
| Non-Thinking (`default`) | 0.7 | 0.8 | 20 |
| Thinking (`reasoning_effort` other than `none`, `thinking`) | 0.6 | 0.95 | 20 |

Upstream does not fix `repetition_penalty` or `presence_penalty` by default; if endless repetition occurs, upstream suggests tuning `presence_penalty` between `0` and `2` (for example `1.5`).

See [HTTP_API.md](HTTP_API.md) for every endpoint, field and error.
