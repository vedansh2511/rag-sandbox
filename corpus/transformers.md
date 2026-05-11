# The transformer architecture

The transformer is a neural network architecture introduced in 2017 in the paper "Attention Is All You Need". It replaced the recurrent and convolutional layers that had dominated sequence modelling with a single mechanism — self-attention — which lets every position in a sequence directly attend to every other position in a single layer.

The defining property of self-attention is that it computes pairwise interactions between tokens with no sequential dependency between time steps. This makes it dramatically more parallel than RNNs, which had to process tokens one at a time. The cost is quadratic memory in the sequence length, which is why long-context models invest heavily in efficient-attention variants.

A standard transformer block applies multi-head self-attention followed by a position-wise feed-forward network, with residual connections and layer normalisation around each. Encoder-only stacks (BERT-style) produce contextual embeddings of an input sequence and are well-suited to retrieval and classification. Decoder-only stacks (GPT-style) generate autoregressively and dominate modern language modelling. Encoder–decoder stacks (T5-style) are common in sequence-to-sequence work like translation and summarisation.

Almost every embedding model used in modern retrieval — including the BAAI/bge family that powers this project — is a transformer encoder. The embeddings you store in a vector database are the pooled hidden states of such a model.
