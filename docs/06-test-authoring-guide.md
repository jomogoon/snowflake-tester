# Test Authoring Guide

> Status: **DRAFT**
>
> Canonical language: English. See the
> [Korean reference](ko/06-test-authoring-guide.md).
>
> The company-specific VS Code and Snowflake connection, authentication, and
> verification procedure is intentionally left as TODO. Complete those items
> only after observing the approved company setup directly.

## 1. Purpose

This guide explains what a developer needs to prepare to test a Snowflake View
or SQL TVF, how to choose an oracle, and how to review test assets.

It is a design draft. Manifest syntax, fixture encoding, commands, and
environment names remain provisional until Phase 0 discovery and Phase 1
implementation confirm the existing DDL project conventions.

## 2. What a Test Case Needs

A complete business-logic test normally contains:

1. **Target object**
   - View or TVF identifier
   - DDL path
   - TVF arguments, if applicable
   - Output columns, Snowflake types, and business grain
2. **Test input mode**
   - `fixture`, `metadata`, `live-filtered`, or approved `snapshot`
   - Why that mode is appropriate for the test objective
3. **Logical source contracts**
   - Source names used by the transformation
   - Columns and Snowflake data types
   - Business key or grain
   - NULL, unit, currency, and timezone semantics
4. **Input data definition**
   - Small, deterministic rows for every relevant logical source
   - Or, for non-fixture modes, the bounded and reproducible selection rule
5. **Execution context**
   - Fixed as-of date
   - Fixed timezone and relevant session parameters
   - Explicit TVF arguments
6. **Oracle**
   - Expected rows, invariant, scalar value, contract, or allowed delta
7. **Comparison policy**
   - Keys, duplicate semantics, tolerances, and canonicalization
8. **Governance metadata**
   - Requirement or control ID
   - Business owner
   - Severity and change rationale

Not every test requires a complete expected-result file.

| Test type | Required oracle | Full expected rows |
|---|---|---:|
| Compile | Successful DDL creation | No |
| Schema contract | Expected columns, types, and signature | No |
| Exact business example | Expected output rows | Yes |
| No-rows invariant | Query that returns violating rows | No |
| Scalar expectation | Expected count, sum, or threshold | No |
| Differential | Baseline, candidate, cohort, allowed differences | No |
| Performance | Workload definition and budget | No |

## 3. Choosing the Right Oracle

### 3.1 Exact multiset

Use exact expected rows when:

- The input is small.
- The rule has a clear deterministic answer.
- Duplicate multiplicity matters.
- A past defect can be reproduced with a compact example.

Typical examples:

- Cancelled trades are excluded.
- The latest valid record wins.
- A rate is selected as of a fixed date.
- Rounding occurs after aggregation rather than before it.

Expected rows are compared as an unordered multiset. Row order is not part of
the contract, but duplicate counts are.

### 3.2 No-rows invariant

Use an invariant when the rule is naturally expressed as “no result may
violate this condition.”

Examples:

- No output business key is NULL.
- No account/instrument/date grain occurs more than once.
- No output date is later than the requested as-of date.
- No unmatched reference row survives the transformation.

The assertion passes when its SQL returns zero rows.

### 3.3 Scalar expectation

Use a scalar when only a control total matters.

Examples:

- Output row count is 3.
- Total quantity is 250.
- Market-value difference is within an approved tolerance.

Declare decimal tolerance explicitly. Do not compare financial decimal values
with an implicit floating-point rule.

### 3.4 Differential expectation

Use a differential test for real SOR compatibility. Do not manually author
every expected production row.

Compare the previous approved DDL and candidate DDL against the same logical
input and the same deterministic cohort. Record:

- Schema changes
- Row-count changes by business grain
- Control-total changes
- Keyed differences
- Explicitly approved differences

A differential test detects unintended change; it does not prove that the
baseline business rule was correct. Keep independently authored fixture tests.

For a `live-filtered` differential test, also declare:

- A deterministic, bounded cohort such as a fixed business-date range plus a
  stable key hash bucket
- How the cohort remains referentially closed across every joined source
- The approved baseline version and candidate version
- One Snowflake statement that reads both implementations from the same
  statement snapshot
- The keyed and aggregate differences to measure, including approved deltas
- Read-only/no-persistence rules and the evidence that may be retained
- Warehouse, statement-timeout, scan, and result-row budgets
- Query tag, query ID, and cost/evidence capture requirements

The test must fail safely rather than copy live SOR data when a consistent,
referentially closed cohort cannot be formed with approved read-only access.

## 4. Test Authoring Workflow

### Step 1 — State one business rule

Write one sentence that can be judged true or false.

Good:

> A trade with status `CANCELLED` contributes no position as of its cancellation
> date.

Too broad:

> Position calculation should work correctly.

Record the requirement, defect, ticket, or control ID where available.

### Step 2 — Define output grain

Before writing rows, define the expected uniqueness grain.

Example:

```text
one output row per
account_id + instrument_id + as_of_date + currency
```

Also define:

- Which source owns each key
- Whether duplicates are valid
- Whether the output may omit a source row
- How conflicting source rows are resolved

### Step 3 — Identify logical sources

List only the source contracts needed for this rule.

```yaml
sources:
  - logical_name: trades
    contract: tests/contracts/trades.yml
  - logical_name: instruments
    contract: tests/contracts/instruments.yml
```

The transformation should bind to logical sources. A fixture test must not
require a hard-coded PROD database name.

### Step 4 — Define source contracts

Conceptual draft:

```yaml
version: 1
logical_name: trades
owner: TBD
grain:
  - trade_id

columns:
  - name: trade_id
    type: NUMBER(38,0)
    nullable: false
  - name: account_id
    type: VARCHAR
    nullable: false
  - name: instrument_id
    type: VARCHAR
    nullable: false
  - name: trade_date
    type: DATE
    nullable: false
  - name: quantity
    type: NUMBER(20,6)
    nullable: false
  - name: status
    type: VARCHAR
    nullable: false
```

Include business semantics that a SQL type cannot express:

- Key and grain
- Unit and currency
- Effective timestamp or date
- Timezone
- Late-arrival and correction behavior
- NULL versus blank meaning

### Step 5 — Design the smallest fixture

Include only rows needed to distinguish correct from incorrect behavior.

For a cancellation rule, a useful fixture might contain:

- One active trade that must remain
- One cancelled trade that must be excluded
- One unrelated account proving isolation

Avoid production-like volume in a unit fixture. Add a separate performance or
live-filtered test if volume matters.

Conceptual `trades.csv`:

```csv
trade_id,account_id,instrument_id,trade_date,quantity,status
1,A001,IBM,2026-06-29,100.000000,ACTIVE
2,A001,IBM,2026-06-30,50.000000,CANCELLED
3,A002,MSFT,2026-06-30,20.000000,ACTIVE
```

CSV NULL encoding is not yet decided. A blank field must not be interpreted as
NULL until the Phase 1 manifest and loader define an explicit rule.

### Step 6 — Author the expected result independently

Conceptual `result.csv`:

```csv
account_id,instrument_id,as_of_date,quantity
A001,IBM,2026-06-30,100.000000
A002,MSFT,2026-06-30,20.000000
```

Rules:

- Calculate expected rows from the business rule, not from the current TVF.
- Keep calculations reviewable by a person.
- Add comments or a companion explanation for non-obvious financial math.
- Have a Business/Data Owner review meaningful expected-result changes.
- Do not overwrite expected data merely to make a failing candidate pass.

Current production output may help discover scenarios, but it is not the
authority for expected results.

### Step 7 — Declare invocation and comparison

Conceptual draft:

```yaml
version: 1

object:
  id: position_as_of
  type: table_function
  ddl: objects/functions/position_as_of.sql

invoke:
  arguments:
    as_of_date: "2026-06-30"

context:
  timezone: UTC

inputs:
  trades:
    file: input/trades.csv
    contract: tests/contracts/trades.yml

expect:
  type: exact_multiset
  file: expected/result.csv
  keys:
    - account_id
    - instrument_id
    - as_of_date
  tolerances:
    quantity: "0.000001"
```

This syntax is illustrative and must not be treated as implemented behavior.

### Step 8 — Add negative and boundary cases

For the same rule, consider separate focused cases for:

- Empty input
- NULL key or value
- Duplicate event
- Immediately before/on/after as-of date
- Correction arriving after the business date
- Tie-breaking between equal timestamps
- Decimal boundary and rounding
- Conflicting SOR values

Do not put every scenario into one large fixture. Small tests provide clearer
failures.

### Step 9 — Validate locally

Until the runner exists, this step is documentation-only.

TODO after Phase 1:

- Document the approved manifest-validation command.
- Document the dry-run/plan command.
- Document fixture and expected-file lint rules.
- Document how generated SQL is reviewed without executing it.

### Step 10 — Execute in Snowflake

Until the company connection setup and Phase 2 runner exist, this step is
documentation-only.

TODO after company environment inspection:

- Document the approved VS Code Snowflake extension or connection method.
- Document approved authentication without storing credentials in Git.
- Document UAT Role, Warehouse, database, and schema selection conventions.
- Document a safe read-only connection-verification procedure.
- Document how to prove the session cannot mutate PROD.
- Document bounded source-inspection query templates and scan limits.
- Document how query IDs and test output are captured.

## 5. Draft Directory Layout

```text
tests/
├── contracts/
│   ├── trades.yml
│   └── instruments.yml
└── cases/
    └── position_as_of/
        └── cancelled_trade_is_excluded/
            ├── test.yml
            ├── input/
            │   ├── trades.csv
            │   └── instruments.csv
            ├── expected/
            │   └── result.csv
            └── README.md
```

The case README should explain:

- Business rule
- Why each fixture row exists
- Expected calculation
- Requirement, defect, or control reference
- Business owner

This case-local layout and the centralized `tests/fixtures` plus
`tests/expected` layout shown in the repository overview are alternatives.
Phase 0 must inspect existing DDL-project conventions, and Phase 1 must choose
one layout before test assets are created. Do not maintain duplicate copies in
both layouts.

## 6. Comparison Rules

### NULL and blank

- NULL and blank are different unless the business contract says otherwise.
- CSV serialization must define an unambiguous NULL representation.
- Expected-result review must include NULL behavior.

### Decimal values

- Use Snowflake decimal types for financial values.
- Declare scale and comparison tolerance.
- Test rounding order at boundary values.
- Do not silently convert to binary floating point.

### Date and timestamp

- Fix as-of values in the test.
- Declare timezone and timestamp precision.
- Avoid `CURRENT_DATE` and `CURRENT_TIMESTAMP` in deterministic core logic.
- Add explicit boundary cases.

### Duplicates

- Preserve duplicate multiplicity in exact comparison.
- Do not rely on `EXCEPT` alone.
- Declare the expected business grain and duplicate policy.

### Row order

- Treat results as unordered unless ordering is an explicit published contract.
- If ordering is required, specify deterministic tie-break columns.

### Semi-structured values

- Define canonicalization for `VARIANT`, arrays, and objects before comparing.
- Do not assume textual JSON property order is meaningful.

## 7. Inspecting Real SOR Data

Real data inspection is useful for discovering:

- Actual value distributions
- NULL and duplicate patterns
- Date ranges
- Skew and join multiplicity
- Edge cases missing from requirements
- Whether proposed predicates are selective

It does not make PROD output the expected oracle.

### Company-environment TODO

Complete the following only while connected through the approved company VS
Code and Snowflake setup:

- TODO-CONNECTION-001: Record the approved VS Code extension or client.
- TODO-CONNECTION-002: Record authentication and credential-handling rules.
- TODO-CONNECTION-003: Record account, Role, Warehouse, and context-selection
  rules without committing real identifiers or secrets.
- TODO-CONNECTION-004: Define a safe read-only verification procedure.
- TODO-CONNECTION-005: Confirm whether UAT and PROD are separate accounts.
- TODO-CONNECTION-006: Confirm how each SOR View is provided.
- TODO-QUERY-001: Define approved bounded metadata/profile query templates.
- TODO-QUERY-002: Define row and byte-scan limits for exploration.
- TODO-QUERY-003: Define how query IDs and cost evidence are retained.
- TODO-DATA-001: Confirm whether any sampled row may be copied into a fixture
  and what de-identification/approval is required.

Record findings in `docs/implementation-discovery.md`. Do not paste
credentials, real customer identifiers, or unrestricted query results into the
repository.

## 8. Review and Approval

| Asset | Primary author | Required reviewer |
|---|---|---|
| DDL | DDL developer | Peer reviewer |
| Source contract | DDL developer/SOR steward | SOR or Data Owner |
| Synthetic fixture | DDL developer | Peer reviewer |
| Expected rows/control totals | DDL developer | Business/Data Owner |
| Tolerance or allowed delta | DDL developer | Business/Data Owner |
| Runner/framework | Platform/release owner | Framework CODEOWNER |

Expected-result changes deserve separate attention from implementation changes.
A candidate and its expected result changing together is not automatically
evidence that the candidate is correct.

## 9. Anti-Patterns

- Generate expected rows from the current implementation and commit them
  without independent review.
- Use poor-quality UAT SOR data as a unit-test oracle.
- Copy a full PROD table to prepare a fixture.
- Put real customer identifiers in fixture files.
- Use random samples that cannot be reproduced.
- Depend on current date, current timezone, current Role, or unordered output.
- Compare exact data with `EXCEPT` alone.
- Hide a business difference inside a wide tolerance.
- Combine many unrelated rules into one large fixture.
- Change expected results only to obtain a green pipeline.

## 10. Author Checklist

- [ ] One test describes one business rule.
- [ ] Output grain and key are explicit.
- [ ] Every logical source has a contract.
- [ ] Fixture rows are minimal and each has a reason.
- [ ] As-of date and session context are fixed.
- [ ] The oracle type fits the test purpose.
- [ ] Expected results were derived independently.
- [ ] Duplicate, NULL, decimal, date, and timezone semantics are explicit.
- [ ] No sensitive or real customer data is committed.
- [ ] Comparison does not depend on accidental row order.
- [ ] Business/Data Owner review is identified where required.
- [ ] Connection-dependent validation is marked `NOT_RUN` until actually run.

## 11. Draft Completion Criteria

This guide can move from `DRAFT` to an approved version after:

- Phase 0 confirms repository and DDL conventions.
- Company-approved VS Code/Snowflake setup is documented.
- Manifest and fixture encodings are implemented in Phase 1.
- One Pilot case runs successfully in UAT.
- Business/Data Owner reviews the expected-result workflow.
- Security approves real-SOR inspection and evidence handling.

## 12. Illustrative Repository Sample

The [position-as-of sample](../examples/position_as_of/README.md) contains one
synthetic `fixture` case and the
[local runner skeleton](../tools/snowflake_tester/README.md) contains offline
unit tests.

They are examples, not approved manifest, runtime, or layout decisions.
Snowflake execution is `NOT_RUN`.
