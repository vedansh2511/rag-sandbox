# Chunking strategies

Two chunkers ship in this project: `recursive` and `semantic`. They are not equivalent. Each fails in characteristic ways, and the choice between them is corpus-dependent. This document names those failure modes and gives the rule for when to use which.

## Recursive character chunking

`app/chunking/recursive.py` walks a hierarchy of separators — `\n\n`, then `\n`, then `. `, then `" "`, then character — and packs the resulting pieces into windows of `chunk_size` characters with `chunk_overlap` characters of trailing context carried into the next window. Defaults are 800 and 100.

**What it does well.** Fast. Predictable. Idempotent: the same input always produces the same chunks. Robust to documents that lack structure — flat prose, transcripts, scraped pages. The recursive backoff means we usually split at a paragraph boundary, occasionally at a sentence, rarely mid-word.

**How it fails.** It is structurally blind. A chunk boundary will frequently fall in the middle of a thought because the algorithm has no way to know where one ends and the next begins. Consider this excerpt from `corpus/hybrid-search-rationale.md`:

> ...Reciprocal Rank Fusion (RRF) is the most widely used merging algorithm. RRF assigns each chunk a score of 1/(k+rank) per retriever it appears in, summed across retrievers...

If the 800-char window happens to close after the first sentence, the definition of RRF and its scoring formula end up in different chunks. The retriever can pull the first chunk in response to a query about RRF and never surface the second. Overlap (the trailing 100 characters carried into the next chunk) mitigates this in expectation but does not eliminate it.

**When to use it.** Default. It is the right choice for any corpus where you do not have strong, consistent structural cues to exploit.

## Heading-aware semantic chunking

`app/chunking/semantic.py` splits on markdown heading boundaries first, then packs paragraphs within each section up to a target size, splitting oversized paragraphs on sentence boundaries. The heading text is prepended to each emitted chunk so that section context travels with the content.

**What it does well.** Chunks correspond to topics, not character windows. The chunk that talks about RRF stays whole. Retrieval against a query about "RRF" returns a single chunk that contains both the definition and the formula. For a corpus like `corpus/` in this project — short, heading-organised, well-edited — semantic chunking produces noticeably cleaner candidate lists.

**How it fails.** Variance in chunk size. A section can be 50 characters long or 4,000. Two failure modes follow:

1. *Length normalisation in BM25* is calibrated against the corpus average. Very short chunks score artificially high; very long chunks score artificially low. Hybrid retrieval that uses BM25 alongside vector search becomes harder to reason about.
2. *Cosine similarity over long documents* is meaningfully worse than over short ones. The embedding has to compress a longer span into a single 384-dimensional vector, and the resulting representation drifts toward the average of the section's content rather than capturing any specific point.

The other failure mode is silent: semantic chunking is only as good as the document's structure. A corpus without consistent heading discipline — long unsegmented PDFs, messy transcripts, code-embedded prose — degrades into "one chunk per document," which defeats the purpose.

**When to use it.** Corpora with consistent, meaningful headings: engineering docs, API references, well-edited articles, FAQs, anything authored with structure in mind.

## How to decide

The eval harness in `app/eval.py` exists in part to settle this argument empirically per corpus. Ingest the same corpus once under each strategy, run the eval, and compare recall@k. The current state of `eval_set.json` includes queries that exercise both lexical and paraphrase failure modes, so the comparison surfaces both retrievers' behaviour. The repo defaults to `recursive` because it is the safer choice when you don't know the corpus.
