"""LanguageModel and DynamicCache over the native Qwen3-4B C ABI."""
from collections.abc import Mapping
import ctypes as C
from contextlib import nullcontext
from dataclasses import dataclass, field
import json
import math
import os
import queue
import threading
import weakref
from types import MappingProxyType

from ._errors import BY_STATUS, BusyError, ClosedError, InputError, InternalError, UnsupportedFeatureError
from ._native import library
from ._runtime import Runtime

_ABI_VERSION = 1
_GENERATION_PARAMETERS = ("max_new_tokens", "do_sample", "temperature", "top_p", "top_k", "repetition_penalty",
                          "presence_penalty", "frequency_penalty", "seed")


def _freeze(value):
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(v) for v in value)
    return value


@dataclass(frozen=True)
class GenerationResult:
    """One finished request. `text` is the answer without thinking."""
    text: str
    thinking: str
    audio: object
    finish_reason: str
    statistics: Mapping = field(default_factory=dict, repr=False)
    tool_calls: tuple = ()


@dataclass(frozen=True)
class GenerationUpdate:
    """One streaming step. The last update carries finish_reason."""
    delta: str
    text: str
    thinking_delta: str = ""
    thinking: str = ""
    audio_delta: object = None
    finish_reason: object = None
    tool_call_deltas: tuple = ()


class _Options(C.Structure):
    _fields_ = [("struct_size", C.c_uint32), ("abi_version", C.c_uint32), ("data", C.c_char_p), ("size", C.c_uint64)]


_Callback = C.CFUNCTYPE(C.c_int32, C.c_void_p, C.c_uint64, C.c_void_p)


class _Native:
    _instance = None
    _lock = threading.Lock()

    @classmethod
    def get(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def __init__(self):
        self.lib = lib = library()
        H, O, P = C.c_uint64, C.POINTER(_Options), C.POINTER(C.c_void_p)
        signatures = {
            "model_open": [C.c_void_p, O, C.POINTER(H)], "model_query": [H, P], "model_close": [H],
            "model_count": [H, O, P], "cache_create": [H, C.POINTER(H)], "cache_query": [H, P],
            "cache_save": [H, O, P], "cache_load": [H, O, C.POINTER(H)], "cache_fork": [H, O, C.POINTER(H)],
            "cache_reset": [H], "cache_close": [H], "request_create": [H, O, C.POINTER(H)],
            "request_execute": [H, _Callback, C.c_void_p], "request_execute_v2": [H, _Callback, C.c_void_p],
            "request_cancel": [H], "request_result": [H, P],
            "request_release": [H],
        }
        for name, args in signatures.items():
            f = getattr(lib, "q3_" + name)
            f.argtypes, f.restype = args, C.c_int32
        lib.q3_last_error.argtypes, lib.q3_last_error.restype = [], C.c_char_p
        lib.q3_buffer_free.argtypes, lib.q3_buffer_free.restype = [C.c_void_p], None

    def call(self, name, *args):
        rc = getattr(self.lib, "q3_" + name)(*args)
        if rc:
            raw = self.lib.q3_last_error()
            try:
                data = json.loads(raw.decode("utf-8")) if raw else {}
            except ValueError:
                data = {}
            cls = BY_STATUS.get(rc, InternalError)
            raise cls(data.get("message", "Native call failed"), native_code=data.get("native_code", 0),
                      operation=data.get("operation") or name, code=data.get("reason"))

    @staticmethod
    def options(values):
        try:
            data = json.dumps(values, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError, UnicodeError) as exc:
            raise InputError("Invalid request encoding") from exc
        return _Options(C.sizeof(_Options), _ABI_VERSION, data, len(data)), data

    def handle(self, name, values, *prefix):
        out = C.c_uint64()
        if values is None:
            self.call(name, *prefix, C.byref(out))
        else:
            opts, _keep = self.options(values)
            self.call(name, *prefix, C.byref(opts), C.byref(out))
        return out.value

    def json(self, name, *prefix, values=None):
        out = C.c_void_p()
        try:
            if values is None:
                self.call(name, *prefix, C.byref(out))
            else:
                opts, _keep = self.options(values)
                self.call(name, *prefix, C.byref(opts), C.byref(out))
            return json.loads(C.string_at(out).decode("utf-8"))
        finally:
            if out.value:
                self.lib.q3_buffer_free(out)


def _local_path(path, label):
    try:
        value = os.fspath(path)
        if not isinstance(value, str) or not value or "://" in value or "\0" in value:
            raise ValueError(label)
        value.encode("utf-8")
    except (TypeError, ValueError) as error:
        raise InputError(f"Expected a nonempty local {label} path") from error
    return value


def _messages(messages):
    if not isinstance(messages, (list, tuple)) or not messages:
        raise InputError("messages must be a nonempty ordered sequence")
    result = []
    for message in messages:
        if not isinstance(message, Mapping) or "role" not in message:
            raise InputError("Expected role/content messages")
        role = message["role"]
        has_tool_calls = role == "assistant" and message.get("tool_calls") is not None
        if "content" not in message and not has_tool_calls:
            raise InputError("Expected role/content messages")
        extra = set(message) - {"role", "content"}
        allowed_extra = {"thinking", "tool_calls"} if role == "assistant" else (
            {"tool_call_id", "name"} if role == "tool" else set()
        )
        if extra - allowed_extra:
            raise InputError("Expected role/content messages")
        content = message.get("content")
        if content is None and has_tool_calls:
            content = ""
        if isinstance(content, (list, tuple)):
            texts = []
            for part in content:
                if not isinstance(part, Mapping) or "type" not in part:
                    raise InputError("Expected a typed content item")
                if part["type"] in ("image", "audio", "video"):
                    raise UnsupportedFeatureError(f"{part['type'].capitalize()} input is not delivered by this model")
                if part["type"] != "text" or set(part) != {"type", "text"} or not isinstance(part["text"], str):
                    raise InputError("Expected type and its matching text field")
                texts.append(part["text"])
            content = "".join(texts)
        if not isinstance(content, str):
            raise InputError("Expected text or ordered typed content")
        item = {"role": role, "content": content}
        if "thinking" in message:
            if message["thinking"] is not None and not isinstance(message["thinking"], str):
                raise InputError("Assistant thinking must be a string")
            item["thinking"] = message["thinking"]
        if "tool_calls" in message and message["tool_calls"] is not None:
            if not isinstance(message["tool_calls"], (list, tuple)):
                raise InputError("assistant.tool_calls must be a sequence")
            item["tool_calls"] = list(message["tool_calls"])
        if "tool_call_id" in message and message["tool_call_id"] is not None:
            if not isinstance(message["tool_call_id"], str):
                raise InputError("tool_call_id must be a string")
            item["tool_call_id"] = message["tool_call_id"]
        if "name" in message and message["name"] is not None:
            if not isinstance(message["name"], str):
                raise InputError("tool name must be a string")
            item["name"] = message["name"]
        result.append(item)
    return result


def _tool_options(tools, tool_choice, parallel_tool_calls, response_format):
    out = {}
    if tools is not None:
        if not isinstance(tools, (list, tuple)):
            raise InputError("tools must be a sequence of function tool definitions")
        out["tools"] = list(tools)
    if tool_choice is not None:
        if not isinstance(tool_choice, (str, Mapping)):
            raise InputError("tool_choice must be a string or mapping")
        out["tool_choice"] = dict(tool_choice) if isinstance(tool_choice, Mapping) else tool_choice
    if parallel_tool_calls is not None:
        if type(parallel_tool_calls) is not bool:
            raise InputError("parallel_tool_calls must be a bool")
        out["parallel_tool_calls"] = parallel_tool_calls
    if response_format is not None:
        if not isinstance(response_format, Mapping) or not isinstance(response_format.get("type"), str):
            raise InputError("response_format must be a mapping with a string 'type'")
        rf_type = response_format["type"]
        if rf_type not in ("text", "json_object", "json_schema"):
            raise UnsupportedFeatureError(f"Unsupported response_format type: {rf_type}")
        out["response_format"] = dict(response_format)
    return out


def _sampling(max_new_tokens, do_sample, temperature, top_p, top_k, repetition_penalty, presence_penalty,
              frequency_penalty, seed, thinking, return_audio):
    if return_audio is not False:
        raise UnsupportedFeatureError("Speech output is not delivered by this model")
    if type(thinking) is not bool:
        raise InputError("thinking must be a bool")
    if do_sample is not None and type(do_sample) is not bool:
        raise InputError("do_sample must be bool")
    if not do_sample and any(v is not None for v in (temperature, top_p, top_k)):
        raise InputError("temperature/top_p/top_k require do_sample=True for this call")
    if max_new_tokens is not None and (type(max_new_tokens) is not int or not 0 < max_new_tokens < 2**31):
        raise InputError("max_new_tokens must be a positive integer")
    for name, value in (("temperature", temperature), ("top_p", top_p), ("repetition_penalty", repetition_penalty)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                  or not math.isfinite(value) or value <= 0):
            raise InputError("Invalid " + name)
    if top_p is not None and top_p > 1:
        raise InputError("top_p must be in (0,1]")
    if top_k is not None and (type(top_k) is not int or not 0 <= top_k < 2**31):
        raise InputError("top_k must be a nonnegative int32")
    for name, value in (("presence_penalty", presence_penalty), ("frequency_penalty", frequency_penalty)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                  or not math.isfinite(value) or not -2 <= value <= 2):
            raise InputError(name + " must be in [-2,2]")
    if seed is not None and (type(seed) is not int or not -2**31 <= seed < 2**31):
        raise InputError("seed must be a 32-bit signed integer")
    values = {"thinking": thinking}
    for name, value in (("max_new_tokens", max_new_tokens), ("do_sample", do_sample), ("temperature", temperature),
                        ("top_p", top_p), ("top_k", top_k), ("repetition_penalty", repetition_penalty),
                        ("presence_penalty", presence_penalty), ("frequency_penalty", frequency_penalty), ("seed", seed)):
        if value is not None:
            values[name] = value
    return values


class DynamicCache:
    """One conversation's KV cache, bound to the first model that uses it and to this process."""

    def __init__(self):
        self._pid = os.getpid()
        self._lock = threading.RLock()
        self._model = None
        self._handle = 0
        self._closed = self._active = False

    def _check(self):
        if self._pid != os.getpid():
            raise ClosedError("Cache inherited after fork")
        if self._closed:
            raise ClosedError("Cache is closed")

    def _acquire(self, model, *, bind=True):
        with self._lock:
            self._check()
            if self._active:
                raise BusyError("Cache already has an active operation")
            if self._model is not None and self._model is not model:
                raise InputError("Cache belongs to another model instance")
            if not self._handle and bind:
                self._handle = model._native.handle("cache_create", None, model._handle)
                self._model = model
                model._register_cache(self)
            self._active = True
            return self._handle

    def _release(self):
        with self._lock:
            self._active = False

    @classmethod
    def _wrap(cls, model, handle):
        obj = cls()
        obj._model, obj._handle = model, handle
        model._register_cache(obj)
        return obj

    def query(self):
        """Return turns, logical_history_tokens, system_tokens, turn_tokens, context_capacity,
        context_usable_tokens, remaining_tokens and valid as an immutable mapping."""
        with self._lock:
            self._check()
            if self._active:
                raise BusyError("Cache has an active operation")
            if not self._handle:
                # Not bound to a model yet: capacities are unknown until the first turn.
                return _freeze({"turns": 0, "logical_history_tokens": 0, "system_tokens": 0, "turn_tokens": (),
                                "context_capacity": None, "context_usable_tokens": None, "remaining_tokens": None,
                                "valid": True})
            self._model._check()
            return _freeze(self._model._native.json("cache_query", self._handle))

    def reset(self):
        """Clear the conversation (including system prompt) without touching the NPU."""
        with self._lock:
            self._check()
            if self._active:
                raise BusyError("Cache has an active operation")
            if not self._handle:
                return
            self._model._check()
            self._model._native.call("cache_reset", self._handle)

    def save(self, path):
        """Save a cache with at least one completed turn to a new local directory."""
        with self._lock:
            self._check()
            if self._active:
                raise BusyError("Cache has an active operation")
            if not self._handle:
                raise InputError("A completed cache turn is required")
            self._model._check()
            saved = self._model._native.json("cache_save", self._handle, values={"path": _local_path(path, "snapshot")})
            return _freeze({k: saved[k] for k in ("path", "total_bytes", "save_ms", "history_tokens")})

    @classmethod
    def load(cls, path, model):
        """Restore a snapshot saved by this SDK into a new cache bound to `model`."""
        if not isinstance(model, LanguageModel):
            raise InputError("Expected this SDK's LanguageModel")
        model._check()
        handle = model._native.handle("cache_load", {"path": _local_path(path, "snapshot")}, model._handle)
        return cls._wrap(model, handle)

    def rebuild(self, *, system=None, retain_from_turn):
        """Return a new cache: the given system prompt (None: the default) and the turns from
        `retain_from_turn` on. This cache stays unchanged."""
        with self._lock:
            self._check()
            if self._active:
                raise BusyError("Cache has an active operation")
            if not self._handle:
                raise InputError("A completed bound cache is required")
            if system is not None and not isinstance(system, str):
                raise InputError("system must be text or None")
            if type(retain_from_turn) is not int or retain_from_turn < 0:
                raise InputError("Expected a nonnegative turn index")
            self._model._check()
            handle = self._model._native.handle("cache_fork", {"system": system, "retain_from_turn": retain_from_turn},
                                                self._handle)
            return DynamicCache._wrap(self._model, handle)

    def close(self):
        with self._lock:
            if self._pid != os.getpid():
                raise ClosedError("Cache inherited after fork")
            if self._active:
                raise BusyError("Close the active stream before its cache")
            if self._closed:
                return
            if self._handle:
                self._model._native.call("cache_close", self._handle)
                self._handle = 0
            self._closed = True

    def __enter__(self):
        self._check()
        return self

    def __exit__(self, *_):
        self.close()

    def __del__(self):
        try:
            if not self._closed and self._handle and self._pid == os.getpid() and not self._active:
                self._model._native.call("cache_close", self._handle)
        except BaseException:
            pass


class LanguageModel:
    """Qwen3-4B on the Qualcomm NPU."""

    def __init__(self):
        raise TypeError("Use LanguageModel.from_pretrained")

    @classmethod
    def from_pretrained(cls, model_file, *, context_length="auto", kv_cache_type="auto",
                        runtime=None, max_concurrency=1, async_init=True, load_threads=3):
        if model_file is None:
            raise InputError(
                "model_file is required (e.g. models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu)"
            )
        if runtime is not None and not isinstance(runtime, Runtime):
            raise InputError("runtime must be a pandora_runtime Runtime")
        if runtime is not None:
            rt_kind = getattr(runtime, "_backend_kind", None)
            if rt_kind == "qnn":
                raise UnsupportedFeatureError(
                    "QnnOptions cannot be used with this PNPU SDK; pass PnpuOptions or default Runtime()"
                )
        if type(max_concurrency) is not int or not 1 <= max_concurrency <= 64:
            raise InputError("max_concurrency must be an integer in [1, 64]")
        if type(async_init) is not bool:
            raise InputError("async_init must be a bool")
        if type(load_threads) is not int or not 1 <= load_threads <= 32:
            raise InputError("load_threads must be an integer in [1, 32]")
        if context_length != "auto":
            if type(context_length) is not int or not 512 <= context_length <= 131072:
                raise InputError('context_length must be "auto" or an integer >= 512')
        if not isinstance(kv_cache_type, str) or kv_cache_type not in ("auto", "q8_0", "f16"):
            raise InputError('kv_cache_type must be "auto", "q8_0", or "f16"')
        values = {
            "model_file": _local_path(model_file, "model file"),
            "context_length": context_length,
            "kv_cache_type": kv_cache_type,
            "max_concurrency": max_concurrency,
            "async_init": async_init,
            "load_threads": load_threads,
        }
        obj = object.__new__(cls)
        obj._pid, obj._closed, obj._handle = os.getpid(), True, 0
        obj._lock = threading.Lock()
        obj._caches_lock = threading.Lock()
        obj._caches = weakref.WeakSet()
        obj._native = _Native.get()
        with (nullcontext() if runtime is None else runtime.borrow_handle()) as native_runtime:
            obj._handle = obj._native.handle("model_open", values, native_runtime)
        obj._closed = False
        try:
            obj._capabilities = _freeze(obj._native.json("model_query", obj._handle))
        except BaseException:
            obj.close()
            raise
        return obj

    def _check(self):
        if self._pid != os.getpid():
            raise ClosedError("Model inherited after fork")
        if self._closed:
            raise ClosedError("Model is closed")

    @property
    def capabilities(self):
        self._check()
        return self._capabilities

    @property
    def max_concurrency(self):
        return self.capabilities["max_concurrency"]

    def _request(self, messages, options, past_key_values):
        self._check()
        values = dict(options, messages=_messages(messages))
        if past_key_values is not None and not isinstance(past_key_values, DynamicCache):
            raise InputError("past_key_values must be this SDK's DynamicCache")
        return values

    def generate(self, messages, *, tools=None, tool_choice=None, parallel_tool_calls=None, response_format=None,
                 max_new_tokens=None, do_sample=None, temperature=None, top_p=None, top_k=None,
                 repetition_penalty=None, presence_penalty=None, frequency_penalty=None, seed=None,
                 prefill_error_threshold=None, thinking=False, return_audio=False, past_key_values=None):
        with self.generate_stream(messages, tools=tools, tool_choice=tool_choice,
                                  parallel_tool_calls=parallel_tool_calls, response_format=response_format,
                                  max_new_tokens=max_new_tokens, do_sample=do_sample,
                                  temperature=temperature, top_p=top_p, top_k=top_k,
                                  repetition_penalty=repetition_penalty, presence_penalty=presence_penalty,
                                  frequency_penalty=frequency_penalty, seed=seed,
                                  prefill_error_threshold=prefill_error_threshold, thinking=thinking,
                                  return_audio=return_audio, past_key_values=past_key_values) as stream:
            for _ in stream:
                pass
            return stream.result

    def generate_stream(self, messages, *, tools=None, tool_choice=None, parallel_tool_calls=None,
                        response_format=None, max_new_tokens=None, do_sample=None, temperature=None, top_p=None,
                        top_k=None, repetition_penalty=None, presence_penalty=None, frequency_penalty=None,
                        seed=None, prefill_error_threshold=None, thinking=False, return_audio=False,
                        past_key_values=None):
        self._check()
        options = _sampling(max_new_tokens, do_sample, temperature, top_p, top_k, repetition_penalty, presence_penalty,
                            frequency_penalty, seed, thinking, return_audio)
        if prefill_error_threshold is not None:
            if type(prefill_error_threshold) is not int or not 0 <= prefill_error_threshold <= 99:
                raise InputError("prefill_error_threshold must be an integer in [0, 99]")
            options["prefill_error_threshold"] = prefill_error_threshold
        options.update(_tool_options(tools, tool_choice, parallel_tool_calls, response_format))
        values = self._request(messages, options, past_key_values)
        cache = past_key_values
        if cache is not None:
            values["cache"] = cache._acquire(self)
        try:
            handle = self._native.handle("request_create", values, self._handle)
        except BaseException:
            if cache is not None:
                cache._release()
            raise
        return _GenerationStream(self, handle, cache)

    def count_tokens(self, messages, *, tools=None, tool_choice=None, parallel_tool_calls=None, response_format=None,
                     thinking=False, return_audio=False, past_key_values=None, max_new_tokens=None):
        """Count the tokens a request would use, without inference and without changing the cache."""
        options = _sampling(max_new_tokens, None, None, None, None, None, None, None, None, thinking, return_audio)
        options.update(_tool_options(tools, tool_choice, parallel_tool_calls, response_format))
        values = self._request(messages, options, past_key_values)
        cache = past_key_values
        if cache is not None:
            handle = cache._acquire(self, bind=False)
            if handle:
                values["cache"] = handle
        try:
            return _freeze(self._native.json("model_count", self._handle, values=values))
        finally:
            if cache is not None:
                cache._release()

    def _register_cache(self, cache):
        with self._caches_lock:
            self._caches.add(cache)

    def close(self):
        if self._pid != os.getpid():
            raise ClosedError("Model inherited after fork")
        with self._lock:
            if not self._closed:
                with self._caches_lock:
                    caches = list(self._caches)
                for cache in caches:
                    with cache._lock:
                        if not cache._closed and cache._active:
                            raise BusyError("Close active streams before closing the model")
                for cache in caches:
                    cache.close()
                self._native.call("model_close", self._handle)
                self._closed = True

    def __enter__(self):
        self._check()
        return self

    def __exit__(self, *_):
        self.close()


class _Request:
    """A native request and what its worker thread needs. The thread holds only this object, never the
    stream, so a stream dropped without close() can be collected; its finalizer cancels the request,
    and the request and its cache are released once the thread ends."""

    def __init__(self, native, handle, cache):
        self.native, self.handle, self.cache = native, handle, cache
        self.queue = queue.Queue()
        self.done = threading.Event()
        self.lock = threading.RLock()
        self.thread = None
        self.error = self.result = None
        self.finished = self.abandoned = False

        @_Callback
        def callback(data, size, _user):
            try:
                self.queue.put(json.loads(C.string_at(data, size).decode("utf-8")))
                return 1 if self.abandoned else 0
            except BaseException as exc:  # the request stops; the error is raised to the reader
                self.error = exc
                return 1

        self.callback = callback

    def release(self):
        """Release the native request and the cache; safe to call more than once."""
        with self.lock:
            if self.cache is not None:
                self.cache._release()
                self.cache = None
            if self.handle:
                try:
                    self.native.call("request_release", self.handle)
                finally:
                    self.handle = 0


def _execute(req):
    try:
        req.native.call("request_execute_v2", req.handle, req.callback, None)
        raw = req.native.json("request_result", req.handle)
        tool_calls = tuple(
            {
                "id": str(tc.get("id", "")),
                "name": str((tc.get("function") if isinstance(tc.get("function"), Mapping) else tc).get("name", "")),
                "arguments": str(
                    (tc.get("function") if isinstance(tc.get("function"), Mapping) else tc).get("arguments", "")
                ),
            }
            for tc in (raw.get("tool_calls") or ())
        )
        req.result = GenerationResult(raw["text"], raw["thinking"], None, raw["finish_reason"],
                                      _freeze(raw["statistics"]), tool_calls)
    except BaseException as exc:
        if req.error is None:
            req.error = exc
    finally:
        with req.lock:
            req.finished = True
            abandoned = req.abandoned
        req.done.set()
        req.queue.put(None)
        if abandoned:
            try:
                req.release()
            except BaseException:  # nobody is left to report it to
                pass


def _abandon(req):
    """Finalizer of a stream that was dropped without close(): cancel it and release it when it ends."""
    with req.lock:
        req.abandoned = True
        running = req.thread is not None and not req.finished
        if running and req.handle:
            try:
                req.native.call("request_cancel", req.handle)
            except BaseException:
                pass
    if not running:
        try:
            req.release()
        except BaseException:
            pass
    elif req.thread is not threading.current_thread():
        req.thread.join()  # the cancelled request ends within a step; then its cache is free again


class _GenerationStream:
    """Iterator over GenerationUpdate; close() cancels and waits for the native request. A stream that
    is dropped without close() is cancelled and released when it is garbage-collected."""

    def __init__(self, model, handle, cache):
        self._model = model
        self._req = _Request(model._native, handle, cache)
        self._pid = os.getpid()
        self._text = self._thinking = ""
        self._closed = self._terminal = False
        self._lock = threading.RLock()
        self._finalizer = weakref.finalize(self, _abandon, self._req)

    def _start(self):
        req = self._req
        with req.lock:
            if req.thread is None:
                req.thread = threading.Thread(target=_execute, args=(req,), name="qwen3-4b-request", daemon=True)
                req.thread.start()

    def __iter__(self):
        return self

    def __next__(self):
        if self._pid != os.getpid():
            raise ClosedError("Stream inherited after fork")
        with self._lock:
            if self._closed or self._terminal:
                raise StopIteration
            self._start()
        item = self._req.queue.get()
        if item is None:
            try:
                self._finish()
            finally:
                with self._lock:
                    self._terminal = True  # later calls end the iteration instead of waiting
            if self._req.error is not None:
                raise self._req.error
            return GenerationUpdate("", self._text, "", self._thinking, None, self._req.result.finish_reason)
        ev_type = item.get("type")
        if ev_type == "text_delta":
            delta = item.get("delta", "")
            self._text += delta
            return GenerationUpdate(delta, self._text, "", self._thinking)
        if ev_type == "reasoning_delta":
            thinking_delta = item.get("delta", "")
            self._thinking += thinking_delta
            return GenerationUpdate("", self._text, thinking_delta, self._thinking)
        if ev_type == "tool_call_delta":
            tc_delta = {k: item[k] for k in ("index", "id", "name", "arguments") if k in item}
            return GenerationUpdate("", self._text, "", self._thinking, tool_call_deltas=(tc_delta,))
        self._text += item.get("delta", "")
        self._thinking += item.get("thinking_delta", "")
        return GenerationUpdate(item.get("delta", ""), self._text, item.get("thinking_delta", ""), self._thinking)

    def _finish(self):
        req = self._req
        req.done.wait()
        if req.thread is not None:
            req.thread.join()
        self._finalizer.detach()
        req.release()

    @property
    def result(self):
        if not self._req.done.is_set():
            raise BusyError("Consume or close the stream before reading result")
        if self._req.error is not None:
            raise self._req.error
        return self._req.result

    def close(self):
        if self._pid != os.getpid():
            raise ClosedError("Stream inherited after fork")
        req = self._req
        with self._lock:
            if self._closed:
                return
            self._closed = True
            with req.lock:
                if req.thread is not None and not req.finished:
                    self._req.native.call("request_cancel", req.handle)
                started = req.thread is not None
        if not started:
            req.result = GenerationResult("", "", None, "cancelled", _freeze({}))
            req.done.set()
        self._finish()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
