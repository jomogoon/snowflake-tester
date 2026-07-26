# Target Architecture

> Canonical language: English. See the
> [Korean reference](ko/02-target-architecture.md).

## 1. Architecture Summary

Use Snowflake as both the system under test and the test execution engine. The
external runner does not process data; it only:

1. Builds the execution plan
2. Creates isolated namespaces
3. Prepares source bindings and fixtures
4. Deploys View/TVF DDL from Git
5. Runs assertions and determines verdicts
6. Collects query metadata and evidence
7. Performs safe cleanup

Do not build a platform that copies large datasets into a test environment.
Use synthetic fixtures for functional correctness, and use metadata checks plus
read-only, no-copy differential checks for live SOR compatibility.

## 2. Architecture Principles

1. **Snowflake-native execution**
   Compile and execute Views and TVFs in actual Snowflake.

2. **No-copy by default**
   Exclude full SOR copies and routine snapshots from the default path.

3. **Known oracle**
   Use small fixtures and explicit expected results rather than uncertain UAT
   data as the business-logic oracle.

4. **Replaceable source binding**
   Do not couple core logic directly to environment-specific physical SOR
   names.

5. **Same input, two implementations**
   In differential tests, baseline and candidate use the same source binding
   and statement snapshot.

6. **Repository co-location**
   Manage target DDL and business tests in the same repository and commit.

7. **Infrastructure separation**
   Manage Roles, Grants, Warehouses, and Network Policies in the Terraform
   project.

8. **Least privilege and no raw leakage**
   CI may mutate only approved namespaces; PROD is read-only. Raw failing rows
   are not stored or printed by default.

9. **Advisory before blocking**
   Promote tests to release-blocking Gates only after validating stability and
   cost during the Pilot.

## 3. Logical Components

```mermaid
flowchart TB
    G["Git DDL repository<br/>DDL · contracts · tests"] --> CI["Existing CI pipeline"]
    CI --> R["Snowflake test runner"]

    subgraph CP["Control plane"]
        R
        M["Test manifest compiler"]
        O["Result formatter<br/>JUnit · JSON"]
        R --> M
        R --> O
    end

    subgraph EP["Snowflake execution plane"]
        I["Run-scoped INPUT"]
        B["BASELINE implementation"]
        C["CANDIDATE implementation"]
        A["Assertion engine"]
        E["Test evidence"]
        I --> B
        I --> C
        B --> A
        C --> A
        A --> E
    end

    M --> I
    M --> B
    M --> C
    A --> O
```

### 3.1 Control Plane

The control plane is a thin runner inside the DDL repository. It handles:

- Manifest and configuration validation
- Identifier allowlist validation
- DDL template rendering
- Dependency ordering
- Snowflake session orchestration
- Test selection and comparison-SQL generation
- Query ID and timing collection
- JUnit/JSON output
- Cleanup and orphan detection

It does not download and transform SOR rows locally.

### 3.2 Execution Plane

The execution plane is a run-scoped namespace inside Snowflake:

- `INPUT`: fixtures or read-only source adapters
- `BASELINE`: DDL from the last approved release
- `CANDIDATE`: DDL from the current branch
- `ACTUAL` or a result object: limited intermediate output, only when needed
- `CONTROL`: result metadata

Actual object names must follow corporate naming standards; do not use these
examples directly in production.

## 4. Source Adapters and Compile-Time Binding

### 4.1 Problem

Hard-coded physical objects make fixture substitution difficult:

```sql
SELECT ...
FROM PROD_SOR_DB.TRADING.V_TRADES
JOIN PROD_REF_DB.SECURITY.V_INSTRUMENT ...
```

SQL UDFs/UDTFs cannot generally receive relation names as ordinary scalar
arguments and resolve them dynamically through `IDENTIFIER()`. Inject sources
through DDL rendering or database-relative logical objects instead.

### 4.2 Target Form

Core SQL refers only to logical sources:

```sql
SELECT ...
FROM {{ source("trades") }} AS t
JOIN {{ source("instruments") }} AS i
  ON ...
```

Example environment bindings:

```yaml
sources:
  trades:
    fixture: RUN_INPUT.TRADES
    uat_live: UAT_INPUT.TRADES
    prod_live: PROD_SOR_DB.TRADING.V_TRADES
```

Finalize manifest syntax in Phase 1 after investigating the existing template
and release tooling. Reuse an existing Jinja, variable-substitution, or custom
deployment mechanism rather than duplicating it.

### 4.3 Adapter Contract

Each logical source defines:

- Logical name and owner
- Physical binding
- Column names and Snowflake types
- Key or business grain
- Nullability rules
- Date, timezone, currency, and unit semantics
- Freshness criteria
- Allowed test modes
- Sensitivity classification

Business logic depends on this adapter contract, not on the provider's internal
View implementation.

## 5. Four Test Input Modes

### 5.1 `fixture`

This is the default mode for business-logic tests.

```mermaid
flowchart LR
    F["Small synthetic fixture"] --> I["Run INPUT"]
    I --> C["Candidate View/TVF"]
    C --> X["Expected result comparison"]
```

- Does not read live SOR data.
- Uses tens or hundreds of typed rows.
- Represents historical bugs, NULLs, duplicates, date boundaries, currencies,
  and correction events.
- Must be independent of row order and session state.
- Is a candidate for the blocking PR Gate.

Fixtures may use inline `VALUES`, CSV/JSON manifests, or small temporary or
transient Snowflake tables. Choose the final format according to existing
corporate tools and security policies.

### 5.2 `metadata`

Performs lightweight interface checks against live SOR data:

- Object existence and accessibility
- Column names, order, and types
- Limited key, NULL, and accepted-value checks
- Freshness and volume ranges

Classify failures as `SOURCE_CONTRACT_FAILURE`; do not mix them with logic
test failures.

### 5.3 `live-filtered`

Compares baseline and candidate over a limited live SOR cohort without storing
the data.

```mermaid
flowchart LR
    S["PROD SOR<br/>read-only"] --> A["Filtered INPUT adapter"]
    A --> B["Baseline DDL"]
    A --> C["Candidate DDL"]
    B --> D["One-statement differential"]
    C --> D
```

Recommended cohorts include:

- An explicit business-date range
- A deterministic hash bucket of common business keys
- Important historical close dates or known-defect periods
- A referentially closed cohort

Compare baseline and candidate in one SQL statement so both read the state
committed before the statement began. Do not use two sequential queries.

If UAT and PROD are in separate accounts, this mode requires an approved
read-only shadow namespace inside PROD or an approved share. The runner must
not work around missing permission by copying data.

### 5.4 `snapshot`

This is an exception, not the default. Consider it only when:

- Tier-0 regulated or financial output requires historical reproducibility
- A provider cannot expose a consistent point-in-time interface
- A secure View lacks predicate pushdown and no-copy queries cost more
- Defect analysis requires preserving a minimal input set

Every snapshot requires explicit approval of scope, owner, retention, masking,
cost, and deletion criteria.

## 6. Isolation and Object Lifecycle

### 6.1 Initial Isolation Model

Because there is no staging environment, initially use transient schemas per
run under a dedicated UAT CI database:

```text
CI_TEST_DB.RUN_<id>_INPUT
CI_TEST_DB.RUN_<id>_BASELINE
CI_TEST_DB.RUN_<id>_CANDIDATE
```

A transient database per run may provide stronger isolation if policy permits,
but it is not a Pilot requirement.

### 6.2 Lifecycle

```text
validate configuration
→ create run record
→ create run namespace
→ create source bindings/fixtures
→ deploy baseline/candidate
→ execute tests
→ collect metadata
→ publish results
→ cleanup
```

Snowflake DDL cannot generally be cleaned up by transaction rollback alone, so
explicit cleanup is required.

Cleanup safety rules:

- Delete only names that match both the run ID and fixed prefix.
- Check account, database, and schema allowlists.
- Use fully qualified identifiers.
- Log the resolved target before execution.
- Run cleanup in `finally`, including after failures.
- Have a separate janitor remove only orphans older than the TTL.
- Never include a PROD namespace in a cleanup allowlist.

## 7. Test and Comparison Model

Use the [Draft Test Authoring Guide](06-test-authoring-guide.md) when preparing
contracts, fixtures, expected results, and comparison policies.

### 7.1 Common Assertion Contract

The basic assertion is SQL that returns violating rows:

```text
0 rows     PASS
1+ rows    FAIL
SQL error  ERROR
not run    NOT_RUN
```

### 7.2 Supported Comparison Types

| Type | Purpose |
|---|---|
| compile | Validate DDL creation and dependencies |
| schema contract | Validate columns, types, order, and signature |
| no-rows assertion | Detect duplicates, NULLs, or referential violations |
| scalar expectation | Check counts, sums, min/max values, or thresholds |
| exact multiset | Compare fixture actual and expected results |
| keyed differential | Compare baseline and candidate by business key |
| aggregate differential | Compare counts and control totals by grain |
| performance budget | Check duration, bytes scanned, and spill |
| security smoke | Check access outcomes for approved Roles |

### 7.3 Exact-Result Rules

- Do not treat row order as part of the contract.
- Do not compare with `EXCEPT` alone; preserve duplicate multiplicity.
- Group by all comparison columns or a designated key and compare counts.
- Declare decimal tolerance per column.
- Normalize timestamp timezone and precision.
- Compare `VARIANT` values only after agreed canonicalization.
- Do not automatically treat NULL and blank as equivalent.

### 7.4 Financial Business Fixtures

Starting with the Pilot, include applicable cases from:

- As-of and effective-date boundaries
- Month-, quarter-, and year-end business calendars
- Timezones and daylight-saving time
- Currency scale and rounding order
- Duplicates, cancellations, corrections, and late-arriving events
- NULL, blank, zero, and negative values
- Deterministic tie-breaking for equal timestamps
- Source conflicts and precedence
- Join amplification and grain preservation

## 8. Reducing Differential-Test Cost

Compare from low to high cost:

```text
schema/signature
→ row count by grain
→ business aggregate/control total
→ deterministic hash bucket
→ detailed row diff only for differing buckets
```

Fixtures are the PR default. Expand `live-filtered` scope according to change
risk and query budget.

Proving equality over the full dataset requires computing or retaining both
implementations' results. Full coverage, zero storage cost, and zero
recomputation cost cannot all be achieved at once. Manage this trade-off
explicitly through risk-based Gates.

## 9. Repository and Artifacts

### 9.1 Target Structure

```text
objects/
  views/
  functions/
tests/
  cases/<object-id>/
  fixtures/
  expected/
  contracts/
tools/snowflake_tester/
config/
docs/
```

Link each test case clearly to its target object. Do not put business-specific
rules in the runner.

### 9.2 Artifact Identity

Record at least:

- Repository commit SHA
- Target object and DDL content hash
- Runner version
- Configuration hash
- Baseline release identifier
- Test case identifier and version
- Source mode and contract version
- Query ID

Environment-specific bindings can change rendered DDL, so record both the core
logic hash and the rendered DDL hash.

## 10. Integration with the Existing DDL Release

Initial pipeline:

```text
Pull request
→ existing lint
→ tester validate/dry-run
→ fixture tests in UAT
→ advisory report
→ peer/data owner review
→ merge
→ existing DDL release process
```

After stabilization:

```text
Pull request
→ blocking fixture/contract tests
→ risk-based live-filtered tests
→ merge
→ existing release approval
→ existing DDL deployment
→ post-deploy read-only smoke
```

The tester does not own PROD deployment commands initially.

## 11. Contract with the Terraform Project

This repository documents infrastructure requirements but does not create the
resources itself. Likely requirements include:

- A UAT CI test database or managed schema
- A test-runner service Role
- A dedicated user-managed Warehouse
- Auto-suspend and statement timeouts
- A Resource Monitor or equivalent budget control
- UAT SOR read Grants
- Approved read-only PROD SOR Grants
- Restricted INSERT access to a test-result schema
- Query History or observability metadata access
- CI workload identity and Network Policy

Write the Terraform-owner interface after Phase 0 confirms actual naming and
module structure.

## 12. Security and Controls

### 12.1 Permissions

- Do not reuse developer UAT/PROD access as CI credentials.
- Allow the CI Role to create and drop objects only inside the UAT CI
  namespace.
- The PROD Role must be read-only, with no Grant, DDL, or DML permissions.
- Separate the existing PROD deploy Role from the test-runner Role.
- Prohibit `GRANT`, `REVOKE`, and user or Role DDL in the runner.

### 12.2 Data

- Do not print complete actual rows in CI logs.
- Default failure evidence to counts, aggregates, hashes, and non-sensitive
  keys.
- Use deterministic test-local surrogates if real keys are sensitive.
- Do not put customer information in query tags or object comments.
- Do not create snapshots without explicit approval and a TTL.

### 12.3 SQL Safety

- Do not concatenate arbitrary identifier or environment strings.
- Render only identifiers that pass the configuration schema and allowlist.
- Classify statement types and allow them explicitly by environment.
- Validate cleanup targets against database and schema allowlists, not only a
  prefix.

## 13. Observability and Result Model

### 13.1 Run States

```text
PLANNED
→ PROVISIONING
→ RUNNING
→ PASSED | FAILED | ERROR | CANCELLED
→ CLEANED | CLEANUP_FAILED
```

### 13.2 Test Results

Recommended fields:

```text
run_id
test_id
object_id
test_type
source_mode
status
failure_category
failure_count
query_id
duration_ms
bytes_scanned
baseline_id
git_sha
ddl_hash
started_at
completed_at
```

Use JUnit and JSON as the initial PR artifacts. Add a central Snowflake result
table and long-term evidence only after the Pilot is stable.

### 13.3 Query Tags

Use structured values without sensitive information:

```json
{
  "run_id": "ci-123",
  "test_id": "position-cancelled-trade",
  "git_sha": "abcdef1",
  "mode": "fixture"
}
```

## 14. Release and Rollback

- Resolve the baseline from the last approved release artifact.
- Expected-result changes require business-owner review.
- Passing candidate tests is a technical Gate, not PROD deployment approval.
- Keep the existing DDL release approval and deployment flow.
- For breaking signatures, run V2 alongside V1 instead of immediately
  replacing V1.
- Roll back by redeploying the last approved artifact, not by searching old
  worksheets.
- `CREATE OR REPLACE` provides object-level atomicity only; do not assume an
  entire multi-object release is atomic.
- Replacing a View can make an attached Stream stale, so dependency checks are
  required.

## 15. Role of Snowflake Features

| Feature | Use | Not used for |
|---|---|---|
| transient schema/table | Multi-session CI isolation | Replacing security masking |
| zero-copy clone | Exceptional reuse of a limited, owned snapshot | Injecting fixtures into imported SOR |
| query tag/history | Traceability and scan/runtime observation | Replacing the test-result store |
| Snowflake Scripting exception | Final CI failure signal | The complete test DSL |
| Task/finalizer | Future scheduled regression or janitor | Initial synchronous PR runner |
| DMF/Expectations | Runtime data-quality monitoring | TVF business-logic unit tests |

## 16. Official Technical References

- [Imported database limitations](https://docs.snowflake.com/en/user-guide/data-share-consumers)
- [SQL UDF limitations](https://docs.snowflake.com/en/developer-guide/udf/sql/udf-sql-limitations)
- [SQL UDTFs](https://docs.snowflake.com/en/developer-guide/udf/sql/udf-sql-tabular-functions)
- [View name resolution and atomic replace](https://docs.snowflake.com/en/sql-reference/sql/create-view)
- [Cloning considerations](https://docs.snowflake.com/en/user-guide/object-clone)
- [Temporary and transient tables](https://docs.snowflake.com/en/user-guide/tables-temp-transient)
- [Transactions and READ COMMITTED isolation](https://docs.snowflake.com/en/sql-reference/transactions)
- [Set operators and duplicate elimination](https://docs.snowflake.com/en/sql-reference/operators-query)
- [Query History](https://docs.snowflake.com/en/sql-reference/functions/query_history)
- [Data metric functions](https://docs.snowflake.com/en/user-guide/data-quality-system-dmfs)
