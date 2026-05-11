# Bi-encoders and cross-encoders

Two architectures dominate neural relevance scoring, and the difference between them shapes every retrieval pipeline that uses learned components.

A bi-encoder, sometimes called a dual encoder, encodes the query and the document independently through (typically) the same encoder, producing a vector for each. Relevance is the cosine similarity (or inner product) of those vectors. Because document vectors can be computed offline and indexed in a vector database, a bi-encoder can score millions of documents per query at low latency. This is the architecture used for first-stage retrieval — the embedding models you store in pgvector are bi-encoders.

A cross-encoder takes the query and a single document together as a joint input, runs them through one transformer, and outputs a relevance score directly. The model can attend across the query and document in the same forward pass, which is much more expressive than comparing two independently-produced vectors. Cross-encoders are routinely several points of NDCG better than bi-encoders on retrieval benchmarks.

The cost is that cross-encoders cannot be precomputed: every (query, document) pair requires its own forward pass. Running a cross-encoder over millions of documents per query is infeasible, which is why they are not used for first-stage retrieval.

The standard production pattern is two-stage: a fast bi-encoder (often combined with BM25 via RRF) selects a small candidate set — typically 20 to 100 documents — and a cross-encoder reranks that candidate set down to the final top few. The cross-encoder runs on a small enough input that its latency is manageable, while the recall of the first stage ensures the cross-encoder is choosing from a good pool. The MS-MARCO MiniLM cross-encoder used by this project is a canonical example.
