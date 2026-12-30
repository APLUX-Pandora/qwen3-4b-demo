#ifndef QWEN3_4B_H
#define QWEN3_4B_H
#include <stdint.h>
#include <stddef.h>
#include "pandora_runtime.h"
#ifdef __cplusplus
extern "C" {
#endif
#define Q3_SDK_VERSION "2.0.0"
#define Q3_ABI_VERSION 1u
typedef uint64_t q3_handle;
/* UTF-8 JSON text. Set struct_size to sizeof(q3_json_options) and abi_version to Q3_ABI_VERSION. */
typedef struct {uint32_t struct_size;uint32_t abi_version;const char* data;uint64_t size;} q3_json_options;
/* One streaming update as a JSON object {"delta":"...","thinking_delta":"..."}. */
typedef int32_t (*q3_update_callback)(const char* json,uint64_t size,void* user);
/* One structured v2 streaming event as a JSON object:
   {"type":"text_delta","delta":"..."}, {"type":"reasoning_delta","delta":"..."}, or
   {"type":"tool_call_delta","index":0,"id":"...","name":"...","arguments":"..."}. */
typedef int32_t (*q3_event_callback)(const char* event_json,uint64_t size,void* user);
/* Status codes. Each one is an error category of the Python SDK. */
enum {Q3_OK=0,Q3_INPUT=1,Q3_UNSUPPORTED=2,Q3_BUSY=3,Q3_CLOSED=4,Q3_RESOURCE=5,
      Q3_AUTHORIZATION=6,Q3_BACKEND=7,Q3_INTERNAL=8};
/* Initialize handle outputs to 0 and char** outputs to NULL before calling.
   Failure leaves them unchanged. Success transfers ownership: close models with
   q3_model_close, caches with q3_cache_close, release requests with
   q3_request_release and free JSON buffers with q3_buffer_free.
   Handles and callbacks belong to one process; calls after fork return Q3_CLOSED. */

/* Options: {"model_file": "..." (required encrypted .pnpu path),
   "context_length": "auto"|int (default "auto" -> 8192),
   "kv_cache_type": "auto"|"q8_0"|"f16" (default "auto" -> "q8_0"),
   "max_concurrency": 1, "async_init": true, "load_threads": 3}. Pass NULL for the default Runtime.
   A supplied Runtime stays valid until open returns; the model holds its own reference. */
int32_t q3_model_open(const pandora_runtime_t*,const q3_json_options*,q3_handle*);
/* Capabilities, model facts and the Runtime settings in effect, as caller-owned JSON. */
int32_t q3_model_query(q3_handle,char**);
/* Fails with Q3_BUSY while caches or requests of the model are open. */
int32_t q3_model_close(q3_handle);
/* Count tokens of a request JSON (same fields as q3_request_create) without inference.
   Returns caller-owned JSON with fits, input_tokens, cached_tokens, new_prefill_tokens,
   context_capacity, context_usable_tokens and reserved_output_tokens. Leaves caches unchanged. */
int32_t q3_model_count(q3_handle,const q3_json_options*,char**);

/* A cache keeps one conversation of one model across requests. */
int32_t q3_cache_create(q3_handle model,q3_handle* cache);
/* Idle cache: turns, logical_history_tokens, system_tokens, turn_tokens, context_capacity,
   context_usable_tokens, remaining_tokens and valid, as caller-owned JSON. */
int32_t q3_cache_query(q3_handle cache,char**);
/* Options {"path": "..."}: save writes a new directory (an existing path is refused) and
   needs a completed turn; it returns caller-owned JSON with path, total_bytes, save_ms and
   history_tokens. Load returns a new cache bound to the model. A missing or unreadable
   directory returns Q3_RESOURCE. */
int32_t q3_cache_save(q3_handle cache,const q3_json_options*,char**);
int32_t q3_cache_load(q3_handle model,const q3_json_options*,q3_handle*);
/* Options {"system": null or "...", "retain_from_turn": N}: a new cache with the replacement
   system prompt (null: the default) and the turns from N on (N equal to the turn count keeps
   none). The source cache stays as it is. */
int32_t q3_cache_fork(q3_handle cache,const q3_json_options*,q3_handle*);
/* Clears the conversation (including system prompt) and resets valid to true, without
   touching the NPU. Fails with Q3_BUSY while a request or operation uses this cache. */
int32_t q3_cache_reset(q3_handle cache);
int32_t q3_cache_close(q3_handle cache);

/* Request JSON: {"messages":[{"role":"system|user|assistant|tool","content":"...",
   "thinking":"..." (assistant only, optional), "tool_calls":[...] (assistant only, optional),
   "tool_call_id":"..." (tool only, optional), "name":"..." (tool only, optional)}],
   "thinking": false, "max_new_tokens": null, "do_sample": null, "temperature": null,
   "top_p": null, "top_k": null, "repetition_penalty": null, "presence_penalty": null,
   "frequency_penalty": null, "seed": null, "prefill_error_threshold": null (0..99, default 0),
   "tools": null, "tool_choice": null, "parallel_tool_calls": null, "response_format": null,
   "cache": <cache handle, optional>}.
   Omitted or null sampling fields mean greedy decoding without a length limit; seed 42. */
int32_t q3_request_create(q3_handle model,const q3_json_options*,q3_handle*);
/* Runs the request on the calling thread until it ends. The callback runs on a model
   thread and borrows its data only for the call; return nonzero to cancel. Do not call
   blocking model, cache or request functions from the callback. */
int32_t q3_request_execute(q3_handle,q3_update_callback,void*);
/* Structured-event variant of q3_request_execute: emits text_delta, reasoning_delta
   and tool_call_delta JSON events. Return nonzero from the callback to cancel. */
int32_t q3_request_execute_v2(q3_handle,q3_event_callback,void*);
/* Thread-safe; the running execute returns with finish_reason "cancelled". */
int32_t q3_request_cancel(q3_handle);
/* After execute: caller-owned JSON with text, thinking, tool_calls, finish_reason and statistics. */
int32_t q3_request_result(q3_handle,char**);
int32_t q3_request_release(q3_handle);

/* Borrowed thread-local JSON object after a failure, "" when none: message, code (status
   above), category, native_code (0 if none), operation and reason (for example
   "context_length_exceeded"). Copy it before the next call
   on this thread; do not free it. */
const char* q3_last_error(void);
void q3_buffer_free(void*);
#ifdef __cplusplus
}
#endif
#endif
