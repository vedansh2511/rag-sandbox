# Vector databases and pgvector

A vector database stores high-dimensional numeric vectors and supports efficient nearest-neighbour search over them. In a retrieval system the vectors are typically embeddings of text chunks — dense representations produced by a neural encoder — and "nearest" is defined by cosine similarity or inner product.

The defining engineering challenge is that exact nearest-neighbour search is linear in the number of vectors, which is unacceptable at scale. Production systems use approximate nearest-neighbour (ANN) indexes that trade a small amount of recall for orders of magnitude in latency. The two most common index families are HNSW (Hierarchical Navigable Small World graphs) and IVF (Inverted File index, often combined with product quantisation). HNSW typically gives better recall at low latency; IVF is more memory-efficient and easier to update.

pgvector is a Postgres extension that adds a `vector` column type and ANN index support, including both IVF and HNSW. Its main appeal is operational: a team that already runs Postgres can add semantic search without introducing a new database, without standing up a separate replication topology, and without paying a managed-service per-query fee. Vector queries can be combined with normal SQL filters, joins, and transactions, which simplifies pipelines that mix retrieval with row-level metadata.

The trade-off compared to a dedicated vector database like Pinecone or Weaviate is operational ceiling: pgvector scales further than people expect, but a single Postgres instance is not the right home for billions of vectors with sub-millisecond p99 requirements. For most application-tier retrieval workloads it is more than sufficient.
