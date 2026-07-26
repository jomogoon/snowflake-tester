# Architecture Decision Log

> Canonical language: English. See the
> [Korean reference](ko/04-decision-log.md).

## 1. How to Use This Document

This document tracks the project's core decisions.

Statuses:

- `Accepted`: Current design baseline; changes require explicit review
- `Proposed`: Requires owner approval before implementation
- `Superseded`: Replaced by a newer decision
- `Rejected`: Considered but not adopted

If an AI agent or developer believes an existing decision should change, add a
new decision ID instead of silently editing the old decision.

## 2. Accepted Decisions

### D-001 — Co-Locate Tests and DDL

- Status: `Accepted`
- Decision: Manage target View/TVF DDL, fixtures, expected results, and test
  manifests in the same DDL repository and commit.
- Reason: Atomically trace DDL versions to passed tests and avoid coordination
  between two repositories.
- Consequence: Business tests remain here even if the runner later becomes a
  separate package.

### D-002 — Initially Implement the Runner In-Repository

- Status: `Accepted`
- Decision: Implement the initial runner under `tools/snowflake_tester`.
- Reason: Avoid separate package releases and compatibility overhead during the
  Pilot.
- Consequence: Add CODEOWNERS and branch protection for the runner before the
  Gate becomes blocking.

### D-003 — Separate Terraform Responsibilities

- Status: `Accepted`
- Decision: A separate Terraform project manages Roles, Grants, Warehouses,
  Resource Monitors, Network Policies, and workload identity.
- Reason: Preserve the existing infrastructure source of truth and segregation
  of duties.
- Consequence: The runner does not execute infrastructure DDL or `GRANT`; it
  requests changes through a documented interface.

### D-004 — No-Copy by Default

- Status: `Accepted`
- Decision: Do not use full SOR copying or routine snapshots as the default
  test path.
- Reason: Minimize storage, compute, lifecycle, and security overhead.
- Consequence: Use synthetic fixtures for business tests and metadata or
  `live-filtered` mode for live compatibility.

### D-005 — Synthetic Fixtures Are the Business Oracle

- Status: `Accepted`
- Decision: Do not use uncertain UAT SOR data as the source of expected
  results.
- Reason: Upstream data defects must be separable from downstream logic
  defects.
- Consequence: Business/data owners review fixtures and expected results.

### D-006 — Compile-Time Source Binding

- Status: `Accepted`
- Decision: Separate physical SOR dependencies from core SQL through logical
  sources and environment-specific bindings.
- Reason: Apply identical logic to fixtures and live sources despite SQL UDTF
  limitations on runtime relation injection.
- Consequence: Track core-logic and rendered-DDL hashes separately.

### D-007 — Run-Scoped UAT Namespace

- Status: `Accepted`
- Decision: Until staging exists, use transient schemas per run under a
  dedicated UAT CI database.
- Reason: Start the Pilot without waiting for staging while avoiding shared
  namespace collisions.
- Consequence: Strict naming, a TTL janitor, and cleanup allowlists are
  mandatory.

### D-008 — Compare Baseline and Candidate in One Statement

- Status: `Accepted`
- Decision: Perform live differential comparison within one SQL statement.
- Reason: Reduce false differences caused by source changes between sequential
  queries.
- Consequence: Both implementations must use the same source adapter and
  cohort.

### D-009 — PROD Is a Read-Only Test Input

- Status: `Accepted`
- Decision: Limit tester access to approved, read-only compatibility and
  differential checks over PROD sources.
- Reason: Separate test-tool permissions from deployment-tool permissions.
- Consequence: Any PROD candidate DDL requires a separately approved shadow
  design; the runner must not create it arbitrarily.

### D-010 — Promote Gradually from Advisory to Blocking

- Status: `Accepted`
- Decision: Begin Pilot tests as advisory and promote them only after observing
  repeatability, cost, and false positives.
- Reason: Avoid disruption from an unstable new Gate.
- Consequence: Promotion is subject to Phase 4 exit criteria and independent
  approval.

### D-011 — Do Not Store Raw Failing Rows

- Status: `Accepted`
- Decision: By default, do not store raw failing rows in CI logs or long-term
  evidence.
- Reason: Reduce financial-data protection and cross-border data-movement risk.
- Consequence: Use counts, aggregates, hashes, query IDs, and limited
  non-sensitive diagnostics.

### D-012 — Snapshots Are Exceptional

- Status: `Accepted`
- Decision: Use snapshots only for the minimum scope justified by regulatory
  reproducibility, provider constraints, or cost analysis.
- Reason: Generalizing snapshots recreates the original cost problem.
- Consequence: Require an owner, scope, masking, TTL, and deletion evidence.

## 3. Rejected Alternatives

### R-001 — Use UAT SOR as the Unit-Test Oracle

- Status: `Rejected`
- Reason: Known data-quality issues make results non-deterministic and prevent
  failure-cause separation.

### R-002 — Clone an Imported SOR Database

- Status: `Rejected`
- Reason: Imported/shared databases have consumer-cloning limitations, and
  qualified references in a clone may still point to the original.

### R-003 — Validate Snowflake SQL in a Local Database

- Status: `Rejected`
- Reason: A local engine cannot faithfully replace Snowflake UDTF, type,
  function, permission, and optimizer semantics.
- Note: Use a fake session for runner unit tests, but execute DDL acceptance
  tests in actual Snowflake.

### R-004 — Start with a Separate Runner Repository

- Status: `Rejected` for the Pilot
- Reason: With only one consumer and interface, package release and version
  coordination cost more than they provide.

### R-005 — Let the Test Tool Manage Grants

- Status: `Rejected`
- Reason: This conflicts with the Terraform source of truth and violates
  separation of duties.

## 4. Proposed Decisions Requiring Discovery

### P-001 — Runner Language and Runtime

- Status: `Proposed`
- Current preference: A thin Python CLI that follows corporate standards
- Confirm: Approved Python version, connector, package registry, and dependency
  policy

### P-002 — Manifest and Templating

- Status: `Proposed`
- Current preference: A versioned YAML manifest that reuses existing DDL
  templating
- Confirm: Current release-project support for Jinja or variable substitution

### P-003 — CI Execution Identity

- Status: `Proposed`
- Current preference: Short-lived workload identity/service Role, not a human
  account
- Confirm: Corporate authentication, AWS/CI integration, and Network Policy

### P-004 — Unit of Run Isolation

- Status: `Proposed`
- Default: Transient schema per run under a dedicated UAT database
- Alternative: Transient database per run if policy allows
- Confirm: Create permissions and object quotas

### P-005 — PROD `live-filtered` Execution Location

- Status: `Proposed`
- Options:
  - Approved CI namespace in the same account
  - Read-only shadow namespace inside PROD
  - Approved share for a separate account
- Confirm: UAT/PROD account structure and security approval

### P-006 — Long-Term Evidence Store

- Status: `Proposed`
- Initial: CI JUnit/JSON artifacts
- Expanded: Protected Snowflake result schema or enterprise evidence store
- Confirm: Retention, audit, and privacy policies

### P-007 — Staging Environment

- Status: `Proposed`
- Decision point: Phase 5
- Criteria: Pilot coverage, PROD-shadow constraints, release risk, and
  operating cost

## 5. Decision-Change Procedure

1. Identify the existing decision and observed problem.
2. Record alternatives, cost, security, and migration effects.
3. Add a new decision ID with `Proposed` status.
4. Update related architecture and plan documents.
5. After owner approval, mark the new decision `Accepted` and the old decision
   `Superseded`.
