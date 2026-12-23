# SYNAPSE · Technical overview

**[Read the full technical report (PDF, 21 pages)](../portfolio/SYNAPSE-Technical-Report.pdf)**

Mohamed Aziz El Arbi · ESEN · 23 December 2026

Pages 16–21 cover the [IEUM Korean edition](../README.ko.md), including a Korean summary, source screening, neural retrieval, evidence depth, paired results and failure analysis. See the [replay and underlying data](../ieum/evaluation/README.md).

Pages 3–5 describe the catalogue and ranking methods. Pages 6–7 explain the choice of E5-small-v2 and compare it with multilingual E5 and a MiniLM reranker. Pages 8–12 cover evaluation, similarity scores and missed results. Pages 13–15 include a worked example, CPU timings, reproduction steps and references.

## Problem and design

A student in Tunisia may know the problem they want to solve before they know what a Korean research group calls it. SYNAPSE ranks people through evidence in their publications. The user can start with a question in English, inspect the supporting source, compare profiles and export a shortlist. Prior collaboration is optional.

A historical feasibility exercise found only 47 training pairs against a planning target of 200. Predicting future co-authorship on that basis would be difficult to defend. The application therefore addresses prospective discovery, where the evidence for a recommendation is directly inspectable.

## Catalogue construction

A bounded OpenAlex sample combined historical material with a 2026 extension. Screening considered publication type, team size, affiliation, duplicate titles and DOIs, recurring co-authorship and institutional continuity. A profile needed at least three connected papers. The public projection retained 11,305 screened author records and the 19,528 distinct works attached to them. Ten excluded candidate records and three titles linked only to excluded records are absent. Automated checks do not establish personal identity. [Data notes](data.md)

## Retrieval and explanation

| Mode | Ranking | Limitation |
|---|---|---|
| Strict | Keyword TF-IDF by default, plus BM25, expanded terms, filtered E5, BM25 + E5, LSA, TF-IDF + LSA and abstract terms | Title-word requirements can miss a paraphrase |
| Semantic E5 | Maximum qualifying cosine over an author's indexed titles | Related topics can be too broad for the request |
| Balanced | Weighted reciprocal ranks from E5, guarded BM25 and expanded terms | A record supported by multiple lists can outrank a stronger single signal |

The English encoder runs locally through ONNX Runtime. The project used pretrained weights without fine-tuning. The query and passage prefixes distinguish requests from titles. Masked mean pooling and normalisation give 384-dimensional vectors. The neural route screens title scripts, requires a top cosine of at least 0.85 and a second distinct paper at 0.84, and keeps titles within 0.015 of the best above the minimum. These empirical cut-offs are specific to this build.

Balanced adds one contribution per ranked list using `weight / (60 + rank)`, counting from rank one. The E5 weight is 1.0 and each text list receives 0.55. Both new modes prioritise distinct lead papers before additional co-authors. A score is meaningful only within its own method and request.

## Results across ten search options

The report compares ten options on [the public snapshot](../snapshot/manifest.json). A request counts once if the lead publication for at least one of the first five researchers matches a predefined title rule. The 30 standard requests comprise ten direct topics, ten abbreviations and ten short briefs. The 16 paraphrases deliberately avoid common title wording.

| Search option | Standard requests covered | Paraphrases covered |
|---|---:|---:|
| Strict TF-IDF | 23/30 | 0/16 |
| Strict BM25 | 23/30 | 0/16 |
| Strict expanded terms | 27/30 | 0/16 |
| Strict LSA | 23/30 | 0/16 |
| Strict TF-IDF + LSA | 23/30 | 0/16 |
| Strict abstract terms | 23/30 | 0/16 |
| Strict filtered E5 | 24/30 | 0/16 |
| Strict BM25 + E5 | 24/30 | 0/16 |
| Semantic E5 | 20/30 | 12/16 |
| Balanced | 27/30 | 12/16 |

Filtered E5 and Semantic E5 use the same pretrained encoder. The Strict title rule excluded every paraphrase. Semantic E5 could surface papers without a shared keyword, although its score thresholds still withheld four lists. Independent human evaluation is on hold.

## Reproduce the comparison

Run `python run.py --check` once, then `python run.py --offline --benchmark`. The [full benchmark](../benchmarks/README.md) reruns all ten search options and checks the [summary](../benchmarks/reference/summary.csv) and [per-request counts](../benchmarks/reference/results.csv). The [evidence archive](../portfolio/SYNAPSE-Report-Evidence.zip) contains the original scripts, supporting tables, figures and checksums. Run `python run.py --offline --timings` separately for the warm CPU experiment on page 14. Times will vary by machine.

## Quick check

After setup, `python run.py --offline --evaluate` replays five options on the [paraphrases and controls](../engineering/6b_probes.json). The quick and full commands use the same title rules.

| Method | Challenge queries covered | Passing slots / returned slots | Controls returning results |
|---|---:|---:|---:|
| Strict keyword | 0/16 | 0/0 | 0/8 |
| Strict expanded terms | 0/16 | 0/0 | 0/8 |
| Strict filtered E5 | 0/16 | 0/0 | 0/8 |
| Semantic E5 | 12/16 | 27/45 | 0/8 |
| Balanced | 12/16 | 27/45 | 0/8 |

For two queries, a passing title had no shared topic words under the token rules. The checks can accept weak evidence. A paper on cracks in pavement can pass the expression for bridge cracks. Several coauthors can share a lead title. These results measure title coverage and cannot establish researcher suitability.

## Reproduction boundary

The public build reproduces search on a frozen catalogue. It verifies file hashes, uses precomputed title vectors and builds lexical and 128-component LSA features from the screened titles with a fixed seed. This differs from the internal research build, which also fitted its vocabulary on three unlinked titles. Small numerical or ranking differences are possible. The release omits raw collection caches and the separate study inputs. Recollecting records from a changing live service would be a different experiment.
