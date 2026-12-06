# Licensing scope

| Component | Terms |
|---|---|
| APLUX-authored Web/business code, examples, public C header and thin Python binding | Apache-2.0 where designated; third-party portions excluded |
| Bundled `pandora-runtime` wheel and `pandora-openai` wheel | Apache-2.0 (each wheel carries its own license and notices) |
| Statically linked OpenSSL (`libcrypto`) | Apache-2.0. See [OpenSSL notices](sdk/python/pandora_qwen3_4b/LICENSES/OpenSSL-NOTICE.txt) and [Apache-2.0](sdk/python/pandora_qwen3_4b/LICENSES/Apache-2.0.txt). |
| APLUX proprietary contributions to the compiled SDK core | Pandora Model SDK terms, only to the extent APLUX has the rights to license them |
| Bundled nlohmann JSON | MIT. See the [nlohmann JSON license](sdk/python/pandora_qwen3_4b/LICENSES/nlohmann-json-LICENSE.MIT). |
| Inference engine and tokenizer | The compiled core includes Qualcomm's Genie under applicable Qualcomm terms and Hugging Face Tokenizers under Apache-2.0. See the [Apache-2.0 text](sdk/python/pandora_qwen3_4b/LICENSES/Apache-2.0.txt) and [tokenizer dependency notices](sdk/python/pandora_qwen3_4b/LICENSES/Tokenizer-Third-Party-Notices.txt). |
| Qwen3-4B model weights and derivatives, supplied separately on Hugging Face | Apache-2.0, as the original Qwen3-4B release |
| Bundled Qualcomm QNN runtime | See the [vendor license](sdk/lib/qnn248/LICENSE.pdf) and [third-party notices](sdk/lib/qnn248/NOTICE.txt) |
| Aidlux LMS, FastRPC, driver and DSP firmware | Device prerequisites under their own terms |
| Example prompts | Project-authored text |

See the full texts for [Apache-2.0](LICENSES/Apache-2.0.txt), [Pandora Chinese](LICENSES/Pandora-Model-SDK.zh-CN.txt) and [Pandora English](LICENSES/Pandora-Model-SDK.en.txt).
