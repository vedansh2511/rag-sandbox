# Hybrid search: why pure vector retrieval is the wrong default

Production RAG retrieval pipelines are almost always hybrid. This is not an optimisation, and not a controversial position — it is the consequence of the fact that dense vector retrieval and lexical (BM25) retrieval fail in essentially opposite ways, and that the failures vector retrieval has on its own are the failures users notice most quickly.

This document makes the argument concrete: it names the categories where vector retrieval fails, shows where BM25 also fails, and explains how Reciprocal Rank Fusion (RRF) combines them without requiring score normalisation.

## Where pure vector retrieval fails

### Acronyms

The corpus contains the term `RAG` in `corpus/rag.md`. A user asks: "What does RAG stand for?" An embedding model is asked to produce a single 384-dimensional vector that captures the meaning of this query.

`RAG` is tokenised into pieces. Depending on the tokeniser it may end up as the single subword `RAG`, the byte-pair `R`+`AG`, or as the three letters `R`+`A`+`G`. The pieces almost certainly appear elsewhere in the corpus in unrelated contexts — `R` as a programming language, `AG` as a chemistry abbreviation, `RAG` itself as a noun meaning "a piece of cloth." The query embedding ends up close to passages about any of those, and not close to the passage that literally defines the acronym, because the acronym's definition is a *naming* relation, not a *semantic* one.

BM25 catches this trivially. The literal token `RAG` appears in exactly one document. The token frequency dominates the score. The right document ranks first.

### Version strings and named entities

`corpus/python-3-12-changes.md` describes changes in Python 3.12. A query of "What changed in Python 3.12?" needs to land on this document, not on `corpus/python-asyncio.md` (which is *about* Python but does not mention 3.12).

Vector similarity over a query containing a version number is unreliable in a way that's easy to underestimate. The embedding model encodes "Python 3.12" as a sequence of subword tokens; the cosine similarity between this query and `corpus/python-asyncio.md` is competitive with the similarity to `corpus/python-3-12-changes.md`, because both documents have heavy "Python" content and the discriminating token "3.12" contributes only a fraction of the average. Vector retrieval frequently returns the wrong one.

BM25 catches this trivially. `3.12` is a rare token. Length normalisation makes a short release-notes document with several mentions of `3.12` outscore a longer general document with one mention.

### Single-token typos

Less critical for this corpus, but worth naming: misspellings like `pgvecter` (instead of `pgvector`) produce embeddings that drift unpredictably from the correct query's embedding. BM25 obviously also fails — the misspelled token does not appear — but BM25's failure is *recoverable* with a stemmer or fuzzy match, while the vector retriever's failure is opaque.

## Where BM25 fails

BM25 only matches what the query and document have in common at the vocabulary level. The reverse failure mode is queries and documents that are about the same thing in different words. Consider the query `"How can a language model keep its knowledge current after training?"`. The relevant document is `corpus/rag.md`. The relevant chunk says:

> ...LLM weights are static; the knowledge inside them is frozen as of the training cutoff. RAG sidesteps this by letting the model read fresh documents on demand, which is the cheapest way to keep a deployed system's knowledge up to date...

The query says `current after training`. The document says `up to date`, `fresh`, `training cutoff`, `static weights`. The shared vocabulary is `training` and `knowledge` and `model`. BM25 is not going to rank this document highly.

Vector retrieval handles it natively. The embedding model was trained on a great deal of text where "keep current" and "stay up to date" co-occur with very similar contexts; the cosine similarity between the two phrasings is high.

## How RRF combines them

A combined retriever needs a way to merge two ranked lists from retrievers that score on incompatible scales — cosine similarity is bounded between -1 and 1; BM25 scores are unbounded positive numbers whose magnitude depends on corpus-level statistics. Weighting the raw scores against each other and tuning the weight is a fool's errand: the right weight depends on the corpus.

Reciprocal Rank Fusion ignores the scores entirely. For each retriever, it converts the ranked list into rank positions (1, 2, 3, …) and assigns each chunk a contribution of `1 / (k + rank)`. A chunk that appears in multiple retrievers sums its contributions. `k=60` is the value from the original RRF paper (Cormack et al., 2009); the algorithm is robust to small changes in `k`.

The properties that make RRF a good default:

- **It uses only ranks.** This sidesteps the score-normalisation problem entirely. Any retriever that produces a ranking can be plugged in without per-corpus tuning.
- **It is bounded.** A chunk's RRF score is at most `1/(k+1) ≈ 0.016` per retriever it appears in. Adding more retrievers is additive, not multiplicative, so an aggressive ensemble cannot let one retriever dominate.
- **It rewards consensus.** A chunk that appears in the top 5 of both retrievers outranks a chunk that appears at rank 1 of one and is missing from the other. This is usually the right behaviour: consensus across retrievers with different inductive biases is a strong signal.

The implementation is `app.retrieval.hybrid.reciprocal_rank_fusion`. It is twelve lines of executable code, and the tests in `tests/test_rrf.py` cover the symmetric-input, single-input, and rank-vs-score properties.

## The reranker on top

Hybrid retrieval with RRF is the right default. The optional cross-encoder reranker (toggled with `?rerank=true`) sits on top of it: hybrid retrieval is asked for 20 candidates, the cross-encoder rescores those 20, and the top `top_k` survive.

The cross-encoder makes its scoring decision with full joint attention across the query and document, which is more expressive than any score that can be computed by comparing independent embeddings. The cost is per-(query, document) latency that scales linearly with candidate count. The candidate count is small (20 by default), so the latency is acceptable; it is logged in the `latency_ms.rerank_ms` field on every response so the cost stays visible.

When the reranker helps and when it does not is best answered empirically per corpus. The eval table in `README.md` compares the four configurations on this project's eval set.
