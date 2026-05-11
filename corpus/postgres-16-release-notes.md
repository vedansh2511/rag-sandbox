# Postgres 16 — selected release notes

Postgres 16 shipped in September 2023. It is an incremental release in the sense that it does not change Postgres's architecture, but it lands a substantial set of performance and replication improvements.

Logical replication received the largest set of changes. A standby can now act as a publisher for logical replication, which previously required the primary to do all the work. Initial table synchronisation can run with binary format and in parallel, which materially shortens the time to bring a new subscriber online for large tables.

The planner gained the ability to parallelise hash joins where the inner relation does not fit in a single worker's memory budget, and aggregate queries that combine `DISTINCT` or `ORDER BY` inside the aggregate are now parallelisable. The CPU efficiency of `COPY` was improved, particularly for wide tables.

SQL/JSON received a substantial language-level expansion, including the `JSON_ARRAY`, `JSON_OBJECT`, and related constructors, and richer support for the SQL/JSON path language. These bring Postgres closer to the SQL:2023 standard.

Postgres 16 is also the first release to ship with built-in support for `regexp_substr`, the standard regex function for capturing a substring, which had previously required the older `substring(... from ...)` form.

For users running pgvector, Postgres 16 is the practical baseline today: most pgvector container images target Postgres 16 because it gives a clean planner story for filtering plus ANN search.
