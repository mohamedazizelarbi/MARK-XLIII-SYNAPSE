# MARK XLII — SYNAPSE · IEUM (이음)

[한국어 안내 및 평가 결과](../README.ko.md) · [한국어 보고서](../portfolio/IEUM-KO.pdf) · [English overview](../README.md)

**이음은 한국 연구자를 위한 SYNAPSE 한국어판입니다.** 이음은 한국과 튀니지 연구자를 연결한다는 의미를 담고 있습니다. 한 저장소에서 기존 영어 버전과 함께 사용할 수 있습니다.

IEUM means connection. This Korean edition lets researchers search in Korean or English for collaborators with a recorded Tunisian affiliation. It uses the 8.6C search engine, including its requirement that a displayed result share a recognised concept with the request.

## 설치 및 실행 / Setup

64비트 Python 3.13과 인터넷 연결이 필요합니다. 처음 실행할 때만 모델과 패키지를 내려받습니다. Windows에서는 저장소 최상위 폴더의 **IEUM.cmd**를 실행해도 됩니다. 비상업적 연구용으로만 사용하세요.

Use 64-bit Python 3.13 with pip and venv. Run from the repository root. Windows x64 is the tested platform. No API key, developer cache or GPU is required. Allow several GB of disk space and memory. First use downloads Python dependencies and about 1.5 GB of pinned model assets. The NLLB translation model is for non-commercial research. Keep the terminal open during setup and while searching.

~~~sh
git clone https://github.com/mohamedazizelarbi/SYNAPSE.git
cd SYNAPSE
python run.py --ieum
~~~

Open [the Tunisia search page](http://127.0.0.1:48177/tn) if the browser does not open. Choose **English** to change the interface. The country link switches to the original search for South Korean researchers. Stop with Ctrl+C. If port 48177 is busy, close the other IEUM process first.

| Command from the project root | Purpose |
|---|---|
| python run.py --ieum --check | Prepare the models and test the reference examples without opening a browser |
| python run.py --ieum --offline | Launch using the local files only |
| python run.py --ieum --offline --check | Check the installed edition without downloading files |
| python run.py --ieum --no-browser | Serve on localhost without opening a tab |
| python run.py | Original English edition on port 48173 |

## 검색 예시 / Try it

- **밀 품종의 유전적 차이** — genetic variation among wheat varieties
- **식물 추출물의 항산화 효과를 연구하는 사람을 찾습니다** — antioxidant activity of plant extracts
- **감귤류에 발생하는 곰팡이병** — fungal diseases in citrus crops

검색어가 잘못 번역되면 영어 입력란을 수정하고 **다시 검색**을 누르세요. 논문 날짜와 당시 소속을 확인하세요. 검색 결과만으로 현재 소속, 국적 또는 협업 의사를 판단할 수 없습니다.

The citrus example illustrates an actual translation failure. Try correcting the English interpretation to **fungal diseases in citrus crops**. Read the paper and its date before relying on a suggestion. A dated affiliation does not verify a current position, nationality or availability. Searches run locally. Bookmarks stay in browser storage. Opening an external publication link contacts its provider.

## What is reproducible

The [snapshot manifest](index/manifest.json) covers 6,125 screened OpenAlex profiles, 24,107 papers from 2010–2023 and the 2026 snapshot, and BM25 features for 13,771 abstracts. The retrieval code uses sorted OpenAlex work IDs for all matrix rows. Each title has two 384-dimensional normalised vectors. The sparse matrix contains unordered term weights with SHA-256 column keys. Hashing is a lookup mechanism and does not make terms confidential. The repository excludes raw abstracts, token positions, author contact data, private evaluations and model weights. Institution names and public author names remain identifiable.

The fixed index supports replay of the application. Recollecting the historical OpenAlex snapshots and running the private development studies are outside this package. Domestic Tunisian papers and joint papers with both Tunisian and South Korean affiliations qualify. No 2024–2025 outcome records are included.

**Evaluation.** On 30 paired topics, IEUM returned a matching title in the first five for 16 Korean and 23 English requests. Including same-paper abstract evidence gave 23 and 27 respectively. Nine of ten unrelated or malformed controls returned no suggestions. Those tests measure concept matches. Independent collaborator relevance remains unassessed. Pages 2–15 cover the original English study. Pages 16–21 cover IEUM.

[Technical report, pages 16–21](../portfolio/SYNAPSE-Technical-Report.pdf) · [Paired results and scoring rules](evaluation/README.md)

## Sources and models

- [OpenAlex](https://openalex.org/) supplied the bibliographic metadata. Follow each DOI or work link for the original publication. See [data and credits](../docs/data.md).
- [English E5 Small v2](https://huggingface.co/intfloat/e5-small-v2/tree/ffb93f3bd4047442299a41ebb6fa998a38507c52) and [multilingual E5 Small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) use pretrained MIT models.
- [Meta NLLB-200 distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M) uses [Xenova's quantised ONNX conversion](https://huggingface.co/Xenova/nllb-200-distilled-600M/tree/261c31d1a5732c67cdd16d80e8d6088507c7ccea), under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). No fine-tuning was performed. [Model downloads and checksums](assets.py) are pinned.
