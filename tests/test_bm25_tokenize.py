from app.retrieval.bm25 import tokenize


def test_lowercases():
    assert tokenize("Hello WORLD") == ["hello", "world"]


def test_preserves_acronyms_as_single_tokens():
    # The reason BM25 catches what vector search drops: 'RAG' stays atomic.
    assert "rag" in tokenize("Retrieval Augmented Generation (RAG)")


def test_keeps_digits_and_version_numbers():
    # Vector models trained pre-2024 often miss version strings; BM25 doesn't.
    tokens = tokenize("Python 3.11 and Postgres 16 with pgvector 0.7")
    assert "3" in tokens and "11" in tokens
    assert "16" in tokens
    assert "0" in tokens and "7" in tokens


def test_strips_punctuation():
    assert tokenize("hello, world!") == ["hello", "world"]


def test_empty_string():
    assert tokenize("") == []
