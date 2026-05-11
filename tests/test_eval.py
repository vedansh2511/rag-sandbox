from app.eval import _first_relevant_rank, _recall_at, format_markdown_table, ConfigMetrics
from app.retrieval.types import Hit


def _hit(title: str) -> Hit:
    return Hit(
        chunk_id="c",
        document_id="d",
        document_title=title,
        text="t",
        score=1.0,
        source="vector",
    )


def test_recall_at_k_hits_when_relevant_in_topk():
    hits = [_hit("Other"), _hit("Other"), _hit("Target")]
    assert _recall_at(hits, {"Target"}, 5) == 1.0
    assert _recall_at(hits, {"Target"}, 3) == 1.0
    assert _recall_at(hits, {"Target"}, 2) == 0.0
    assert _recall_at(hits, {"Target"}, 1) == 0.0


def test_recall_at_k_zero_when_no_relevant():
    hits = [_hit("A"), _hit("B")]
    assert _recall_at(hits, {"Target"}, 5) == 0.0


def test_first_relevant_rank_returns_one_indexed():
    hits = [_hit("X"), _hit("Target"), _hit("Y")]
    assert _first_relevant_rank(hits, {"Target"}) == 2


def test_first_relevant_rank_returns_none_when_missing():
    hits = [_hit("X"), _hit("Y")]
    assert _first_relevant_rank(hits, {"Target"}) is None


def test_markdown_table_contains_header_and_rows():
    results = [
        ConfigMetrics(config="vector", recall_at_1=0.5, recall_at_3=0.75, recall_at_5=0.9, mrr=0.6, n=10),
        ConfigMetrics(config="bm25", recall_at_1=0.4, recall_at_3=0.6, recall_at_5=0.8, mrr=0.5, n=10),
    ]
    table = format_markdown_table(results)
    assert "Recall@1" in table
    assert "vector" in table
    assert "0.500" in table
    assert table.count("\n") == 3  # header + sep + 2 rows
