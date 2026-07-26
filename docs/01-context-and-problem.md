# Context and Problem Definition

> Canonical language: English. See the
> [Korean reference](ko/01-context-and-problem.md).

## 1. Purpose

This document defines the background, problems, goals, and constraints for
adding test capabilities to a Snowflake DDL project. The implementation
approach is described in the [Target architecture](02-target-architecture.md),
and the execution sequence is described in the
[Phased implementation plan](03-implementation-plan.md).

## 2. Confirmed Current Context

### 2.1 Data Processing Model

- Snowflake runs in an AWS environment.
- Each SOR (Source of Record) team produces data and exposes it downstream as
  Views.
- Downstream users of this project combine and join multiple SOR Views to build
  the required data products.
- Relatively simple logic is implemented as Views.
- SQL TVFs/UDTFs are used when data volume is large or business logic is
  complex.
- Snowflake objects execute the logic at query time. The architecture does not
  move data into an external application for storage and processing.

### 2.2 Environments and Access

- Developers can read data in both UAT and PROD.
- There is not yet a separate staging or pre-production environment.
- UAT SOR data quality may be too poor to trust as the oracle for business
  logic.
- Copying all production data, or a large subset of it, into a test environment
  should be avoided because of cost and operational overhead.

Current developer read access is not a basis for designing automation-account
permissions. CI and deployment automation must use a dedicated service Role
rather than a human account and must follow least privilege.

### 2.3 Code and Infrastructure Management

- This repository is assumed to be the Git project that manages Snowflake View
  and TVF DDL.
- A separate Terraform project manages Snowflake infrastructure and
  permissions, including Roles and Grants.
- An existing DDL release process is in place. Test capabilities must integrate
  as an upstream quality Gate rather than replace that process.

## 3. Problem Definition

Views and TVFs are currently created and executed directly in Snowflake. This
causes the following problems.

### 3.1 No Pre-Deployment Functional Validation

- There is no automated way to verify expected results before deploying a View
  or TVF change to PROD.
- Even after fixing a bug, it is difficult to prove deterministically that the
  defect was reproduced and corrected.
- Feedback during development is slow and depends on manually inspecting query
  results.

### 3.2 Coupling to Physical SOR Objects

- Logic directly coupled to physical names such as
  `PROD_DB.SCHEMA.OBJECT` is difficult to redirect to test inputs.
- SQL UDFs/UDTFs have constraints that prevent table names from being injected
  dynamically like ordinary function arguments.
- If SOR data is delivered through a shared or imported database, consumers
  cannot rely on cloning it and replacing the clone with fixtures.

### 3.3 Non-Reproducible Inputs

- Live SOR data changes continuously.
- Running the previous and candidate versions in separate queries can produce
  false differences because the input changed between executions.
- If low-quality UAT SOR data is used as the expected result, upstream defects
  cannot be distinguished from downstream logic defects.

### 3.4 Insufficient Release Evidence and Controls

- It is difficult to retain consistent evidence showing which inputs and tests
  a specific DDL commit passed.
- Approval responsibilities for business-logic changes, expected-result
  changes, and permission changes may not be separated.
- Runtime, scanned volume, and cost regressions are difficult to include in the
  change Gate.

## 4. Root Cause

The problem is not that “SQL inside Snowflake cannot be tested.” The root cause
is the absence of boundaries between:

1. Reproducible DDL artifacts stored in Git
2. Source bindings that replace physical SOR objects with test inputs
3. Deterministic fixtures with known-correct answers
4. Namespaces that isolate baseline and candidate execution
5. CI Gates that evaluate results and collect cost and audit evidence

## 5. Goals

### 5.1 Functional Goals

- Create and invoke Views and TVFs in actual Snowflake before PROD deployment.
- Deterministically validate business rules and historical bugs with synthetic
  fixtures.
- Detect SOR schema and critical data-contract violations separately.
- Compare baseline and candidate against a limited cohort of live SOR data
  without copying that data.
- Support schema, exact multiset, scalar assertion, differential aggregate, and
  performance tests.
- Produce a non-zero exit code and JUnit or JSON results that CI can consume.
- Safely clean up every temporary object after both successful and failed runs.

### 5.2 Enterprise Goals

- Track target DDL and business tests in the same commit.
- Respect the permission boundaries managed by Terraform.
- Use a least-privilege service Role rather than a human account.
- Prevent sensitive information from appearing in CI logs, query tags, and
  failure results.
- Measure test runtime and Snowflake cost and allow limits to be enforced.
- Start with a small Pilot and promote only stable tests to a blocking Gate.

## 6. Initial Non-Goals

The following are outside the initial Pilot scope:

- Replacing the existing DDL release tool
- Moving the Terraform project into this repository
- Building a staging account or complete pre-production platform
- Replicating all PROD SOR data
- Emulating Snowflake semantics with a local SQL engine
- Building an enterprise-wide data-quality platform
- Automatically analyzing all lineage
- Building dashboards or a self-service UI
- Converting all existing Views and TVFs at once
- Automating PROD deployment or business rollback

## 7. Core Requirements

### 7.1 Required

- The same input and DDL commit must produce the same verdict.
- Results must not depend on row order.
- Differences in duplicate multiplicity must be detected.
- Rules for comparing `NUMBER` precision, timestamps, timezones, NULLs, and
  `VARIANT` values must be explicit.
- Live SOR compatibility must be testable without writes to PROD.
- Objects must not be created or deleted outside the allowed CI namespace.
- Core runner orchestration and comparison planning must be unit testable
  without a Snowflake connection.
- Query ID, duration, and query tag must be collected for each test.
- Source-data quality failures must be distinguished from logic failures.

### 7.2 Desirable

- Execute only tests for changed objects and affected downstream consumers.
- Run tests in parallel.
- Support configurable query budgets and timeouts.
- Select the baseline release artifact automatically.
- Link contract versions to requirement or control IDs.
- Select deterministic keys for a limited live-data cohort.

## 8. Primary Users and Responsibilities

| Role | Responsibility |
|---|---|
| DDL developer | Write DDL, fixtures, and test cases |
| Peer reviewer | Review implementation and test sufficiency |
| Data/Business owner | Approve expected results and intentional differences |
| DDL release owner | Integrate the test Gate with the existing deployment process |
| Terraform owner | Provide the CI Role, Grants, Warehouse, and Resource Monitor |
| Security/Privacy | Approve PROD read access, failure evidence, and data-handling controls |
| SOR owner | Provide source contracts, change notifications, and, where possible, a UAT interface |

## 9. Current Assumptions

The following assumptions enable design work and must be validated in Phase 0:

- The primary TVFs are SQL UDTFs.
- DDL is stored in files that CI or a release tool can execute.
- A dedicated test database or schema can be created in UAT.
- PROD access can be limited to read-only differential checks.
- A thin Python runner can be used in accordance with corporate runtime and
  dependency policies.
- A dedicated CI service Role and Warehouse can be supplied through a separate
  Terraform change.

## 10. Unresolved Questions

Do not finalize related implementation decisions until the following are
confirmed:

1. Whether UAT and PROD are in the same or separate Snowflake accounts
2. Whether SOR data is provided through imported shares, secure Views in the
   same account, or another mechanism
3. The current DDL file structure and deployment tool
4. The CI platform and execution runtime
5. The Snowflake authentication method and approved workload identity model
6. The Python version, package repository, and approved dependencies
7. The object scope that CI may create in UAT
8. Whether a restricted shadow namespace exists for candidate DDL in PROD
9. The Terraform project and change-request interface
10. CI or observability-role access to Query History and Account Usage
11. Existing naming, tagging, masking, and managed-access policies
12. Retention periods and regulatory requirements for test evidence

## 11. Definition of Success

Pilot success is measured by outcomes rather than feature count:

- A fixture test detects a real historical defect.
- Repeated runs of the same commit produce stable verdicts.
- Business-logic tests work independently of UAT SOR quality.
- Limited compatibility checks work without copying PROD data.
- Test cost and runtime remain within an agreed budget.
- Failure causes are clear to developers.
- No orphaned CI objects remain.
- Existing responsibilities for DDL releases and Terraform remain intact.
