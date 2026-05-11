# Type hints in Python

Python type hints are an optional, gradual type system layered on top of the language's runtime. They are not enforced at runtime in the standard interpreter; instead they are consumed by external checkers such as mypy or pyright, by IDEs for autocomplete and refactoring, and by runtime tools that opt in to reading them (notably Pydantic and FastAPI).

The core idea is that you annotate a name with a description of the values it is allowed to hold: `count: int`, `name: str`, `users: list[User]`. Functions annotate their parameters and return type: `def greet(name: str) -> str`. Generic containers, union types, optional values, callables, and protocols all have corresponding constructs in the `typing` module, and modern Python lets you write most of them with native syntax — `list[int]`, `int | None`, `X | Y` — rather than the older `List[int]` and `Optional[int]` forms.

The cultural shift in modern Python codebases is that type hints are no longer optional in any meaningful sense for non-trivial projects. They serve as the most reliable form of inline documentation, they enable refactoring tooling that would otherwise be unsafe in a dynamic language, and they let frameworks like FastAPI derive runtime behaviour — request validation, response serialisation, OpenAPI schemas — directly from the function signature.

The escape hatch for cases where the type system cannot express what you mean is `typing.Any`. Using it is fine; using it without thinking about it is not.
