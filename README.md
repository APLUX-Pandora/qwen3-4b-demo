# Qwen3-4B

<p align="center">
  <a href="https://huggingface.co/APLUX-Pandora/Qwen3-4B"><img src="https://img.shields.io/badge/Hugging%20Face-QWEN3--4B-E3B800?style=for-the-badge&amp;logo=huggingface&amp;logoColor=FFD21E&amp;labelColor=555555" alt="Hugging Face: Qwen3-4B"></a>
  <a href="https://github.com/APLUX-Pandora/qwen3-4b-demo"><img src="https://img.shields.io/badge/GitHub-QWEN3--4B-000000?style=for-the-badge&amp;logo=github&amp;logoColor=white&amp;labelColor=555555" alt="GitHub: Qwen3-4B"></a>
</p>

Chat with Qwen3-4B on the device's NPU, with an optional thinking mode, multi-turn KV cache reuse and concurrent conversations.

Based on [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B).

**Demo recording:** reserved for a post-release recording.

## 1. Install

Clone the Demo and enter its root directory:

```bash
git clone https://github.com/APLUX-Pandora/qwen3-4b-demo.git
cd qwen3-4b-demo
```

### Prepare the device

Use a compatible Linux device with Aidlux LMS and the required drivers, DSP firmware and BSP/FastRPC support. The SDK includes its QNN runtime libraries; no separate QNN installation or path configuration is required.

Check the activation:

```bash
sudo lms check
```

Continue only when it returns true.

Install the system packages the Demo needs:

```bash
sudo apt install python3-venv
```

### Install the Demo and SDK

Use Python 3.10–3.12. Create and activate the Demo environment, then install:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

This installs the SDK, the Web Demo and the Hugging Face CLI. To use only the SDK in your own application, see the [SDK installation](sdk/README.md#install).

## 2. Get the model

Download the shared files and one device target. The commands below use QCS8550; for another device, use the folder in the [targets table](docs/MODEL_SETUP.md#targets).

For a private model, run `hf auth login` first.

```bash
hf download APLUX-Pandora/Qwen3-4B --local-dir models --exclude "targets/*" --exclude "media/*" --exclude README.md --exclude .gitattributes
hf download APLUX-Pandora/Qwen3-4B --local-dir models --include "targets/qcs8550_qnn248/*"
```

## 3. Run the Web Demo

```bash
sh openai/start.sh
```

Open the printed `https://<device-ip>:7860/?token=…` address in your browser, accept the certificate warning once, and chat; switch thinking on to see the model's reasoning. Stop it with `Ctrl+C`.

## 4. Python Usage

In the same environment, from the Demo root:

```python
from pandora_qwen3_4b import LanguageModel

with LanguageModel.from_pretrained("models") as model:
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

Recommended sampling settings of Qwen3-4B from [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) (`README.md` Best Practices and `generation_config.json`; pass them with `do_sample=True`, also recorded in `models.json` under `recommended_generation`):

| Mode | `temperature` | `top_p` | `top_k` |
| --- | --- | --- | --- |
| Non-Thinking (`thinking=False`, `default`) | 0.7 | 0.8 | 20 |
| Thinking (`thinking=True`, `thinking`) | 0.6 | 0.95 | 20 |

Upstream does not fix `repetition_penalty` or `presence_penalty` by default; if endless repetition occurs, upstream suggests tuning `presence_penalty` between `0` and `2` (for example `1.5`).

For thinking see [01_text_chat.py](examples/python/01_text_chat.py) (`--thinking`). Omitting `max_new_tokens` and the sampling arguments uses the SDK defaults: greedy decoding and no length limit, until the end of the answer or of the context. Pass `max_concurrency=N` to `from_pretrained()` to serve several conversations at once on one loaded model; see [06_concurrency.py](examples/python/06_concurrency.py). Only one conversation stays on the NPU at a time; the others wait in CPU memory and take turns, so total speed does not grow with N.

More in the [Python API](sdk/PYTHON_API.md) and [examples](examples/README.md).

## 5. OpenAI API

Call Qwen3-4B from any OpenAI client. Start the server on the device (the Web Demo in section 3 is the same server; if it is already running, skip this step):

```bash
sh openai/start.sh            # API + Web page (default)
sh openai/start.sh --no-web   # API only
```

In a second terminal on the device, from the Demo root:

```bash
source .venv/bin/activate
pip install -r openai/requirements.txt
```

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:7860/v1", api_key="local")
reply = client.chat.completions.create(
    model="qwen3-4b",
    messages=[{"role": "user", "content": "Give me a short introduction to large language models."}],
    max_tokens=512,
    temperature=0.7,
    top_p=0.8,
    extra_body={"top_k": 20},
)
print(reply.choices[0].message.content)
```

More in the [OpenAI API guide](openai/README.md): thinking with `reasoning_effort`, `--max-concurrency`, streaming, multi-turn conversations, curl, and calls from other machines.

## Documentation

- [Model setup](docs/MODEL_SETUP.md): device requirements, targets, download and folder layout
- [Python API](sdk/PYTHON_API.md): every public class, method and parameter
- [C ABI](docs/C_ABI.md): native integration
- [Examples](examples/README.md): runnable Python and C examples
- [OpenAI API guide](openai/README.md): the server, OpenAI client examples and access from other machines
- [Runtime](sdk/RUNTIME_API.md): CPU affinity and performance options

## License

See [LICENSING.md](LICENSING.md), [NOTICE](NOTICE) and [LICENSES](LICENSES/).
