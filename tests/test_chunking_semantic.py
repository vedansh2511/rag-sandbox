from app.chunking.semantic import semantic_chunks


def test_empty_returns_no_chunks():
    assert semantic_chunks("") == []


def test_document_with_no_headings_still_chunks():
    text = "Just one paragraph.\n\nAnd another paragraph here."
    chunks = semantic_chunks(text, chunk_size=1200)
    assert len(chunks) >= 1
    assert all(c.metadata["strategy"] == "semantic" for c in chunks)
    # No heading → empty heading in metadata.
    assert chunks[0].metadata["heading"] == ""


def test_headings_become_chunk_boundaries():
    text = (
        "# Intro\n\nIntro body paragraph.\n\n"
        "# Methods\n\nMethods body paragraph.\n\n"
        "# Results\n\nResults body paragraph."
    )
    chunks = semantic_chunks(text, chunk_size=1200)
    headings = [c.metadata["heading"] for c in chunks]
    assert "Intro" in headings
    assert "Methods" in headings
    assert "Results" in headings


def test_oversized_section_is_split_within_heading():
    body = ("Sentence. " * 300).strip()  # ~3000 chars
    text = f"# Big Section\n\n{body}"
    chunks = semantic_chunks(text, chunk_size=600)
    big_chunks = [c for c in chunks if c.metadata["heading"] == "Big Section"]
    assert len(big_chunks) >= 2
    # Each split still carries the heading marker.
    assert all(c.text.startswith("# Big Section") for c in big_chunks)


def test_heading_prepended_to_chunk_text():
    text = "# Topic A\n\nContent A here."
    chunks = semantic_chunks(text, chunk_size=800)
    assert chunks[0].text.startswith("# Topic A")
    assert "Content A" in chunks[0].text
