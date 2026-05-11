# Notable changes in Python 3.12

Python 3.12 shipped in October 2023 and introduced a set of changes that mostly land below the visible API surface but matter for performance and tooling.

The headline feature is a more compact and more efficient implementation of per-interpreter state, which unlocks subinterpreters as a viable concurrency primitive in CPython. Subinterpreters share a process but maintain separate state, including separate GILs in 3.12's experimental implementation. The motivation is to make parallelism in pure-Python code possible without the cost of process startup.

Error messages received a substantial round of improvements. Suggestions for misspelled attributes and names have been refined; common mistakes such as `self.` omissions, missing imports of standard modules, and wrong-keyword-argument typos now produce more pointed diagnostics. This is a continuation of the error-message work that started in 3.10.

The f-string grammar was rewritten as part of the standard PEG parser rather than a separate ad-hoc parser. The practical effect is that f-strings now accept any valid Python expression inside them, including quotes that match the outer quotes and backslashes — restrictions that previous versions enforced largely by accident of the old implementation.

On the typing side, PEP 695 introduces a new generic syntax that replaces the older `TypeVar`-based form for many cases, and `type` statements offer a clean way to declare type aliases.
