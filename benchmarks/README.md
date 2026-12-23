# Reproduce the SYNAPSE technical report

The [technical report](../portfolio/SYNAPSE-Technical-Report.pdf) compares ten search options on a [fixed OpenAlex catalogue](../snapshot/manifest.json). The commands below rerun the comparison on page 9 and the CPU experiment on page 14. No OpenAlex key or GPU is needed.

[Summary CSV](reference/summary.csv) · [Per-request results](reference/results.csv) · [Original timing observations](reference/timings.csv) · [Download report evidence](../portfolio/SYNAPSE-Report-Evidence.zip)

The evidence ZIP and the commands here cover the original English study on pages 1–15. For IEUM on pages 16–21, see the [Korean edition replay](../ieum/evaluation/README.md).

## Run from a fresh checkout

Use 64-bit Python 3.13. The tested platform is Windows x64. Initial setup downloads the pinned dependencies, English E5 weights and tokenizer. Subsequent runs use local assets.

~~~sh
git clone https://github.com/mohamedazizelarbi/SYNAPSE.git
cd SYNAPSE
python run.py --check
python run.py --offline --benchmark
python run.py --offline --timings
~~~

The [benchmark](replay.py) writes to `data/benchmarks/` and leaves the committed reference files unchanged. It exits with a nonzero status if any field in the 60 summary rows or 576 per-request rows differs. On a mismatch, inspect the first reported difference and the fresh files. Hardware and library differences can change near-tied scores. A successful comparison confirms the counts. It does not guarantee identical floating-point values or rank order.

## What the counts mean

The engine receives the English request alone. After retrieval the evaluator checks the lead publication for each of the first five displayed profiles. It replaces punctuation with spaces and applies the prewritten case-insensitive topic expression. Each covered request needs at least one passing lead. Empty lists stay in the denominator. Coauthors can share a paper.

| Group | Requests | What runs |
|---|---:|---|
| [Standard](../engineering/5d_probes.json) | 30 | All ten options on ten direct topics, ten abbreviations and ten short briefs |
| [Challenge](../engineering/6b_probes.json) | 16 | All ten options on deliberately reworded questions |
| Noise | 8 | All ten options on implausible controls. Count nonempty responses |
| Development | 12 | Separate diagnostics for keyword, Semantic E5 and Balanced |
| Development noise | 8 | Raw neural diagnostics only |

The main comparison has 540 request–method combinations. Another 36 come from the separate development checks. The summary includes the three standard subgroups as well as their total. Adding those rows together would double-count the same requests.

| Output | How to read it |
|---|---|
| `summary.csv` | Counts by method and group. For controls use `n - empty`. A blank topic rule cannot produce a passing title. |
| `results.csv` | One row per request and method. `covered` flags a pass anywhere in the first five and `first` flags a pass at rank one. `passed` and `returned` count positions. `unique` counts distinct passing works per request. `no_overlap` flags a passing title with no shared topic words. |
| `leads.csv` | Ordered evidence with work IDs, titles, DOI where available and shared words. The diagnostic cosine is recorded even when the method ranks by a different signal. |
| `cosines.csv` | Best and second eligible paper similarities and the number of papers retained by the semantic rule before ranking authors. |
| `raw_top5.csv` | Five highest-scoring eligible papers per query before applying similarity thresholds or grouping by author. |
| `timings.csv` | Separate [timing run](timings.py). Three passes over 46 requests yield 138 observations per operation. Search order rotates. Median and 95th percentile are in milliseconds. |

The timing experiment excludes startup, HTTP and browser rendering. Encoder and matrix multiplication times are measured separately. Compare the distribution with Table 8. Absolute times depend on hardware and system load.

## Original evidence and limits

The [evidence ZIP](../portfolio/SYNAPSE-Report-Evidence.zip) preserves the report's original scripts, inputs, raw rankings, example traces, similarity matrix, historical tables, figures 1–7 and a SHA-256 inventory. Its README documents the original run at [57aebeb](https://github.com/mohamedazizelarbi/SYNAPSE/tree/57aebebfdd32b10d43c3a27107138d9dffec80ab). The commands above use the current checkout and require no ZIP extraction. To regenerate the figures from the archive, extract a working copy and follow the chart instructions inside.

| Evidence | Scope |
|---|---|
| A and B | Historical feasibility, catalogue coverage, field counts, language comparison and earlier ranking summaries |
| C | Frozen public snapshot, ten-option comparison, neural diagnostics, examples and timing observations |
| D and E | Earlier reranking, threshold selection and reduced abstract-term experiments |

The historical tables describe separate development studies. These commands do not recollect live OpenAlex data or rerun earlier acquisition and model comparisons. The public application uses pretrained E5 without local neural fine-tuning. The tests use authored questions and title rules. They cannot establish researcher suitability or willingness to collaborate. Independent human evaluation is on hold.

Archive SHA-256

~~~text
3961d0dc73731b2160ca61d1a05f735ed2d5dead5975131e28b7f4faf5bca27c
~~~
