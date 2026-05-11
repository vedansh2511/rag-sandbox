"""Grounded answer generation via Gemini 2.5 Flash.

Design decisions worth surfacing in docs/tradeoffs.md:

* **Refuse-on-no-context.** If retrieval returns nothing, we never call the
  model — we return a fixed refusal. The cheapest way to prevent
  ungrounded hallucinations is to not invoke the LLM at all.
* **Cite-by-index.** Chunks are numbered [1], [2], …; the system prompt
  instructs the model to attach those tags. Models are far more reliable
  at copying a short literal token than at synthesising a JSON citation
  schema, so this is the lowest-friction grounding signal.
* **Temperature 0.2.** Slight non-zero so the model doesn't lock into a
  single phrasing on retried calls; low enough to keep answers stable.
"""
from __future__ import annotations

from typing import Sequence

from app.config import settings
from app.retrieval.types import Hit

_REFUSAL = (
    "I don't have relevant information in the indexed documents to answer that."
)

_SYSTEM_PROMPT = """You are a careful research assistant answering questions strictly from the CONTEXT provided.

Rules:
1. Use ONLY facts present in CONTEXT. Do not draw on outside knowledge.
2. Cite every claim with the bracketed chunk number it came from, e.g. "Transformers use self-attention [2]."
3. If CONTEXT does not contain the answer, reply exactly: "I don't have relevant information in the indexed documents to answer that." Do not speculate.
4. Be concise. Prefer 2-4 sentences over paragraphs.
""".strip()


def _format_context(hits: Sequence[Hit]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        blocks.append(f"[{i}] (from: {h.document_title})\n{h.text}")
    return "\n\n".join(blocks)


def generate_answer(query: str, hits: Sequence[Hit]) -> str:
    """Generate a grounded answer with [n] citations. Refuses if no hits."""
    if not hits:
        return _REFUSAL
    if not settings.gemini_api_key:
        return "(generation disabled: GEMINI_API_KEY not set)"

    # Lazy import — google-genai has noticeable import cost.
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    user_prompt = (
        f"QUESTION:\n{query}\n\n"
        f"CONTEXT:\n{_format_context(hits)}\n\n"
        f"Answer the question using only the CONTEXT. Cite chunks like [1], [2]."
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=_SYSTEM_PROMPT,
            temperature=0.2,
        ),
    )
    return (response.text or "").strip() or _REFUSAL
