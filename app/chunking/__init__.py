from app.chunking.base import Chunk, ChunkingStrategy
from app.chunking.recursive import recursive_character_chunks

__all__ = ["Chunk", "ChunkingStrategy", "recursive_character_chunks", "chunk_text"]


def chunk_text(text: str, strategy: ChunkingStrategy, **kwargs) -> list[Chunk]:
    """Dispatch to the requested chunking strategy."""
    if strategy == "recursive":
        return recursive_character_chunks(text, **kwargs)
    if strategy == "semantic":
        from app.chunking.semantic import semantic_chunks  # lazy import

        return semantic_chunks(text, **kwargs)
    raise ValueError(f"Unknown chunking strategy: {strategy}")
