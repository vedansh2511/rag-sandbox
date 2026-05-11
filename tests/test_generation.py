"""Generation tests that don't require the Gemini API.

The refuse-on-empty path is the most important contract we have:
short-circuit before invoking the LLM. We can verify it without any
network or key.
"""
from app.generation import generate_answer, _format_context
from app.retrieval.types import Hit


def test_empty_hits_returns_refusal_without_invoking_model():
    answer = generate_answer("anything", [])
    assert "don't have relevant information" in answer


def test_format_context_numbers_chunks_starting_at_one():
    hits = [
        Hit(chunk_id="a", document_id="d1", document_title="Doc One", text="alpha", score=1.0, source="vector"),
        Hit(chunk_id="b", document_id="d2", document_title="Doc Two", text="beta", score=0.9, source="vector"),
    ]
    ctx = _format_context(hits)
    assert "[1]" in ctx and "[2]" in ctx
    assert "Doc One" in ctx and "Doc Two" in ctx
    assert "alpha" in ctx and "beta" in ctx
