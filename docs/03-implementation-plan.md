# Phased Implementation Plan

> Canonical language: English. See the
> [Korean reference](ko/03-implementation-plan.md).

## 1. Implementation Strategy

Start with a vertical slice that validates one complex TVF in the real release
flow rather than building an enterprise platform first.

Each Phase follows these principles:

- A Phase must deliver value independently.
- Begin the next Phase only after satisfying the previous exit criteria.
- Prioritize deterministic results, safe cleanup, and operating cost over
  feature breadth.
- Run the Pilot as advisory; do not make it blocking without sufficient
  observation.
- Do not guess missing corporate facts; confirm them in Phase 0.

## 2. Roadmap

```mermaid
flowchart LR
    P0["Phase 0<br/>Discovery"] --> P1["Phase 1<br/>Local foundation"]
    P1 --> P2["Phase 2<br/>UAT fixture Pilot"]
    P2 --> P3["Phase 3<br/>No-copy differential"]
    P3 --> P4["Phase 4<br/>CI Gate & governance"]
    P4 --> P5["Phase 5<br/>Scale & staging decision"]
```

## 3. Phase 0 — Discovery and Pilot Selection

### Goal

Investigate the actual DDL repository and corporate environment to confirm
implementation assumptions and permission boundaries. Do not change Snowflake
objects or Terraform in this Phase.

### Work

#### Repository Discovery

- Identify current View/TVF DDL paths and naming.
- Identify DDL templates, variable substitution, and deployment ordering.
- Identify existing lint, formatter, test, and package-manager tools.
- Identify CI configuration and release commands.
- Determine whether an existing manifest expresses object dependencies.
- Inspect Git branch protection and CODEOWNERS.

#### Snowflake Environment Discovery

- Confirm whether UAT and PROD are separate accounts.
- Confirm how SOR is provided: imported share, secure View, same-account
  object, or another method.
- Identify a UAT namespace available to CI.
- Confirm temporary and transient-object policy.
- Confirm whether read-only shadow execution is possible in PROD.
- Confirm Query History and cost-metadata access.
- Confirm naming, tagging, masking, and managed-access standards.

#### Terraform Interface Discovery

- Identify Role and Grant module structure.
- Identify CI workload identity and secret-delivery mechanisms.
- Identify how Warehouses and Resource Monitors are created.
- Identify how the DDL repository requests Terraform changes.

#### Pilot Selection

Select one TVF that:

- Joins at least two SORs
- Has a clear business owner
- Has a recent defect or change example
- Has expected output explainable with small inputs
- Is not prohibitively expensive to run
- Has a defined output grain and key

### Deliverables

- `docs/implementation-discovery.md`
- Pilot object and source-dependency list
- Current release-flow diagram
- Unresolved questions and decision owners
- Draft Terraform change requirements
- Concrete Phase 1 file-change plan

### Exit Criteria

- A command that reproduces the Pilot DDL from Git is confirmed.
- Every Pilot source and output contract is identified.
- An approved UAT namespace for CI-created objects is agreed.
- PROD-read and UAT create/drop permission boundaries are agreed.
- The runtime and approved dependency policy are confirmed.
- One historical defect can be represented as a fixture.

### Do Not Do in This Phase

- Implement Snowflake connection code.
- Execute production DDL.
- Apply Terraform.
- Add framework dependencies.

## 4. Phase 1 — Local Foundation

### Goal

Build the minimum structure required to validate runner configuration,
planning, lifecycle, and comparison semantics without a Snowflake connection.

A thin Python CLI is the current recommendation, but finalize it only after
Phase 0 confirms corporate standards and existing tools.

> Repository state: `tools/snowflake_tester` currently contains a
> dependency-free, illustrative local skeleton for identifier validation,
> exact-multiset SQL planning, and a recording session. It is not an approved
> runtime choice and does not satisfy the Phase 1 exit criteria. Snowflake
> validation is `NOT_RUN`.

### Recommended Modules

```text
tools/snowflake_tester/
├── src/snowflake_tester/
│   ├── cli
│   ├── config
│   ├── manifest
│   ├── planning
│   ├── execution
│   ├── comparison
│   ├── reporting
│   └── safety
└── tests/
```

### Work

- CLI entry point
- Versioned manifest schema
- Configuration validation
- Environment and source-mode enums
- Identifier validation and allowlist
- Run-ID and namespace resolver
- Statement-plan model
- Snowflake session protocol/interface
- Fake in-memory recording session
- Unit tests for comparison-SQL generation
- Cleanup-target safety validator
- JUnit/JSON result model
- `validate` command
- `plan` or `dry-run` command

### Minimal Manifest Example

This is a Phase 1 starting point, not final syntax:

```yaml
version: 1

object:
  id: position_as_of
  type: table_function
  ddl: objects/functions/position_as_of.sql

sources:
  - logical_name: trades
    contract: tests/contracts/trades.yml

tests:
  - id: cancelled_trade_is_excluded
    mode: fixture
    fixture: tests/fixtures/position_as_of/cancelled_trade
    expected: tests/expected/position_as_of/cancelled_trade.csv
    comparison: exact_multiset
```

### Exit Criteria

- Invalid manifests fail with clear errors.
- Arbitrary identifiers are not directly interpolated into SQL.
- Deterministic plan output is covered by snapshot tests.
- The cleanup validator rejects unapproved databases and schemas.
- Runner unit tests pass without Snowflake.
- Documented CLI help and a sample manifest exist.

### Do Not Do in This Phase

- Create actual Snowflake objects.
- Upload fixtures.
- Connect to PROD.
- Implement a full SQL parser or lineage engine.

## 5. Phase 2 — UAT Fixture Vertical Slice

### Goal

Deploy the Pilot TVF's actual DDL into an isolated UAT namespace and detect a
historical defect with synthetic fixtures.

Prepare Pilot contracts, fixtures, expected results, and review evidence using
the [Draft Test Authoring Guide](06-test-authoring-guide.md).

### Terraform Prerequisites

Actual names must follow corporate standards:

- CI test database or managed schema
- Test-runner service Role
- Dedicated test Warehouse
- UAT create/drop scope
- Minimal UAT source `SELECT`, if required
- Authentication and network configuration
- Timeout and cost guardrails

### Work

- Snowflake connector/session adapter
- Fixed session parameters, including timezone
- Query tags
- Run-namespace provisioning
- Fixture-table creation and typed-row loading
- Source-binding/adapter creation
- Pilot candidate DDL rendering and deployment
- Compile/signature test
- Exact multiset comparison
- No-rows and scalar assertions
- Query ID and duration collection
- Failure-category classification
- JUnit/JSON output
- `finally` cleanup
- TTL orphan-janitor dry-run and safety checks

### Pilot Fixture Set

Choose at least 8–12 applicable cases:

- Happy path
- Historical-defect reproduction
- NULL key or value
- Duplicate input
- Cancelled or corrected event
- Immediately before, on, and after the as-of date
- Currency scale and rounding
- Late-arriving record
- Source conflict and precedence
- Join multiplicity
- Empty input
- Output schema/signature

### Operating Model

- Publish PR results as advisory initially.
- If a result is unstable, classify the cause rather than block release.
- Do not print actual failing rows in CI logs.
- Make detailed Snowflake investigation possible through per-test query IDs.

### Exit Criteria

- The original DDL fails and corrected DDL passes for the historical defect.
- Repeated runs of the same commit produce the same result.
- Fixture tests run independently of UAT SOR state.
- Namespaces are cleaned after success, failure, and cancellation.
- Tests block attempts to delete unapproved namespaces.
- Execution stays within the agreed runtime and cost budget.
- Developers can diagnose failures from JUnit/JSON and query IDs.

## 6. Phase 3 — No-Copy Live Differential

### Goal

Detect differences between the last release and candidate over a limited cohort
without storing PROD data.

### Prerequisites

- Approved read-only PROD service Role
- Agreed execution location:
  - An approved test namespace when UAT and PROD share an account
  - A read-only shadow namespace inside PROD
  - An approved share for separate accounts
- Agreed source/View and date scope
- Agreed query budget and timeout
- Agreed failure evidence without sensitive information

### Work

- Baseline artifact resolver
- Baseline/candidate bindings to identical logical sources
- Deterministic cohort specification
- Referentially closed source adapter
- One-statement baseline/candidate comparison
- Progressive schema → aggregate → bucket → detail diff
- Decimal and timestamp tolerance
- Query History metric collection
- Bytes-scanned and duration budgets
- Separation of source-contract failures and logic deltas
- Waiver manifest for intended differences

### Cohort Principles

- Do not use random sampling.
- Use deterministic hashes of common business keys.
- Apply the same cohort closure to each SOR.
- Push date predicates into source adapters where possible.
- Measure actual scan cost if a secure View lacks predicate pushdown.

### Exit Criteria

- Input drift from sequential live queries is eliminated.
- Baseline/candidate comparison runs without copying data.
- Repeated execution over the same cohort is stable.
- Intended changes can be distinguished from unexpected differences.
- Query-budget overruns stop safely and are classified.
- Raw PROD rows do not appear in CI artifacts.

### Gate Policy

Begin as advisory. Observe false positives, false negatives, runtime, and cost
over multiple real PRs before deciding which change-risk levels are blocking.

## 7. Phase 4 — CI Gate and Governance

### Goal

Make the validated Pilot an official quality Gate in the existing DDL release
workflow and expand it to other important objects.

### Work

- Connect required checks to the CI pipeline.
- Select tests from changed objects.
- Validate DDL-to-test mappings.
- Define CODEOWNERS:
  - Platform/release owner for runner changes
  - Business/data owner for expected-result changes
- Add append-only or protected evidence storage.
- Add a baseline release catalog.
- Add waiver owner and expiry.
- Schedule contract tests.
- Add post-deployment read-only smoke tests.
- Report cost and flakiness.
- Write incident and break-glass runbooks.

### Exit Criteria

- Pilot fixture tests are required PR checks.
- Expected-result changes require independent approval.
- Branch protection makes Gate bypass through tester changes difficult.
- Every run includes commit, DDL hash, runner version, and query ID.
- Flaky tests and orphan objects remain below agreed targets.
- Release owners and operations approve the runbook.

## 8. Phase 5 — Scale and Reassess Staging

### Goal

Expand the validated pattern to important data products and decide whether a
staging environment is justified by evidence.

### Optional Work

- Source-contract registry
- Affected-downstream graph and selective execution
- Scheduled broader-cohort regression
- Central result/evidence schema
- Regional execution with centralized metadata
- Extract the runner into a versioned internal package
- Use an approved package registry such as AWS CodeArtifact
- Add runtime data-quality monitoring with DMF/Expectations
- Introduce a staging/pre-production account
- Add Tier-0 historical snapshots and reproducibility controls

### Criteria for Separating the Runner

Do not create a separate repository/package until:

- At least two DDL repositories use it.
- It needs an independent release cadence.
- Manifest and CLI interfaces are stable.
- A dedicated owner and support model exist.
- A version-compatibility policy exists.

## 9. Work-Package Backlog

| ID | Phase | Work | Completion criterion |
|---|---:|---|---|
| P0-01 | 0 | Discover DDL/release structure | Document actual commands and file evidence |
| P0-02 | 0 | Discover Snowflake/account structure | Confirm UAT/PROD/SOR boundaries |
| P0-03 | 0 | Select Pilot TVF | Confirm owner, bug, sources, and expected grain |
| P0-04 | 0 | Draft Terraform interface | Agree minimum permissions and resources |
| P1-01 | 1 | Runner scaffold | Local tests and CLI help pass |
| P1-02 | 1 | Manifest validator | Invalid-case tests pass |
| P1-03 | 1 | Safe namespace planner | Allowlist safety tests pass |
| P1-04 | 1 | Comparison planner | Deterministic snapshot tests pass |
| P2-01 | 2 | UAT session adapter | Fake/real adapter contract tests pass |
| P2-02 | 2 | Fixture loader | Typed fixture is reproducible |
| P2-03 | 2 | Pilot DDL deploy | UAT compile test passes |
| P2-04 | 2 | Exact multiset compare | Duplicate differences are detected |
| P2-05 | 2 | Cleanup/janitor | Only allowed namespaces are removed |
| P2-06 | 2 | CI advisory report | JUnit/JSON is published |
| P3-01 | 3 | Baseline resolver | Last approved artifact is identified |
| P3-02 | 3 | Live-filtered adapter | No-copy cohort executes |
| P3-03 | 3 | Single-statement diff | Comparison has no source drift |
| P3-04 | 3 | Query budget | Scan/time overruns are classified |
| P4-01 | 4 | Required Gate | Pilot blocks failing PRs |
| P4-02 | 4 | Evidence/governance | Approval and artifact traceability exist |

## 10. Risks and Responses

| Risk | Impact | Response |
|---|---|---|
| Poor UAT data quality | Incorrect expected results | Use fixtures as the oracle |
| Changing live SOR | False differential | Compare within one statement |
| Poor secure-View predicate pushdown | Higher-than-expected cost | Measure query profile, reduce cohort, agree provider interface |
| Cleanup error | Deletion of unrelated objects | Strict allowlist, prefix plus database checks, dry-run |
| Runner and expected result changed together | Gate bypass | CODEOWNERS and independent approval |
| Environment-specific DDL | Ambiguous promoted artifact | Retain core and rendered hashes |
| Fixtures omit real behavior | False confidence | Combine contract and live differential checks |
| Python/dependency not approved | Implementation delay | Confirm standards in Phase 0 |
| Automated PROD read not approved | Phase 3 blocked | Keep Phase 2 independently valuable; request security review |
| Excessive framework development | Delivery delay | Implement only types required by the Pilot |

## 11. Metrics

Collect from the Pilot:

- Test pass/fail/error/not-run
- Repeatability and flaky rate
- Total and per-test duration
- Bytes scanned and Warehouse usage
- Cleanup success rate and orphan count
- Known-defect detection
- Test maintenance cost per PR
- Escaped defects
- Contract-failure to logic-failure ratio
- Waiver count and expiry violations

Set numerical targets only after measuring a corporate baseline.

## 12. Common Definition of Done

Every implementation task must:

- Prove its acceptance criterion with an automated test.
- Update documentation and samples.
- Pass relevant formatter, linter, and unit tests.
- Record query IDs when Snowflake validation is required.
- Include security and cleanup negative tests.
- Use approved, pinned versions for new dependencies.
- Mark unavailable external validation as `NOT_RUN`.
- Record remaining risks and follow-up work.
