"""POST /eval — run the eval harness and return per-config metrics."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.eval import EvalItem, evaluate_all, format_markdown_table

router = APIRouter()


class EvalItemModel(BaseModel):
    query: str
    relevant_documents: list[str]


class EvalRequest(BaseModel):
    items: list[EvalItemModel] = Field(..., min_length=1)
    top_k: int = 5


class ConfigMetricsModel(BaseModel):
    config: str
    recall_at_1: float
    recall_at_3: float
    recall_at_5: float
    mrr: float
    n: int


class EvalResponse(BaseModel):
    results: list[ConfigMetricsModel]
    markdown_table: str


@router.post("/eval", response_model=EvalResponse)
def run_eval(req: EvalRequest) -> EvalResponse:
    items = [EvalItem(query=i.query, relevant_documents=i.relevant_documents) for i in req.items]
    results = evaluate_all(items, top_k=req.top_k)
    return EvalResponse(
        results=[ConfigMetricsModel(**r.__dict__) for r in results],
        markdown_table=format_markdown_table(results),
    )
