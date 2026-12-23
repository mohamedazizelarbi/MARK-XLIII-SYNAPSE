# IEUM · Paired search evaluation / 검색 평가

[한국어 안내](../../README.ko.md) · [한국어 보고서](../../portfolio/IEUM-KO.pdf) · [Technical report, pp. 16–21](../../portfolio/SYNAPSE-Technical-Report.pdf) · [Requests and patterns](topics.json) · [Per-request evidence](reference.csv)

## Repeat the 70 searches / 검색 재현

저장소 최상위 폴더에서 아래 명령을 실행하세요. 순위와 제목 판정은 다시 계산합니다. 초록 원문은 공개 자료에 포함되지 않아 초록 판정은 저장된 값을 사용합니다.

Use [the installation prerequisites](../README.md). From the repository root on Windows run

~~~powershell
python run.py --ieum --check
.venv\Scripts\python.exe -m ieum.evaluation.replay
~~~

On Linux or macOS use the same first line and then **.venv/bin/python -m ieum.evaluation.replay**. Windows x64 is the tested platform. The replay uses the installed models offline. It compares the translation, route and ordered work and author IDs against 70 saved responses and recomputes the title flags. It reports the first disagreement. Platform differences may affect ties.

## Reading the data

The comparison used the selected 8.6C engine on the fresh 8.6D question set (22 December 2026). Six fields supplied five paired topics each. Ten additional Korean requests should return nothing. The questions are constructed tests. They do not represent a sample of real users. The choice of edition used these results, so a new independent evaluation remains desirable.

Each row records the query, interpretation, route and space-separated OpenAlex IDs in rank order. Append a work ID to https://openalex.org/ to inspect the source. For topics, each digit in **title_hits** or **paper_hits** represents one suggestion. A 1 means every required pattern was present in the title or, for paper hits, across that title and its own abstract. A dash indicates no ranked evidence or a control. For controls check the ID columns directly.

| Measure | Korean | English |
|---|---:|---:|
| Title hit in first five | 16/30 | 23/30 |
| Same-paper hit at rank one | 15/30 | 25/30 |
| Same-paper hit in first five | 23/30 | 27/30 |
| Same-paper matches among displayed topic suggestions | 56/128 | 76/147 |

With identical rankings, the broader rule adds evidence for seven Korean and four English topics. Both languages hit 23 topics, English alone hit 4 (5, 8, 9, 15), and neither hit 3 (4, 25, 28). Nine controls returned nothing. The remaining control returned five suggestions. The traceability and affiliation audit found no exceptions across 280 suggestions. This does not establish collaboration quality.

Count **title_depth** and **paper_depth** once per topic. Each requires at least five eligible profiles across at least two qualifying works. **works** and **profiles** describe the broader catalogue evidence. Depth reached 16/30 and 24/30 respectively, below 27/30. The original title criteria also required 24 Korean hits and an English advantage of at most three. The observed gap was seven.

The public snapshot includes indexed abstract terms. Full abstract text, catalogue-depth checks, the historic audit, timings and 8.6D challenger are outside the replay. The archived paper judgements use IEUM’s own 13,771 abstracts throughout. Reassessing the same English ranking with the challenger’s larger collection would count one more matching suggestion (77), with no change to the topic total. Independent human ratings are pending.
