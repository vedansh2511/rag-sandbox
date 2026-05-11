from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ChunkingStrategy = Literal["recursive", "semantic"]


@dataclass
class Chunk:
    text: str
    index: int
    metadata: dict = field(default_factory=dict)
