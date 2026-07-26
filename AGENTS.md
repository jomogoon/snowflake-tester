# Repository Instructions for AI Agents

This file applies to Cline, Codex, and other coding agents working in this
repository.

## Required Reading Before Work

Before modifying code, read all of the following documents in order:

1. `README.md`
2. `docs/01-context-and-problem.md`
3. `docs/02-target-architecture.md`
4. `docs/03-implementation-plan.md`
5. `docs/04-decision-log.md`
6. `docs/05-ai-implementation-handoff.md`
7. `docs/06-test-authoring-guide.md`

If the documentation differs from the actual repository state, record the
actual state with evidence. Do not silently reverse architecture decisions.

English files at the canonical paths are authoritative. Files under `docs/ko/`
are Korean reference translations.

## Non-Negotiable Principles

- Test SQL that runs inside Snowflake. Do not treat a general database or local
  SQL engine as an equivalent substitute for Snowflake.
- Do not implement full SOR copying or bulk production-data extraction as the
  default test strategy.
- The oracle for business-logic tests is a small, deterministic synthetic
  fixture with an explicit expected result.
- Use live SOR data only for contract, compatibility, read-only differential,
  and performance checks.
- Manage test code and target DDL in the same repository and commit.
- Roles, Grants, Warehouses, Resource Monitors, and Network Policies belong to
  a separate Terraform project.
- Do not allow this repository's runner to perform arbitrary `GRANT` or
  `REVOKE` operations, create users or Roles, or change production
  infrastructure.
- Do not execute DDL or DML in production. Treat PROD access as read-only until
  explicit approval and a separate deployment path are documented.
- Do not commit credentials, account identifiers, private keys, tokens,
  personal information, or real customer identifiers.
- Do not put sensitive information in query tags, object names, logs, or test
  results.
- By default, do not store or print raw failing rows. Use counts, aggregates,
  hashes, and limited non-sensitive diagnostics.

## Implementation Approach

- Address one Phase and one clear acceptance criterion at a time.
- Begin the first implementation with Phase 0 in
  `docs/03-implementation-plan.md`.
- First investigate the repository's existing DDL structure, CI commands,
  Python standards, and formatting tools.
- Do not introduce unapproved dependencies or guessed runtime versions.
- Separate Snowflake connection code from business rules.
- Put SQL execution behind an adapter or protocol so the runner can be unit
  tested without a Snowflake connection.
- Identify every created object by run ID, and never delete objects outside the
  allowed CI namespace.
- Run cleanup on both success and failure, and validate target names against an
  allowlist.
- Baseline and candidate must use the same source binding and comparison
  conditions.
- Exact-result comparison must not depend on row order and must preserve
  duplicate multiplicity.
- Do not create tests that depend on date, timezone, Role, session parameters,
  or randomness.
- Preserve failure categories: `LOGIC_FAILURE`, `SOURCE_CONTRACT_FAILURE`,
  `INFRA_FAILURE`, `SECURITY_FAILURE`, and `PERFORMANCE_FAILURE`.

## Validation and Reporting

- Run relevant unit tests, formatter, linter, and dry-run before and after
  changes.
- If validation requires Snowflake and connection information is unavailable,
  report it as `NOT_RUN`; do not silently skip it.
- Do not describe unsuccessful validation as successful.
- At the end of each task, summarize changed files, commands run, validation
  results, remaining risks, and the next task.
- If an architecture decision is required, add a proposed decision to
  `docs/04-decision-log.md` and wait for human approval.

## Using Cline

Cline can recognize `AGENTS.md` as a workspace rule. For substantial work,
investigate in Plan mode or with `/deep-planning`, then execute in Act mode.
Do not include multiple Phases in one task.
