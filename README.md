# MARK XLII — SYNAPSE

[한국어 안내 · 이음](README.ko.md) · [한국어 보고서](portfolio/IEUM-KO.pdf) · [Technical report](portfolio/SYNAPSE-Technical-Report.pdf) · [IEUM results](ieum/evaluation/README.md)

**Discover research partners between Tunisia and South Korea.**

| Edition | Search for | Launch |
|---|---|---|
| SYNAPSE | Researchers in South Korea, using English | `python run.py` |
| [SYNAPSE · IEUM (이음)](ieum/README.md) · Korean edition | Researchers in Tunisia, using Korean or English | `python run.py --ieum` |

**한국어로 튀니지 연구자를 찾으려면 [IEUM 설치 안내](README.ko.md)를 참고하세요.** Windows users can also open **IEUM.cmd**. The Korean edition uses NLLB for non-commercial research. Its first launch downloads additional pretrained models.

## IEUM · 이음

Search 6,125 profiles with Tunisian affiliations in Korean or English. IEUM ranks 24,107 papers with multilingual E5, English E5 and BM25. It can also use indexed terms from 13,771 abstracts. Type **밀 품종의 유전적 차이** to compare wheat research. Check the English interpretation and the dated supporting paper before shortlisting a researcher.

[English setup guide](ieum/README.md) · [한국어 사용법과 평가 결과](README.ko.md)

## Original English edition

Search 11,305 screened OpenAlex researcher profiles and 19,528 publication titles from 2021–2023 and 2026. Compare candidates, inspect their papers and save a shortlist. You do not need a publication history, an OpenAlex key or a GPU.

[Technical report (PDF, 21 pages)](portfolio/SYNAPSE-Technical-Report.pdf) · [Benchmarks and statistics](benchmarks/README.md) · [90-second walkthrough](portfolio/SYNAPSE-walkthrough.mp4) · [One-page PDF](portfolio/SYNAPSE-portfolio.pdf) · [Data and credits](docs/data.md)

![SYNAPSE search interface with the Tunis to Seoul globe and three search modes](docs/interface.png)

## Run locally

Use 64-bit **Python 3.13** with pip and venv. The tested platform is Windows x64. Start in a directory where you can create files.

~~~sh
git clone https://github.com/mohamedazizelarbi/SYNAPSE.git
cd SYNAPSE
python run.py
~~~

On Windows you can also double-click **Find Research Partners.cmd** after installing Python 3.13 on PATH. If your Python 3.13 executable is called python3.13, use that name in place of python. Other platforms require compatible package wheels and have not been independently tested.

First launch creates a project-specific .venv, installs the pinned packages, downloads the pinned English E5 tokenizer and ONNX model (about 134 MB together), checks the catalogue and builds TF-IDF and LSA locally. Keep the terminal open. The browser opens at [127.0.0.1:48173](http://127.0.0.1:48173/). Press Ctrl+C in the terminal to stop the server.

| Command | Purpose |
|---|---|
| python run.py --check | Complete setup, check all ten search options against real publications and exit |
| python run.py --offline | Run after setup without package or model downloads |
| python run.py --no-browser | Start only the local server |
| python run.py --offline --check | Repeat the checks with the installed dependencies and model |
| python run.py --offline --evaluate | Quickly check five methods on 16 paraphrases and eight controls |
| python run.py --offline --benchmark | Replay all ten methods and verify the report's summary and per-request counts |
| python run.py --offline --timings | Measure warm CPU response times for the four search routes in Table 8 |

The first run needs access to PyPI and Hugging Face. Subsequent searches run locally. Source links open external websites. If the port is busy, close the previous launcher. On checksum failure, restore the named snapshot file from the same Git revision or retry from a fresh checkout. Use a clean directory rather than copying another machine's virtual environment.

## Try a search

1. Enter **making drinking water from the sea** in Strict mode with the keyword method. Switch to **Semantic E5** and inspect the [seawater evaporator paper](https://doi.org/10.1002/solr.70450). The same request can produce different evidence across methods.
2. Search **detecting fraudulent bank transactions** with Semantic E5. A [mobile payments paper](https://doi.org/10.1007/978-3-032-26616-3_12) shares no topic words under the app's rules. Read the abstract before assuming the author has worked specifically on bank transactions.
3. Try **solar panel cleaning** in Balanced. Open **Why this researcher?** to inspect the ranking, compare up to three people, or bookmark candidates. Hover over or tap the globe to see the two-way routes.

## What the results mean

Strict keeps title-word safeguards. Semantic E5 can return related titles without shared words. Balanced combines neural, BM25 and expanded-term ranks. Similarity measures topical proximity. It cannot predict willingness to collaborate. A historical affiliation does not establish current employment, nationality or identity. Empty results can reflect sampling gaps. The catalogue deliberately omits 2024–2025.

**Privacy.** Bookmarks store the original query, ranking and papers in this browser profile. Anyone sharing the profile can see them. Comparison selections disappear on reload. CSV and Print / Save PDF include the entire sorted shortlist. Clear bookmarks and remove downloaded files after a shared demonstration.

## Reproducibility

To reproduce the comparison on page 9 of the report, run `python run.py --check` once and then `python run.py --offline --benchmark`. The full check compares ten search options on 30 standard requests, 16 paraphrases and eight artificial controls. It writes fresh results to `data/benchmarks/`. See the [reference counts](benchmarks/reference/summary.csv), [per-request results](benchmarks/reference/results.csv) and [original English study evidence archive](portfolio/SYNAPSE-Report-Evidence.zip).

The English comparison checks title evidence. IEUM has a [separate paired evaluation](ieum/evaluation/README.md) using titles and an additional same-paper abstract check. Independent human assessment of collaborator suitability remains on hold.

The repository contains the screened catalogue, title vectors and application source. Setup rebuilds the local search index from this fixed snapshot. It does not recollect records from the live API, reproduce the earlier acquisition experiments or include private reviewer material. The [technical overview](docs/technical.md) explains which results the built-in evaluation reproduces. A [text version of the portfolio summary](docs/portfolio.md) is also available.
