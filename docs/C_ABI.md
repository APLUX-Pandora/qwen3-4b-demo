# C ABI

`sdk/include/qwen3_4b.h` · `sdk/lib/libqwen3_4b.so` · Load the encrypted Qwen3-4B `.pnpu` model and generate text answers, with an optional thinking mode, from ordered chat messages.

## Build and link

From the Demo root, compile against the shipped header and library; the library carries its PNPU runtime and loads the Hexagon DSP skeletons from `sdk/lib/pnpu/`:

```bash
runtime_dir=$(python -c "import pathlib,pandora_runtime; print(pathlib.Path(pandora_runtime.__file__).parent)")
cc -std=c99 -I sdk/include your_app.c -L sdk/lib -L"$runtime_dir" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -Wl,--as-needed -Wl,-rpath,"$runtime_dir" -lqwen3_4b -Wl,-rpath,'$ORIGIN/sdk/lib' -o your_app
```

The Runtime's C library comes from its wheel: install it first as in the [SDK installation](../sdk/README.md#install). A deployment without Python must put `libpandora_runtime.so.5` where the system loader finds it. `qwen3_4b.h` includes `pandora_runtime.h`, which is also in `sdk/include/`.

## Lifecycle

```text
q3_model_open ─┬─ q3_request_create → q3_request_execute / q3_request_execute_v2 → q3_request_result → q3_request_release
               ├─ q3_model_count
               ├─ q3_cache_create / q3_cache_load ─ (requests with "cache") ─ q3_cache_save / q3_cache_fork / q3_cache_reset ─ q3_cache_close
               └─ q3_model_close
```

All options, requests and results are UTF-8 JSON. Options use `q3_json_options` with `struct_size = sizeof(q3_json_options)` and `abi_version = Q3_ABI_VERSION`. Every function returns `Q3_OK` or an error code; a failed call changes nothing and can be retried after the cause is fixed. A failed request removes its turn from the cache, and the cache stays usable.

| JSON | Fields |
| --- | --- |
| Model options | `model_file` (required encrypted `.pnpu` path), `context_length` (`"auto"` = 8192 or int ≥ 512), `kv_cache_type` (`"auto"` = `"q8_0"`, `"q8_0"`, or `"f16"`), `async_init` (`bool`, default `true`), `load_threads` (int 1–32, default 3), `max_concurrency` (1–64, default 1). `libqwen3_4b.so` statically merges the host PNPU engine and loads the Hexagon DSP skeletons from `lib/pnpu/`. |
| Request | `messages`: ordered `{"role", "content"}` objects with `content` a UTF-8 string, an optional first `system`, then `user`, `assistant` and `tool` turns, ending with `user` or `tool`; assistant messages may add `"thinking"` and `"tool_calls"`; tool messages may add `"tool_call_id"` and `"name"`. Then `tools`, `tool_choice`, `parallel_tool_calls`, `response_format` (`text` / `json_object` / `json_schema`), `thinking`, `max_new_tokens`, `do_sample`, `temperature`, `top_p`, `top_k`, `repetition_penalty`, `presence_penalty`, `frequency_penalty`, `seed`, `prefill_error_threshold` (`int` 0–99, default `0`; `0` = maximum speed, `1..99` = adaptive precision error threshold %), `cache` (a cache handle). Omitted or `null` fields mean greedy decoding without a length limit and seed 42. |
| Update (`q3_request_execute`) | `{"delta": "...", "thinking_delta": "..."}` |
| Event (`q3_request_execute_v2`) | `{"type": "text_delta", "delta": "..."}`, `{"type": "reasoning_delta", "delta": "..."}`, or `{"type": "tool_call_delta", "index": 0, "id": "...", "name": "...", "arguments": "..."}` |
| Result | `text`, `thinking`, `tool_calls`, `finish_reason` (`"stop"`, `"tool_calls"`, `"length"`, `"cancelled"`), `statistics` |
| Error (`q3_last_error`) | `message`, `code`, `category`, `native_code`, `operation`, and `reason` such as `"context_length_exceeded"` |

## Functions

| Function | Purpose | Returns |
| --- | --- | --- |
| `q3_model_open(runtime, options, &model)` | Load the model; `runtime` may be `NULL` for the default settings | Status; model handle |
| `q3_model_query(model, &json)` | Capabilities and the Runtime settings in effect | Status; caller-owned JSON |
| `q3_model_count(model, request, &json)` | Count the tokens of a request without inference | Status; caller-owned JSON with `fits`, `input_tokens`, `cached_tokens`, `new_prefill_tokens`, `reserved_output_tokens`, `context_capacity`, `context_usable_tokens` |
| `q3_model_close(model)` | Release the model; `Q3_BUSY` while caches or requests are open | Status |
| `q3_cache_create(model, &cache)` | An empty conversation cache | Status; cache handle |
| `q3_cache_query(cache, &json)` | `turns`, `logical_history_tokens`, `system_tokens`, `turn_tokens`, `context_capacity`, `context_usable_tokens`, `remaining_tokens`, `valid` | Status; caller-owned JSON |
| `q3_cache_save(cache, {"path"}, &json)` | Save a cache with at least one turn to a new folder | Status; caller-owned JSON with `path`, `total_bytes`, `save_ms`, `history_tokens` |
| `q3_cache_load(model, {"path"}, &cache)` | Restore a saved cache | Status; cache handle |
| `q3_cache_fork(cache, {"system", "retain_from_turn"}, &cache)` | A new cache with another system prompt (`null`: the default) and the turns from `retain_from_turn` on | Status; cache handle |
| `q3_cache_reset(cache)` | Clear the conversation (including system prompt) and restore `valid` without touching the NPU | Status |
| `q3_cache_close(cache)` | Release the cache | Status |
| `q3_request_create(model, request, &request)` | Check and prepare a request | Status; request handle |
| `q3_request_execute(request, callback, user)` | Run the request on the calling thread until it ends; return nonzero from the callback to cancel | Status |
| `q3_request_execute_v2(request, event_cb, user)` | Structured-event variant: streams `text_delta`, `reasoning_delta` and `tool_call_delta` JSON events; return nonzero to cancel | Status |
| `q3_request_cancel(request)` | Stop a running request from another thread; it ends with `"cancelled"` | Status |
| `q3_request_result(request, &json)` | The result after execute | Status; caller-owned JSON |
| `q3_request_release(request)` | Release the request | Status |
| `q3_last_error()` | The last error of this thread | Borrowed JSON, `""` when none |
| `q3_buffer_free(json)` | Free a JSON buffer returned by the SDK | — |

## Error codes

| Code | Meaning | What the caller should do |
| --- | --- | --- |
| `Q3_OK` (0) | Success | — |
| `Q3_INPUT` (1) | Invalid options, messages, parameters, unencrypted/tampered `.pnpu` package, or context overflow (`reason` `"context_length_exceeded"`) | Fix the input; start a new conversation or rebuild the cache with fewer turns |
| `Q3_UNSUPPORTED` (2) | A feature or Runtime option this SDK does not offer | Remove the unsupported field or option |
| `Q3_BUSY` (3) | The cache already runs a request, or the model still has open caches or requests | Wait for the request, or close them first |
| `Q3_CLOSED` (4) | The handle is closed, or was inherited through `fork()` | Use a live handle in this process |
| `Q3_RESOURCE` (5) | Missing or unreadable model file, or a snapshot that cannot be read or written | Check the file or snapshot path |
| `Q3_AUTHORIZATION` (6) | The device is not activated | Run `sudo lms check` |
| `Q3_BACKEND` (7) | The NPU backend failed | Retry; reload the model if it persists |
| `Q3_INTERNAL` (8) | Unexpected internal state | Report it with the error JSON |

## Threads and ownership

Handles are thread-safe. Several threads may run requests on one model at the same time; with `max_concurrency` 1 they wait in order, with more they share the NPU. One cache runs one request at a time. The update callback runs on a model thread and borrows its data only during the call; do not call blocking model, cache or request functions from it. JSON returned through `char**` belongs to the caller: free it with `q3_buffer_free`. `q3_last_error()` returns thread-local text that is valid until the next call on the same thread. Initialize handle outputs to 0 and `char**` outputs to `NULL`. Close requests and caches before the model, and the model before a Runtime you created.

## Example

A complete program is in [examples/c/text_chat.c](../examples/c/text_chat.c).
