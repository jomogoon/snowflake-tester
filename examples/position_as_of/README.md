# Position-As-Of Sample

> Status: **DRAFT / ILLUSTRATIVE**
>
> Snowflake validation: **NOT_RUN**
>
> See the [Korean reference](README.ko.md).

This synthetic example shows how target DDL, a logical source contract, input
rows, independently authored expected rows, and a test manifest can be kept
together.

Business rule:

> A trade with status `CANCELLED` contributes no position on the requested
> as-of date.

The example contains no real customer or SOR data. `ACCOUNT_A`, `ACCOUNT_B`,
`SEC_A`, and `SEC_B` are synthetic identifiers.

## Fixture Rationale

| Trade | Reason |
|---|---|
| `1` | Active `ACCOUNT_A`/`SEC_A` trade that must remain |
| `2` | Cancelled trade whose `50.000000` quantity must be excluded |
| `3` | Unrelated active account/instrument proving grouping isolation |

## Expected Calculation

- `ACCOUNT_A`/`SEC_A`: `100.000000`; the cancelled `50.000000` is excluded.
- `ACCOUNT_B`/`SEC_B`: `20.000000`.
- Output grain: account + instrument + fixed as-of date.
- Row order is ignored, duplicate multiplicity is preserved, and quantity uses
  an explicit zero tolerance because this fixture uses exact `NUMBER(20,6)`
  values.

Governance metadata is intentionally unresolved: the requirement reference is
`SAMPLE-ONLY` and the Business/Data Owner is `TODO`. Replace both only after
selecting a real Pilot and obtaining owner review.

## Files

- `ddl/position_as_of.sql`: illustrative SQL TVF with logical source/target
  placeholders
- `contracts/trades.json`: logical source contract
- `cases/cancelled_trade_is_excluded/test.json`: provisional manifest
- `cases/cancelled_trade_is_excluded/input/trades.csv`: three input rows
- `cases/cancelled_trade_is_excluded/expected/result.csv`: two expected rows

The JSON encoding and case-local directory layout are not architecture
decisions. They avoid adding a YAML dependency to this offline sample and must
be reconciled with the actual DDL project during Phase 0/Phase 1.

The expected file was authored directly from the stated business rule. It must
not be regenerated from the current TVF merely to make a test pass.

## Connection TODO

Do not execute this DDL until the company-specific items in
`docs/implementation-discovery.md` are completed:

- Approved VS Code client/extension and authentication
- UAT Role, Warehouse, database, and schema
- Logical-source rendering mechanism
- Allowed create/drop namespace
- Query tags, statement timeout, and evidence capture
- Verified inability to mutate PROD
