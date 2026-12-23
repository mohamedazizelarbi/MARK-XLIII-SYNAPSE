# Data and attribution

## IEUM · Korean edition

The [IEUM snapshot](../ieum/index/manifest.json) is separate from the original English data below. It includes public author display names, dated Tunisian affiliations and original work titles. Its unordered BM25 weights use hashed column keys. No original abstract text or token order is included. See [IEUM data and model attribution](../ieum/README.md) and the [paired test](../ieum/evaluation/README.md).

## Screened OpenAlex metadata

The [catalogue](../snapshot/catalogue.json.gz) is a fixed research sample from [OpenAlex](https://openalex.org/), whose [data policy](https://help.openalex.org/access/pricing/) describes metadata reuse under CC0. See the [licence distinction](https://help.openalex.org/data/licenses/) for the underlying publications. OpenAlex identifiers and DOI links are included so that readers can inspect the sources.

The catalogue is UTF-8 JSON compressed with gzip. It contains only the fields needed for this app.

| Field | Contents |
|---|---|
| labels | OpenAlex author ID to display name and an ORCID-present flag |
| profiles | Author ID to publication IDs, affiliations on those works and a joint Tunisia–Korea indicator |
| documents | Work ID to title, publication date and DOI when available |
| terms | Repeated token counts for 1,300 works whose source was marked CC BY by OpenAlex |

The term tables are unordered frequency features from eligible 2021–2023 records. The transformation lowercases and keeps repeated alphabetic words of 4–35 characters. Use the work ID to look up its title, DOI, full author list and publisher licence on OpenAlex. The catalogue excludes abstract text, word positions, article files, contact information, raw API responses, personal queries, bookmarks and reviewer notes. It contains identifiable public bibliographic records. Please check for namesakes and changed affiliations.

The sample uses 2021–2023 and 2026 publications indexed during collection in December 2026. It is neither exhaustive nor a current staff directory. The records attributed to South Korea reflect publication affiliations. The team excluded 2024–2025 from this catalogue.

## Search assets

[English E5-small-v2](https://huggingface.co/intfloat/e5-small-v2) is a pretrained retrieval model published under MIT according to its model card. [The downloader](../e5_files.py) requests the pinned tokenizer and ONNX weights from Hugging Face and checks their identifiers. The repository includes the normalised title vectors produced with that revision. Rows in titles.npy follow sorted OpenAlex work IDs, one float32 vector of 384 values per title. The [manifest](../snapshot/manifest.json) records the counts, revision and checksums.

## Interface

The globe uses [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) geography via world-atlas. The two routes are illustrative. The [atlas notice](../ui/atlas-LICENSE.txt), [Inter licence](../ui/inter-LICENSE.txt) and [Manrope licence](../ui/manrope-LICENSE.txt) accompany the distributed assets. Dependencies installed by pip retain their respective licences. These notices do not assign a general licence to the project code.
