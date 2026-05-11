# Why production retrieval is almost always hybrid

A dense vector retriever and a sparse lexical retriever fail in essentially opposite ways, which is why combining them is the default in production systems rather than an optimisation.

Vector retrieval fails predictably on queries dominated by literal identifiers. Acronyms like RAG, BM25, or HNSW are tokenised by the embedding model into pieces — sometimes individual letters — whose embedded meaning has nothing to do with the concept the acronym names. A query for "What is RAG?" can return semantically-relevant-but-wrong passages about retrieval, augmentation, or generation as separate ideas, and miss the document that literally uses the term. Version strings, model names, error codes, and recent named entities the embedding model was not trained on share the same failure mode.

BM25 fails predictably in the inverse case: when the query and document share semantics but no vocabulary. "How can I keep my model's knowledge current?" returns nothing useful from a corpus that talks about "refreshing" or "updating" indexes. Synonymy is invisible to BM25; it is exactly what dense embeddings are designed to capture.

The classical fix is to run both retrievers in parallel and fuse their ranked outputs. Reciprocal Rank Fusion (RRF) is the most widely used merging algorithm. RRF assigns each chunk a score of 1/(k+rank) per retriever it appears in, summed across retrievers, with k typically set to 60. It uses only the ranks, not the raw scores, which sidesteps the awkward problem that vector cosine and BM25 live on incompatible scales.

The result is a retriever that catches the acronym queries by virtue of BM25's lexical exactness and the paraphrase queries by virtue of the embedding's semantic generalisation. It is not free — every query now runs through two retrievers — but the failure modes it eliminates are precisely the ones users notice most.
