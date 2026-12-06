# Model setup

## Device requirements

- A compatible Linux device with Aidlux LMS (`sudo lms check` returns true), drivers, DSP firmware and BSP/FastRPC support.
- Python 3.10–3.12 in the Demo environment (see [Install](../README.md#1-install)).
- The SDK includes its QNN runtime libraries. Do not install QNN separately or set QNN paths.
- About 3 GB of free memory for one loaded model, and about 4.5 GB of disk for the shared files and one target.

## Targets

Pick the folder for your device's SoC:

| SoC | Target folder |
| --- | --- |
| QCS8550 | `qcs8550_qnn248` |
| QCS9075 (IQ9) | `qcs9075_qnn248` |
| QCS8625 | `qcs8625_qnn248` |
| QCS8275 (IQ8) | `qcs8275_qnn248` |

To read the SoC on the device, run `cat /sys/devices/soc0/soc_id`: 603 is QCS8550, 676 is QCS9075, 702 is QCS8625 and 675 is QCS8275. On QCS8275 the SDK also accepts the `qcs8625_qnn248` folder.

## Download

From the Demo root, in the activated environment, download the shared resources once and then one target:

```bash
hf download APLUX-Pandora/Qwen3-4B --local-dir models --exclude "targets/*" --exclude "media/*" --exclude README.md --exclude .gitattributes
hf download APLUX-Pandora/Qwen3-4B --local-dir models --include "targets/<target-folder>/*"
```

Run `hf auth login` first if the repository is private. Keep one target per model folder: to switch devices, move the old `targets/` folder out or download into a new folder.

## Folder layout

After the download, `models/` looks like this:

```text
models/
  models.json
  SHA256SUMS
  NOTICE
  LICENSES/
  tokenizer.json
  embedding.bin
  prefix/
    kv-cache.primary.qnn-htp
  targets/
    <target-folder>/
      decoder_1_of_3.bin.aidem … decoder_3_of_3.bin.aidem
```

The SDK reads `models.json`, checks that the shared resources and one complete target are present, and reports what is missing. `hf download` verifies each large file's checksum.

The encrypted model files carry the model's Genie and HTP settings; there is nothing to configure. The SDK checks that the package is for the device's SoC and that `tokenizer.json` matches the one in the package.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `This board (soc_id …) is not supported; targets: …` | The device's SoC is not one this model supports; use a device from the [targets table](#targets). |
| `No complete … target in …` | Download the target folder for this SoC into the same model folder (see the [targets table](#targets)). |
| `Model package is for …, not …` | The target folder belongs to another SoC. Download the right one into a fresh model folder. |
| `tokenizer.json differs from the model package` | Download the shared files again with the first command. |
| Loading fails with an authorization error | Check that `sudo lms check` returns true on the device. |
| `context length exceeded` | The conversation no longer fits into 8,160 tokens. Start a new conversation, or rebuild the cache with fewer turns. |
