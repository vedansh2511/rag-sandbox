# Eval methodology — and what most prototypes get wrong

Most RAG prototypes never get evaluated. The ones that do are usually evaluated badly: a handful of queries the author found impressive, scored by feel rather than by metric, with no comparison to alternatives. The result is a system that performs well on a tutorial-grade demo and quietly underperforms on the real workload, and a team that has no instrument for noticing the gap.

This document describes how this project evaluates retrieval and explains the deliberate choices that depart from the default LLM-as-judge methodology.

## Recall@k, not precision

For a retrieval-augmented system, the central question is: *did we put a chunk that grounds the answer in front of the generator?* If yes, the generator usually handles things. If no, the system either hallucinates or refuses. **Recall@k**, defined as the fraction of queries for which at least one relevant chunk appears in the top-k retrieved results, measures exactly this.

Precision matters less for RAG than people assume. Irrelevant chunks in the context window are usually fine: a well-prompted generator (and this project's generator is prompted to refuse when context is irrelevant) will ignore them. Missing chunks, by contrast, are unrecoverable — the generator cannot answer from material it never received.

We report recall@1, recall@3, and recall@5, plus Mean Reciprocal Rank (MRR), which is `1/rank_of_first_relevant`. MRR rewards systems that put the right chunk early — useful when the top of the candidate list dominates the prompt's attention.

## Document-level labels, not chunk-level labels

The standard format for retrieval eval sets is `(query, relevant_chunk_ids)`. We diverge from this and label `(query, relevant_documents)` instead. Two reasons:

1. **Chunk IDs are UUIDs minted at ingest time.** They don't survive re-chunking, they don't survive re-ingestion, and they're not human-meaningful. Labeling by document title means the eval set is a stable artifact that lives in git alongside the corpus and remains useful across every change to chunking parameters or strategy.
2. **For RAG, document-level coverage is what matters.** The question "did the right *document* end up in the candidate set" is the right one to ask when the downstream generator will pull the relevant facts from whichever chunks arrive. Chunk-level exact match overstates the retriever's sensitivity to chunking choices, which is a separate axis we want to control independently.

The eval set (`eval_set.json`) records each query alongside `relevant_documents` (a list of document titles), and the harness counts a hit at rank `r` when any top-r result's `document_title` is in that list.

## Why not LLM-as-judge

LLM-as-judge — asking a strong model to grade answers — is fashionable, fast, and badly biased. Three failure modes that are well-documented in the literature and easy to reproduce:

- **Self-preference.** Models grade their own outputs higher than other models' outputs of equivalent quality. This is well-replicated in published evals and is the main reason judge models cannot be used to compare two systems that share a base model family.
- **Length bias.** Judges prefer longer answers even when length adds nothing substantive. Systems that pad their outputs score higher on LLM-judge eval and indistinguishably on human eval.
- **Format bias.** Bullet-pointed answers and answers with code blocks score higher than equally-correct prose. This is exploitable, and prompt-tuners exploit it.

These biases are not fatal — LLM-as-judge is useful for relative comparisons on a fixed system, where the biases cancel — but they make it the wrong primary metric for evaluating retrieval. Recall@k on a hand-labeled set is biased only by the labels themselves, which is a problem you can inspect and fix.

## Constructing the eval set

The labels in `eval_set.json` were written by hand against the small corpus in `corpus/`. The queries were chosen to span the failure modes documented in `docs/hybrid-search.md`:

- **Acronym queries** that vector retrieval fails on (`RAG`, `BM25`, `HNSW`, `pgvector`).
- **Version-string queries** that vector retrieval fails on (`Python 3.12`, `Postgres 16`).
- **Paraphrase queries** that BM25 fails on (queries asking "how can a model stay current" against a document that says "up to date" and "fresh").
- **Semantic queries** where both retrievers should perform reasonably (general technical questions).

A `category` field is attached to each item so that aggregate metrics can be sliced by failure mode. The breakdown shows how each retriever's performance distributes across these categories, which is a more honest summary than a single recall number that averages over all of them.

## Bias and caveats this eval does not address

- The eval set is small (15 items) and constructed by the same author who built the system. Both numbers and categories should be read as illustrative, not authoritative.
- Document-level labels are an approximation. A query whose answer requires combining facts from two documents will be marked as a hit even if only one document was retrieved. This is the right trade-off given the chunk-ID instability discussed above, but it does limit what the metric can detect.
- The eval measures retrieval quality, not answer quality. A generator that fabricates plausible-but-wrong answers from correctly-retrieved chunks would not be caught here. Generation eval is out of scope for this project.

The most honest framing for the recall@k table in the README is: this is the comparison between four retrieval configurations on a small, hand-built eval set, intended to show that hybrid + rerank beats pure vector retrieval on this corpus. The methodology that produced it is the methodology that scales — the corpus and the eval set are the parts that have to grow.
