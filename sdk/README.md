# Qwen3-4B SDK

Load the encrypted Qwen3-4B `.pnpu` model and generate text answers, with an optional thinking mode, from ordered chat messages.

## What's included

| Path | Content |
| --- | --- |
| `pandora_qwen3_4b/` | Python package (`from pandora_qwen3_4b import LanguageModel`) |
| `include/` | C header |
| `lib/` | Prebuilt native library (`libqwen3_4b.so`) and Hexagon DSP skeletons in `lib/pnpu/` |
| `SHA256SUMS` | Checksums of the shipped files |

## Install

In your application's activated Python 3.10–3.12 environment, from the Demo root:

```bash
python -m pip install sdk/wheels/pandora_runtime-*.whl
python -m pip install ./sdk
```

The device must pass `sudo lms check`. The SDK does not install LMS or drivers and does not download models; see [Get the model](../README.md#2-get-the-model).

## Usage

Omitting sampling parameters defaults to greedy decoding. Recommended sampling profiles (from `models.json`):

| Mode | `do_sample` | `temperature` | `top_p` | `top_k` |
| --- | --- | --- | --- | --- |
| Non-thinking (`thinking=False`) | `True` | `0.7` | `0.8` | `20` |
| Thinking (`thinking=True`) | `True` | `0.6` | `0.95` | `20` |

If endless repetitions occur, you may optionally pass `presence_penalty` between `0` and `2` (for example `1.5`).

```python
from pandora_qwen3_4b import LanguageModel

with LanguageModel.from_pretrained(
    "models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu",
    context_length=8192,
) as model:
    result = model.generate(
        [{"role": "user", "content": "Give me a short introduction to large language models."}],
        max_new_tokens=512,
        thinking=False,  # set True with temperature=0.6, top_p=0.95 to enable thinking (read result.thinking)
        do_sample=True,
        temperature=0.7,
        top_p=0.8,
        top_k=20,
    )
    print(result.text, result.finish_reason)
```

These are the recommended settings of Qwen3-4B without thinking; with `thinking=True` use `temperature=0.6, top_p=0.95, top_k=20`. Without `max_new_tokens` and sampling arguments the SDK decodes greedily with no length limit; sampling uses seed 42 unless you pass `seed`. The default system prompt is empty; pass a first `{"role": "system", "content": "..."}` message to set one.

## Documentation

- [Python API](PYTHON_API.md)
- [C ABI](../docs/C_ABI.md)
- [Examples](../examples/README.md)
- [Licensing](../LICENSING.md)
