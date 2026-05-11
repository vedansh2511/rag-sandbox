from app.retrieval.hybrid import reciprocal_rank_fusion
from app.retrieval.types import Hit


def _hit(chunk_id: str, score: float = 0.5, source: str = "vector") -> Hit:
    return Hit(
        chunk_id=chunk_id,
        document_id="doc-" + chunk_id,
        document_title="Doc " + chunk_id,
        text="text " + chunk_id,
        score=score,
        source=source,
    )


def test_empty_inputs_yield_empty_output():
    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[], []]) == []


def test_single_list_preserves_order():
    hits = [_hit("a"), _hit("b"), _hit("c")]
    fused = reciprocal_rank_fusion([hits], k=60)
    assert [h.chunk_id for h in fused] == ["a", "b", "c"]


def test_chunk_in_both_lists_outranks_chunk_in_one():
    # 'a' appears at rank 1 in list1 and rank 2 in list2.
    # 'b' appears at rank 1 in list2 only.
    # 'a' should have higher RRF score: 1/61 + 1/62  >  1/61.
    list1 = [_hit("a"), _hit("x"), _hit("y")]
    list2 = [_hit("b"), _hit("a"), _hit("z")]
    fused = reciprocal_rank_fusion([list1, list2], k=60)
    assert fused[0].chunk_id == "a"


def test_score_matches_formula():
    list1 = [_hit("a")]              # rank 1
    list2 = [_hit("x"), _hit("a")]   # rank 2
    fused = reciprocal_rank_fusion([list1, list2], k=60)
    a = next(h for h in fused if h.chunk_id == "a")
    assert abs(a.score - (1 / 61 + 1 / 62)) < 1e-9


def test_source_is_set_to_hybrid():
    hits = [_hit("a", source="vector")]
    fused = reciprocal_rank_fusion([hits])
    assert fused[0].source == "hybrid"


def test_symmetric_inputs_yield_equal_scores():
    # 'a' appears at rank 1 in list1 and rank 2 in list2.
    # 'b' appears at rank 2 in list1 and rank 1 in list2.
    # By symmetry their RRF scores must be identical, regardless of raw scores.
    list1 = [_hit("a", score=999.0), _hit("b", score=0.001)]
    list2 = [_hit("b", score=0.001), _hit("a", score=999.0)]
    fused = reciprocal_rank_fusion([list1, list2])
    a = next(h for h in fused if h.chunk_id == "a")
    b = next(h for h in fused if h.chunk_id == "b")
    assert abs(a.score - b.score) < 1e-12
