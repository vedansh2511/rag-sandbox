# Document chunking strategies

Chunking is the first decision in a retrieval pipeline, and it has more influence on end-to-end answer quality than most teams expect. The goal is to break a document into pieces small enough that an embedding can faithfully summarise them, and large enough that an LLM has the context it needs to answer.

The simplest strategy is fixed-size character chunking. Pick a chunk size, pick an overlap, walk the document, and emit windows. It is fast, predictable, and topic-blind: chunk boundaries fall wherever the window happens to end, often mid-sentence and frequently mid-thought. A common refinement is recursive character chunking, which prefers to split at paragraph breaks, then at sentence breaks, then at words, then at characters — backing off through a hierarchy of separators until a window fits.

Semantic chunking, in the heading-aware sense, splits on the document's own structure. For markdown, that means treating each heading as the start of a section and keeping section content together. This produces chunks with coherent topics, at the cost of variance: some sections are short, some are long, and the inconsistency interacts badly with BM25's length normalisation.

There is no universally best strategy. Recursive chunking is the right default for unstructured prose. Heading-aware chunking wins when the corpus has consistent, meaningful structure — engineering docs, well-edited articles, FAQs. The harder corpora are messy: long unsegmented PDFs, conversational transcripts, code-embedded prose. These benefit from custom strategies and, increasingly, from learned chunkers that predict topic boundaries directly.

The most important property of a chunker is rarely "highest recall" in a benchmark. It is "behaves predictably enough that you can debug failures." Variance in chunk size and content is what makes retrieval pipelines hard to reason about.
