# Retrieval-Augmented Generation (RAG)

Retrieval-Augmented Generation, or RAG, is a technique for grounding the output of a large language model in an external corpus of documents. Instead of relying solely on the parametric knowledge baked into the model's weights at training time, a RAG system retrieves relevant passages at query time and injects them into the prompt as context.

The motivation is twofold. First, LLM weights are static; the knowledge inside them is frozen as of the training cutoff. RAG sidesteps this by letting the model read fresh documents on demand, which is the cheapest way to keep a deployed system's knowledge up to date. Second, retrieved passages give the model concrete material to cite, which makes ungrounded fabrication easier to detect and easier to refuse.

A standard RAG pipeline has three moving parts: an ingestion step that chunks documents and stores embeddings in a vector database; a retrieval step that finds the chunks most relevant to a user query; and a generation step that prompts the LLM with those chunks as context and asks for an answer with citations.

The most consequential design decision in a RAG system is rarely the choice of language model. It is the retrieval pipeline: how documents are chunked, how candidates are ranked, and how the system behaves when retrieval finds nothing relevant. A well-tuned retriever paired with a smaller generator usually outperforms a frontier generator on a poor retriever.
