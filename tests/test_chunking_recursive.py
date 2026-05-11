from app.chunking.recursive import recursive_character_chunks


def test_empty_document_returns_no_chunks():
    assert recursive_character_chunks("") == []
    assert recursive_character_chunks("   \n\n  ") == []


def test_single_short_paragraph_is_one_chunk():
    chunks = recursive_character_chunks("Hello world. This is one short paragraph.", chunk_size=800)
    assert len(chunks) == 1
    assert "Hello world" in chunks[0].text
    assert chunks[0].index == 0
    assert chunks[0].metadata["strategy"] == "recursive"


def test_overlap_smaller_than_size_required():
    import pytest

    with pytest.raises(ValueError):
        recursive_character_chunks("foo", chunk_size=100, chunk_overlap=100)


def test_overlap_carries_tail_into_next_chunk():
    text = "A" * 500 + "\n\n" + "B" * 500
    chunks = recursive_character_chunks(text, chunk_size=600, chunk_overlap=50)
    assert len(chunks) >= 2
    # The second chunk should start with overlap from the first.
    assert chunks[1].text[:10].startswith("A") or "A" in chunks[1].text[:60]


def test_giant_single_word_still_chunks():
    # Pathological: no separators at all.
    text = "x" * 2500
    chunks = recursive_character_chunks(text, chunk_size=800, chunk_overlap=80)
    assert len(chunks) >= 3
    assert all(len(c.text) <= 1000 for c in chunks)  # generous bound; refinement is greedy


def test_chunks_are_indexed_sequentially():
    text = "\n\n".join(["paragraph " + str(i) * 200 for i in range(5)])
    chunks = recursive_character_chunks(text, chunk_size=400, chunk_overlap=40)
    assert [c.index for c in chunks] == list(range(len(chunks)))
