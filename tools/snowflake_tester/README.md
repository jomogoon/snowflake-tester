# Snowflake Tester Local Skeleton

> Status: **DRAFT / ILLUSTRATIVE**
>
> This is not the approved corporate runtime or a completed Phase 1 runner.
> See the [Korean reference](README.ko.md).

This dependency-free skeleton demonstrates three boundaries before any
Snowflake connection is introduced:

- Conservative validation and quoting of uppercase Snowflake identifiers
- Duplicate-preserving, NULL-safe exact-multiset assertion SQL generation
- A session protocol with an in-memory recording implementation

It deliberately does not include:

- A Snowflake connector or authentication
- Manifest parsing or DDL template rendering
- Fixture upload, object creation, or cleanup
- PROD/UAT account, Role, Warehouse, database, or schema names
- A claim that generated SQL has been accepted by Snowflake

## Run Offline Unit Tests

Use an approved corporate Python runtime when this is continued at work. No
Python version is pinned by this draft.

```bash
PYTHONPATH=tools/snowflake_tester/src \
python3 -m unittest discover -s tools/snowflake_tester/tests -v
```

The tests validate runner code only. Snowflake execution remains `NOT_RUN`
until the connection and read/write boundaries in
`docs/implementation-discovery.md` are completed.

## Next Implementation Boundary

After Phase 0 approves the runtime and dependencies:

1. Decide whether this package shape matches the existing DDL repository.
2. Decide the manifest and DDL-template mechanism.
3. Add `validate` and `plan` commands.
4. Keep execution behind `SnowflakeSession`.
5. Add the real connector only for the approved UAT scope.

Do not add production mutation or Grant management to this package.
