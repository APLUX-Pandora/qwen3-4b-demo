# Model setup

## Device requirements

- A compatible Linux device with Aidlux LMS (`sudo lms check` returns true), drivers, DSP firmware and BSP/FastRPC support.
- Python 3.10–3.12 in the Demo environment (see [Install](../README.md#1-install)).
- The SDK includes its PNPU runtime libraries. Do not install separate runtime libraries or set custom DSP paths.
- About 3 GB of free memory for one loaded model, and about 2.5 GB of disk for one `.pnpu` package.

## Targets

A single encrypted `.pnpu` package works across all four supported SoCs below (QCS6490 is not supported):

| SoC | Target folder |
| --- | --- |
| QCS8550 | `targets/pnpu` |
| QCS9075 (IQ9) | `targets/pnpu` |
| QCS8625 | `targets/pnpu` |
| QCS8275 (IQ8) | `targets/pnpu` |

Available `.pnpu` variants under `targets/pnpu/`:

| Variant | File | Size |
| --- | --- | --- |
| `Q4_K_M` (recommended) | `targets/pnpu/Qwen3-4B-Q4_K_M.pnpu` | ~2.34 GiB |
| `Q4_0` (faster, smaller) | `targets/pnpu/Qwen3-4B-Q4_0.pnpu` | ~2.21 GiB |

## Download

From the Demo root, in the activated environment, download the recommended `Q4_K_M` package (run `hf auth login` first if the repository is private):

```bash
hf download APLUX-Pandora/Qwen3-4B --local-dir models --include "targets/pnpu/Qwen3-4B-Q4_K_M.pnpu"
```

Or download the faster, smaller `Q4_0` variant:

```bash
hf download APLUX-Pandora/Qwen3-4B --local-dir models --include "targets/pnpu/Qwen3-4B-Q4_0.pnpu"
```

## Folder layout

After the download, `models/` looks like this:

```text
models/
  targets/
    pnpu/
      Qwen3-4B-Q4_K_M.pnpu   # recommended
      Qwen3-4B-Q4_0.pnpu     # optional (faster, smaller)
```

Pass the `.pnpu` path explicitly via `LanguageModel.from_pretrained("models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu")` (Python SDK) or `--model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu` (OpenAI server / Web Demo). `hf download` verifies the file's checksum.

All `.pnpu` packages are fully encrypted and require live Aidlux LMS authorization (`sudo lms check`); unencrypted model files and tampered packages are rejected at load time.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `Model file does not exist or is unreadable` | Download `targets/pnpu/Qwen3-4B-Q4_K_M.pnpu` into `models/` or verify the `--model-file` path. |
| `Only encrypted .pnpu model packages are accepted` or authentication failure | Use an unmodified `.pnpu` package downloaded from `APLUX-Pandora/Qwen3-4B`; unencrypted model files are rejected. |
| Loading fails with an authorization error | Check that `sudo lms check` returns true on the device. |
| `context length exceeded` | The conversation no longer fits into the configured context window (default 8,192 tokens). Start a new conversation, reset the cache, or rebuild it with fewer turns. |
