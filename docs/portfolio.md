# MARK XLII — SYNAPSE
### Research partner discovery between Tunisia and South Korea

**Mohamed Aziz El Arbi · Business Information Systems · ESEN**

A student exploring water scarcity in Tunisia might ask how to make drinking water from the sea. A research group in South Korea might publish a paper on hydrogel-based seawater evaporation. SYNAPSE helps the student find that paper and decide whether its authors are worth approaching.

## What I built

I built a local search application around 11,305 screened OpenAlex author records and 19,528 publication titles. Users can describe a problem in English, inspect a dated publication behind each suggestion, compare up to three researchers and export a shortlist. Prior publications and paid API access are unnecessary.

I implemented keyword and statistical ranking, integrated the pretrained English E5 encoder for CPU inference and combined text and semantic results using weighted reciprocal ranks. The application shows whether the supporting title shares words with the query and explains how each ranking was made.

## What I learned

Historical Tunisia–South Korea co-authorship was too sparse for the proposed prediction study. I redirected the project towards an observable question. Can a person find relevant published work when their wording differs from the title?

On 16 deliberately paraphrased requests, Semantic E5 and Balanced each retrieved a title satisfying a predefined topic check for 12 requests. Two included a passing title with no shared topic words. A broad title match can still miss an important constraint. Independent assessors have yet to judge the suggested researchers.

## IEUM · 이음

I built the [Korean edition](../README.ko.md) for the reverse search. It pairs a multilingual encoder with an editable English interpretation and ranks evidence from Tunisian-affiliated researchers. On 30 paired requests, 16 Korean queries found a matching title among the first five results. Including same-paper abstracts brought that to 23. The corresponding English counts were 23 and 27. These results concern paper evidence. They cannot establish the suitability of the researchers.

## Reproduce the example

[Run SYNAPSE](../README.md) and select **Try E5 · Drinking water from the sea**. Compare the strict result with the [paper on seawater evaporation](https://doi.org/10.1002/solr.70450). Check the evidence before contacting an author.

[Technical report (PDF, 21 pages)](../portfolio/SYNAPSE-Technical-Report.pdf) · [Technical overview](technical.md) · [Data and credits](data.md)
