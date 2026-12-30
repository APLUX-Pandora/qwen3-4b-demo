# Python API

`pandora_qwen3_4b` · Chat with Qwen3-4B on the device's NPU, with an optional thinking mode and multi-turn KV cache reuse.

## Quick start

```python
from pandora_qwen3_4b import LanguageModel

with LanguageModel.from_pretrained(
    "models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu",
) as model:
    result = model.generate(
        [{"role": "user", "content": "Give me a short introduction to large language models."}],
        max_new_tokens=512,
        do_sample=True,
        temperature=0.7,
        top_p=0.8,
        top_k=20,
    )
    print(result.text, result.finish_reason)
```

Run it from the Demo root after [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). The `with` block closes the model at the end.

## API overview

| Name | Signature | Returns | Purpose |
| --- | --- | --- | --- |
| `LanguageModel.from_pretrained` | `(model_file, *, context_length="auto", kv_cache_type="auto", runtime=None, max_concurrency=1, async_init=True, load_threads=3)` | `LanguageModel` | Load an encrypted `.pnpu` model file |
| `generate` | `(messages, *, tools=None, tool_choice=None, parallel_tool_calls=None, response_format=None, max_new_tokens=None, do_sample=None, temperature=None, top_p=None, top_k=None, repetition_penalty=None, presence_penalty=None, frequency_penalty=None, seed=None, prefill_error_threshold=None, thinking=False, return_audio=False, past_key_values=None)` | `GenerationResult` | Answer the last user or tool message |
| `generate_stream` | same as `generate` | stream of `GenerationUpdate` | Answer piece by piece; `stream.result` holds the `GenerationResult` |
| `count_tokens` | `(messages, *, tools=None, tool_choice=None, parallel_tool_calls=None, response_format=None, thinking=False, return_audio=False, past_key_values=None, max_new_tokens=None)` | read-only mapping | Plan the context budget (including `tools` prompt overhead) without running the model |
| `capabilities` | property | read-only mapping | What this model supports and its limits |
| `max_concurrency` | property | `int` | Requests the model runs at the same time |
| `close` | `()` | `None` | Release the model; safe to call twice |
| `DynamicCache` | `()` | `DynamicCache` | An empty conversation cache, bound to a model on first use |
| `DynamicCache.query` | `()` | read-only mapping | Turns and context use of the cache |
| `DynamicCache.save` | `(path)` | read-only mapping | Save the conversation to a new folder |
| `DynamicCache.load` | `(path, model)` | `DynamicCache` | Restore a saved conversation for `model` |
| `DynamicCache.rebuild` | `(*, system=None, retain_from_turn)` | `DynamicCache` | A new cache with another system prompt and the turns from `retain_from_turn` on |
| `DynamicCache.reset` | `()` | `None` | Clear the conversation (including system prompt) without touching the NPU |
| `DynamicCache.close` | `()` | `None` | Release the cache; safe to call twice |

`Runtime`, `CpuOptions` and `PnpuOptions` are described in [Runtime](RUNTIME_API.md).

## Parameters

### `from_pretrained`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `model_file` | `str` or `os.PathLike` | required | local `.pnpu` path | Encrypted `.pnpu` model package path; unencrypted model files and tampered packages raise `InputError`. |
| `context_length` | `int` or `"auto"` | `"auto"` (8192) | 512 to model max | Context window in tokens. |
| `kv_cache_type` | `str` | `"auto"` (`"q8_0"`) | `"auto"`, `"q8_0"`, `"f16"` | KV cache precision. `"auto"` resolves to `"q8_0"`. |
| `runtime` | `Runtime` or `None` | `None` | | `None` uses the default hardware settings; see [Runtime](RUNTIME_API.md). Passing incompatible runtime options raises `UnsupportedFeatureError`. |
| `max_concurrency` | `int` | `1` | 1–64 | How many requests run at the same time on this one loaded model. With `1`, requests from several threads wait in order. With more, they interleave across slots on the NPU. |
| `async_init` | `bool` | `True` | | When `True`, enables parallel model initialization in memory (`load_threads` threads); pass `async_init=False` to load single-threaded. Non-bool values raise `InputError`. The active state is exposed in `model.capabilities["async_init"]`. |
| `load_threads` | `int` | `3` | 1–32 | Parallel initialization thread count when `async_init=True`. |

`model.capabilities` includes `"backend": "pnpu"`, `"model_format": "pnpu"`, `"lms_authorized": True`, `"kv_cache_type"`, `"htp_sessions"`, `"context_capacity"`, `"async_init"`, `"load_threads"`, and `"prefill_error_threshold_default": 0`.

### `generate` and `generate_stream`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `messages` | list of dicts | required | | Ordered `{"role", "content"}` messages: an optional first `system`, then `user`, `assistant` and `tool` turns, ending with `user` or `tool`. `content` is text, or a list of `{"type": "text", "text": ...}` items. Assistant messages may carry `"thinking"` (not re-fed to the model) and `"tool_calls"` (flat `{"id", "name", "arguments"}` or OpenAI nested format). Tool messages carry `role="tool"`, `"content"`, and optional `"tool_call_id"` / `"name"`. |
| `tools` | list of dicts or `None` | `None` | | OpenAI function tool definitions `[{"type": "function", "function": {"name", "description", "parameters"}}]` |
| `tool_choice` | `str`, dict or `None` | `None`: `"auto"` | | `"auto"`, `"none"`, `"required"`, or `{"type": "function", "function": {"name": "..."}}` |
| `parallel_tool_calls` | `bool` or `None` | `None`: `True` | | Allow multiple tool calls in one turn (`False` stops after the first call) |
| `response_format` | dict or `None` | `None`: text | | `{"type": "text"}`, `{"type": "json_object"}`, or `{"type": "json_schema", "json_schema": {"name": "...", "schema": {...}}}` (grammar-constrained) |
| `max_new_tokens` | `int` or `None` | `None`: no limit | ≥ 1 tokens | The answer (with its thinking) stops after this many tokens with `finish_reason="length"`. Without a limit it runs to the end of the answer, or until the context is full (`finish_reason="length"`). |
| `do_sample` | `bool` or `None` | `None`: greedy | | `True` samples with the values below; greedy always picks the most likely token |
| `temperature` | `float` or `None` | `None`: 1.0 | > 0 | Needs `do_sample=True` |
| `top_p` | `float` or `None` | `None`: 1.0 | (0, 1] | Needs `do_sample=True` |
| `top_k` | `int` or `None` | `None`: 0 (off) | ≥ 0 | Needs `do_sample=True` |
| `repetition_penalty` | `float` or `None` | `None`: 1.0 (off) | > 0 | Lowers tokens already in the window; also works with greedy decoding |
| `presence_penalty` | `float` or `None` | `None`: 0 (off) | −2 to 2 | OpenAI meaning: lowers tokens the answer already used, once; also works with greedy decoding |
| `frequency_penalty` | `float` or `None` | `None`: 0 (off) | −2 to 2 | OpenAI meaning: lowers tokens by how often the answer used them; also works with greedy decoding |
| `seed` | `int` or `None` | `None`: 42 | 32-bit signed integer | Random seed of this request; the same seed and input give the same answer, also with `max_concurrency` above 1. No effect on greedy decoding |
| `prefill_error_threshold` | `int` or `None` | `None`: `0` | 0–99 | Per-request adaptive prefill error threshold (%). `0` disables residual compensation for maximum prefill speed; `1..99` enables adaptive precision (e.g. `10` or `20` for high-precision tasks). Resets to `0` when omitted or `None`. |
| `thinking` | `bool` | `False` | | `True` lets the model reason first; the reasoning is in `result.thinking`, the answer in `result.text` |
| `return_audio` | `bool` | `False` | | This model answers in text; `True` raises `UnsupportedFeatureError` |
| `past_key_values` | `DynamicCache` or `None` | `None` | | Continue a conversation; see [Advanced](#advanced) |

The SDK defaults above (greedy decoding, no length limit) are the same for every Pandora LM SDK. Recommended sampling settings of Qwen3-4B from [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) (`README.md` Best Practices and `generation_config.json`, recorded in `models.json` under `recommended_generation`) are passed explicitly with `do_sample=True` in every example:

| Mode | `temperature` | `top_p` | `top_k` |
| --- | --- | --- | --- |
| Non-Thinking (`thinking=False`, `default`) | 0.7 | 0.8 | 20 |
| Thinking (`thinking=True`, `thinking`) | 0.6 | 0.95 | 20 |

Upstream does not fix `repetition_penalty` or `presence_penalty` by default; if endless repetition occurs, upstream suggests tuning `presence_penalty` between `0` and `2` (for example `1.5`).

The penalties look at the last 64 tokens of the request: its whole input as the chat template renders it (system prompt, earlier turns in the cache, this message), then the answer. `repetition_penalty` counts all of them, `presence_penalty` and `frequency_penalty` only the answer's. Every request starts from its own settings and seed; nothing carries over from an earlier one.

Giving `temperature`, `top_p` or `top_k` without `do_sample=True` raises `InputError`. Text that contains the chat template's control tokens (for example `<|im_start|>`) raises `InputError`.

### `count_tokens`

Takes the same `messages`, `tools`, `tool_choice`, `parallel_tool_calls`, `response_format`, `thinking`, `past_key_values` and `max_new_tokens` as `generate`, runs nothing and leaves the cache unchanged. It returns `fits`, `input_tokens`, `cached_tokens`, `new_prefill_tokens`, `reserved_output_tokens`, `context_capacity` and `context_usable_tokens`. `fits=False` means the request would not fit into the configured context window (default 8,192 tokens).

## Results and cleanup

### `GenerationResult`

| Field | Type | Meaning |
| --- | --- | --- |
| `text` | `str` | The answer, without the thinking |
| `thinking` | `str` | The reasoning with `thinking=True`, otherwise `""` |
| `audio` | `None` | Always `None` |
| `tool_calls` | `tuple[dict, ...]` | Parsed tool calls in flat format `({"id": str, "name": str, "arguments": str}, ...)`; empty tuple `()` when none |
| `finish_reason` | `str` | `"stop"` (end of the answer), `"tool_calls"` (one or more tool calls emitted), `"length"` (`max_new_tokens` reached or the context is full) or `"cancelled"` (stream closed early) |
| `statistics` | read-only mapping | `context_tokens`, `cached_tokens`, `new_prefill_tokens`, `generated_tokens`, `lm_ttft_ms`, `prefill_tokens_per_second`, `decode_tokens_per_second`, `queue_ms`, `total_native_request_ms`, `context_capacity`, `context_usable_tokens`, `prefill_error_threshold` |

### `GenerationUpdate`

| Field | Type | Meaning |
| --- | --- | --- |
| `delta`, `text` | `str` | Answer text added by this update, and all answer text so far |
| `thinking_delta`, `thinking` | `str` | Reasoning added by this update, and all reasoning so far |
| `audio_delta` | `None` | Always `None` |
| `tool_call_deltas` | `tuple[dict, ...]` | Streaming tool call increments `({"index": int, "id": str, "name": str, "arguments": str}, ...)` |
| `finish_reason` | `str` or `None` | Set only on the last update |

### Errors

Every error is a `Qwen3Error` with a `category` attribute.

| Exception | When |
| --- | --- |
| `InputError` (also a `ValueError`) | Invalid messages, parameters, unencrypted or tampered `.pnpu` package; the conversation does not fit (`code == "context_length_exceeded"`); a cache used with another model |
| `UnsupportedFeatureError` | `return_audio=True`, image, audio or video content, or unsupported Runtime options / NPU device |
| `BusyError` | A cache already has an active request; closing a model with active requests or streams |
| `ClosedError` | Using a closed model, cache or stream, or one inherited through `fork()` |
| `ResourceError` | Missing or unreadable model file, or a snapshot that cannot be read or written |
| `AuthorizationError` | The device is not activated (`sudo lms check`) |
| `BackendError` | The NPU backend failed |
| `InternalError` | Unexpected internal state |

### Lifecycle

Load the model once and reuse it. `generate()` returns when the answer is complete. `generate_stream()` returns a stream: iterate it, or call `close()` to stop early; the result then has `finish_reason="cancelled"` and keeps what was delivered. Use the stream in a `with` block so it is closed in any case; a stream dropped without `close()` is cancelled and released when it is garbage-collected. Close in this order: streams, caches, the model, then a Runtime you created. `model.close()` automatically closes any remaining idle caches bound to the model, and raises `BusyError` while streams or requests are still active.

```python
with LanguageModel.from_pretrained("models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu") as model:
    with model.generate_stream([{"role": "user", "content": "Count from 1 to 100."}]) as stream:
        for update in stream:
            if len(update.text) > 40:
                break
    print(stream.result.finish_reason)  # cancelled
```

## Advanced

**Multi-turn conversations.** Without a cache every call stands alone: pass the whole conversation in `messages`. With `past_key_values=cache` the model keeps the conversation in its KV cache and each call sends only the new user message; the first call may also carry a system message and earlier turns. A turn that ends with `length` or `cancelled` stays in the cache with the part of the answer that was delivered; a failed turn is removed and the cache stays usable. `cache.query()` returns `turns`, `logical_history_tokens`, `system_tokens`, `turn_tokens` (each turn's token count from oldest to newest, with `system_tokens + sum(turn_tokens) == logical_history_tokens`), `context_capacity`, `context_usable_tokens`, `remaining_tokens` and `valid`; a new cache not yet used with a model reports `context_capacity`, `context_usable_tokens` and `remaining_tokens` as `None` (unknown). When the conversation is full, requests raise `InputError` with `code == "context_length_exceeded"`; the SDK never drops turns by itself. `cache.save(path)` writes a new folder and `DynamicCache.load(path, model)` restores it, also in another process. `cache.rebuild(system=..., retain_from_turn=N)` returns a new cache with a different system prompt (`None`: the default, which is empty) and the turns from `N` on. `cache.reset()` clears the conversation (including system prompt) immediately without touching the NPU and restores `valid=True`, so the next call starts a fresh turn or seeds a trimmed history; calling it while a request is active raises `BusyError`. See [02_multi_turn.py](../examples/python/02_multi_turn.py).

**Concurrent conversations.** With `max_concurrency=N`, up to N requests from different threads run at the same time, each with its own cache; one cache serves one request at a time. See [03_concurrency.py](../examples/python/03_concurrency.py).

**Parallel initialization.** `async_init=True` (default) loads the model in parallel using `load_threads` (default `3`); pass `async_init=False` for single-threaded initialization. Check `model.capabilities["async_init"]` and `model.capabilities["load_threads"]`. See [01_text_chat.py](../examples/python/01_text_chat.py).

**Tool calling and structured output.** `model.capabilities` reports `tools=True`, `parallel_tool_calls=True`, `tool_format="qwen3"`, and `response_format=("text", "json_object", "json_schema")`. Both work with `thinking=False` and `thinking=True` (reasoning runs unconstrained before `</think>`, after which tool/JSON grammar constraints engage). When `past_key_values=cache` is used and a turn ends with `finish_reason="tool_calls"`, the tool call is committed to the KV cache so the follow-up `role="tool"` turn reuses the cached prefix (`cached_tokens > 0`). Omitting `tools` and `response_format` adds zero overhead. See [04_tool_calling.py](../examples/python/04_tool_calling.py).

**Thinking.** With `thinking=True` the stream delivers the reasoning in `thinking_delta` first, then the answer in `delta`. See [01_text_chat.py](../examples/python/01_text_chat.py) (`--thinking`).

Hardware settings such as CPU affinity and the performance mode are in [Runtime](RUNTIME_API.md).
