# Credits

The names and products in `shop_names.py` and `companies.py` were put together from these public lists. Keep this file with the code: some of their licenses ask for it.

| Used for | List | License |
|---|---|---|
| Store, restaurant and place names | [name-suggestion-index](https://github.com/osmlab/name-suggestion-index) | BSD 3-Clause |
| Search addresses of store websites | [Kagi bangs](https://github.com/kagisearch/bangs) | MIT |
| Product words | [Shopify product taxonomy](https://github.com/Shopify/product-taxonomy) | MIT |
| Names of funds, from Nasdaq's symbol directory | [nasdaq-listings](https://github.com/datasets/nasdaq-listings) and [nyse-other-listings](https://github.com/datasets/nyse-other-listings) | PDDL |
| Names of companies, from Nasdaq's stock screener | [US-Stock-Symbols](https://github.com/rreichel3/US-Stock-Symbols) | none stated |

The names in `known_names.py` were written for Shannon, except these:

| Used for | List | License |
|---|---|---|
| What people looked up most in 2026 | [Most-read Wikipedia articles, January to October 2026](https://datahub.io/core/wikipedia-most-read-2026) | CC0 1.0 |
| U.S. cities, and countries | [Corpora](https://github.com/dariusk/corpora) | CC0 1.0 |

Who makes what, who runs what and the everyday names of funds were written for Shannon. Companies change hands, so some of it will go out of date.

`meanings.json` is what Shannon learned from about 44,000 ways of asking for something and 98,000 messages that weren't for it. It holds words and
short word groups with numbers next to them, not anyone's sentences. Most of the ways of asking were written for Shannon. The rest came from these:

| Learned from | License |
|---|---|
| [SLURP](https://github.com/pswietojanski/slurp), by Bastianelli, Vanzo, Swietojanski and Rieser | CC BY 4.0 |
| [CLINC150](https://github.com/clinc/oos-eval), by Larson and others | CC BY 3.0 |
| [Taskmaster](https://github.com/google-research-datasets/Taskmaster), by Google | CC BY 4.0 |
| [Self-Instruct](https://github.com/yizhongw/self-instruct), by Wang and others | Apache 2.0 |
| [Unnatural Instructions](https://github.com/orhonovich/unnatural-instructions), by Honovich and others | MIT |

Everything was also tried out on other public collections, with none of their text used or included:
[Schema-Guided Dialogue](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue),
[Alpaca](https://github.com/tatsu-lab/stanford_alpaca),
[Home Assistant's intents](https://github.com/home-assistant/intents) and
[OpenVoiceOS](https://github.com/OpenVoiceOS).

These are downloaded to your computer when you set Shannon up. None of them is in this folder:

| What it does | What it is | License |
|---|---|---|
| The careful ear | [Whisper](https://github.com/openai/whisper) small.en, by OpenAI, run by [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT |
| The quick ear | [Parakeet TDT 0.6B v2](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2), by NVIDIA, made smaller by the sherpa-onnx project | CC BY 4.0 |
| Running the quick ear | [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Apache 2.0 |

Store, company and brand names belong to their owners. Shannon isn't connected to any of them.

## name-suggestion-index

Copyright 2026, name-suggestion-index contributors

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

## Kagi bangs

Copyright (c) 2024 Kagi Search

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Shopify product taxonomy

Copyright (c) Shopify

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
