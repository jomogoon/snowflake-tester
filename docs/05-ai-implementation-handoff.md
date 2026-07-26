# Cline + Opus Implementation Handoff

> Canonical language: English. See the
> [Korean reference](ko/05-ai-implementation-handoff.md).

## 1. Purpose

This document instructs the next AI worker how to begin safely and continue
across multiple tasks in a corporate VS Code, Cline, and Claude Opus 4.6
environment.

Do not implement the entire framework after reading this document. First
investigate the repository and corporate environment, then work through one
Phase at a time from the
[Phased implementation plan](03-implementation-plan.md).

## 2. Cline Setup and Working Model

### Recommended Approach

- Open the repository root as the VS Code workspace.
- Confirm that Cline Rules detects and activates `AGENTS.md`.
- Start substantial work in Plan mode or with `/deep-planning`.
- After plan approval, implement one Phase or one work package in Act mode.
- Enable checkpoints.
- Give each Cline task one clear goal.
- When context becomes large, document completed work and start the next goal
  with `/newtask`.

Cline recognizes `AGENTS.md` as a cross-tool workspace rule and supports
Markdown rules and workflows under `.clinerules/`. See
[Cline Rules](https://docs.cline.bot/customization/cline-rules),
[Plan & Act](https://docs.cline.bot/core-workflows/plan-and-act), and
[Tasks](https://docs.cline.bot/core-workflows/task-management).

## 3. Required Start Procedure for Every AI Task

1. Check `git status` and the current branch.
2. Read `AGENTS.md` and all of:
   - `README.md`
   - `docs/01-context-and-problem.md`
   - `docs/02-target-architecture.md`
   - `docs/03-implementation-plan.md`
   - `docs/04-decision-log.md`
   - `docs/06-test-authoring-guide.md`
   - This document
3. Investigate existing file structure, build/test commands, and conventions.
4. Restate the user-specified Phase or work-package scope.
5. Plan changed files, tests, validation commands, and risks.
6. Do not guess unresolved corporate facts; find evidence or ask.
7. Implement only the approved scope.
8. Run relevant validation and record actual results.
9. In the completion report, state remaining risks and one next task.

## 4. Facts AI Must Never Guess

- The relationship between UAT and PROD accounts
- Actual database, schema, Role, or Warehouse names
- CI platform
- Snowflake authentication method
- Python version and package manager
- Approved third-party dependencies
- Terraform module location and interface
- Whether a PROD shadow namespace exists
- Whether SOR is an imported share
- Sensitive-data classification and evidence-retention period

If these facts are not in the repository, record them as open questions in
`docs/implementation-discovery.md` and ask the responsible owner.

## 5. Prohibited AI Actions

Without explicit human approval, do not:

- Execute PROD DDL or DML
- Change UAT/PROD `GRANT`, `REVOKE`, Roles, or users
- Apply Terraform
- Copy, unload, or locally extract PROD data
- Run unrestricted live queries or full-table scans
- Create, modify, or print real credentials
- Drop arbitrary databases or schemas
- Replace the existing release pipeline
- Create a new staging environment
- Generate expected results from the current implementation and commit them as
  the oracle

During Phase 0, all Snowflake connections and external changes are prohibited.

## 6. First Cline Task

### Purpose

Perform only Phase 0 from `docs/03-implementation-plan.md` and create a
discovery document grounded in the actual corporate repository. Do not write
implementation code.

### Prompt to Paste into Cline

```text
/deep-planning

Perform only Phase 0 Discovery for this repository's Snowflake DDL testing
initiative.

First read and follow all of:
- @AGENTS.md
- @README.md
- @docs/01-context-and-problem.md
- @docs/02-target-architecture.md
- @docs/03-implementation-plan.md
- @docs/04-decision-log.md
- @docs/05-ai-implementation-handoff.md
- @docs/06-test-authoring-guide.md

Goals:
1. Investigate the actual DDL repository structure and existing release/CI
   conventions using repository evidence.
2. Find View/TVF DDL locations, templating, execution ordering, and
   lint/test/build commands.
3. Separate facts that the repository confirms about Snowflake, Terraform,
   authentication, and account structure from facts it does not confirm.
4. Apply the Pilot TVF selection criteria and, if possible, present candidates
   with evidence.
5. Propose the exact files and tests to change in Phase 1.

Constraints:
- Do not write implementation code.
- Do not connect to Snowflake or execute queries.
- Do not modify or run Terraform.
- Do not modify existing DDL.
- Do not guess corporate facts.
- Do not copy discovered secrets or sensitive information into the response or
  documentation.

Deliverable:
- Update docs/implementation-discovery.md

Include these sections:
- Discovery time and scope
- Repository inventory
- Current DDL release flow
- CI/build/test commands
- Snowflake object/dependency conventions
- Terraform interface facts
- Pilot candidates and rationale
- Confirmed assumptions
- Open questions and decision owners
- Phase 1 proposed changes
- Risks and blockers

Complete investigation and planning in Plan mode, summarize the result, and
wait for my approval. After approval, update only the discovery document in
Act mode, then stop.
```

### Phase 0 Completion Review

The human reviewer confirms:

- Every factual statement has file, command, or owner evidence.
- The AI did not guess accounts or permissions.
- The actual release command is confirmed.
- The Pilot candidate's business owner and historical defect are identifiable.
- There is enough information to decide Phase 1 runtime and dependencies.
- Terraform requirements express least privilege.

## 7. Second Cline Task

After Phase 0 approval, implement only the Phase 1 local foundation:

```text
Using the approved @docs/implementation-discovery.md and Phase 1 of
@docs/03-implementation-plan.md, implement only the local foundation.

Before work:
1. Read all repository rules and architecture documents again.
2. Confirm the runtime, package manager, and conventions approved in discovery.
3. In Plan mode, list changed files and unit tests, then wait for approval.

Implementation scope:
- Minimal CLI scaffold
- Versioned configuration/manifest validation
- Run namespace planner
- Strict identifier/allowlist validation
- Snowflake session protocol and fake recording implementation
- Deterministic statement plan
- Unit tests for the comparison plan
- Cleanup-target safety negative tests
- validate and dry-run/plan commands

Prohibited:
- Actual Snowflake connections
- Connector credential handling
- UAT/PROD object creation
- Terraform changes
- Pilot DDL changes
- Unapproved dependencies

Completion criteria:
- Discovery-confirmed formatter, linter, and unit tests pass
- Invalid-manifest and unsafe-cleanup-target tests exist
- Sample manifest and CLI usage are documented
- Unavailable external validation is reported as NOT_RUN
```

## 8. Splitting Cline Tasks After Phase 2

Do not implement all of Phase 2 in one task. Split it into:

1. Snowflake session adapter and fake contract tests
2. Safe namespace provisioning and cleanup
3. Fixture schema and typed loader
4. Pilot DDL rendering and deployment
5. Exact multiset comparison
6. JUnit/JSON reporting
7. Query tags and query metadata
8. CI advisory integration
9. Cleanup failure and orphan janitor

Give each task its own acceptance criterion and tests.

Split Phase 3 into:

1. Baseline artifact resolver
2. Deterministic cohort specification
3. `live-filtered` adapter
4. Single-statement progressive differential
5. Cost budget and timeout
6. Sanitized evidence

## 9. Implementation Design Rules

### 9.1 Module Boundaries

Recommended dependency direction:

```text
CLI
  → application/orchestration
    → domain models and planners
      ← infrastructure adapters
```

- Domain and planning modules do not import the Snowflake connector.
- The Snowflake adapter implements the session protocol.
- Separate SQL template rendering from SQL execution.
- Separate environment configuration from business-test manifests.
- Reporting receives only the execution-result model.

### 9.2 Safety by Construction

- Represent identifiers as typed value objects or validated models.
- Do not hide arbitrary SQL interpolation in a common helper.
- Explicitly allow statement types by environment.
- Validate resolved, fully qualified targets before cleanup.
- First prove in tests that prohibited targets are rejected by drop commands.
- Every mutating operation must be inspectable through a dry-run plan.

### 9.3 Test Strategy

- Use a fake recording session for orchestration unit tests.
- Validate generated SQL with stable snapshot or golden tests.
- Do not generate fixture expectations from the current implementation.
- Always include negative tests for duplicates and NULLs.
- Separate actual Snowflake tests with a marker or tag.
- If credentials are unavailable, report integration tests as `NOT_RUN`.

## 10. Implementation Status Handoff Format

At the end of every Cline task, report in this format and update
`docs/implementation-discovery.md` or a separate status document when needed:

```markdown
## Task result

### Scope
- Work package performed

### Changed
- Files and key changes

### Verified
- Commands run
- PASS/FAIL/NOT_RUN

### Decisions
- New decision or effect on an existing decision

### Risks
- Remaining risks and blockers

### Next
- One next work package
```

## 11. AI Review Checklist

Before saying “complete,” confirm:

- [ ] No changes fall outside the specified Phase.
- [ ] No production or Terraform mutations occurred.
- [ ] New dependencies are approved and pinned.
- [ ] Safety negative tests exist.
- [ ] Cleanup runs after both success and failure.
- [ ] Row-order and duplicate semantics are correct.
- [ ] No sensitive rows appear in logs.
- [ ] Unavailable validation is distinguished.
- [ ] Related documentation and the decision log agree.
- [ ] The next task has one clear goal.

## 12. Cline Custom Workflow

This repository also contains
`.clinerules/workflows/start-snowflake-testing.md`. If custom workflows are
enabled in Cline, invoke `/start-snowflake-testing.md` to load the same start
procedure.
