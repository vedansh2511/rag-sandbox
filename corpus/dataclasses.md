# Python dataclasses

`dataclasses` is a standard library module, added in Python 3.7, that uses class decorators and type annotations to generate the boilerplate methods of simple data-holding classes — `__init__`, `__repr__`, `__eq__`, and so on — from the field annotations alone.

A dataclass declaration looks like an ordinary class with annotated attributes and a `@dataclass` decorator:

```python
from dataclasses import dataclass

@dataclass
class Hit:
    chunk_id: str
    score: float
    source: str
```

The decorator inspects the annotations and synthesises the constructor, the representation, and the equality methods. Field defaults can be plain values for immutable defaults, and `field(default_factory=...)` for mutable ones — `list`, `dict`, anything where each instance needs its own object.

Dataclasses are usefully positioned between plain tuples (anonymous, positional, no method generation) and full classes (manual `__init__` and friends). They are the right tool for value-like aggregates: search results, configuration bundles, parsed-out fragments of input.

For cases that need runtime validation — request bodies, configuration loaded from disk — Pydantic models are typically a better fit, since they validate types and coerce values rather than just storing them. Pydantic and dataclasses coexist comfortably: dataclasses inside the application, Pydantic at the system boundary.

The `frozen=True` option makes a dataclass immutable, which is useful for hashable settings objects and for catching accidental mutation in code that treats results as values.
