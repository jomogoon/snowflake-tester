# Snowflake DDL Testing

This repository is a DDL project for managing Snowflake Views and SQL TVFs
(UDTFs) in Git and validating them deterministically before production
deployment.

The current documentation is the pre-implementation architecture baseline.
Before applying it to a company repository, first investigate the existing DDL
deployment method, CI tooling, Snowflake account structure, and naming
conventions, then incorporate the findings.

English is the canonical documentation language. The
[Korean documentation](docs/ko/README.md) is maintained as a reference.

## Core Direction

- Continue to process data inside Snowflake.
- Do not use bulk SOR data copying as the default strategy.
- Validate business-logic correctness with small synthetic fixtures.
- Use live SOR data only for contract checks and read-only differential checks.
- Manage target DDL and business tests in the same repository and commit.
- Keep the existing Terraform project as the source of truth for
  infrastructure permissions such as Roles, Grants, and Warehouses.
- The test runner must not change Grants or production objects.
- Initially use an isolated execution namespace in UAT as a staging substitute.
- Keep test results advisory until the Pilot is stable.

## Documentation

1. [Context and problem definition](docs/01-context-and-problem.md)
2. [Target architecture](docs/02-target-architecture.md)
3. [Phased implementation plan](docs/03-implementation-plan.md)
4. [Architecture decision log](docs/04-decision-log.md)
5. [Cline + Opus implementation handoff](docs/05-ai-implementation-handoff.md)
6. [Draft test authoring guide](docs/06-test-authoring-guide.md)
7. [Phase 0 discovery record](docs/implementation-discovery.md)
8. [AI working rules](AGENTS.md)
9. [Korean reference documentation](docs/ko/README.md)
10. [Cline project rule](.clinerules/00-project.md)

## Proposed Repository Structure

The structure below is the target. After investigating the actual DDL project,
apply it while preserving existing conventions as much as possible.

```text
snowflake-tester/
├── objects/
│   ├── views/
│   └── functions/
├── tests/
│   ├── cases/
│   ├── fixtures/
│   ├── expected/
│   └── contracts/
├── examples/
├── tools/
│   └── snowflake_tester/
├── config/
├── docs/
├── AGENTS.md
└── README.md
```

## Local Sample Skeleton

A dependency-free, illustrative runner skeleton and one fully synthetic case
are included:

- [Runner skeleton](tools/snowflake_tester/README.md)
- [Position-as-of sample](examples/position_as_of/README.md)

Run its offline unit tests with an approved Python runtime:

```bash
PYTHONPATH=tools/snowflake_tester/src \
python3 -m unittest discover -s tools/snowflake_tester/tests -v
```

This sample does not select the final runtime, manifest, or directory layout.
It does not connect to Snowflake. Snowflake validation remains `NOT_RUN` until
the company-specific connection and permission TODOs are completed.

## When a Person Starts Work

1. Review the assumptions and unresolved questions in
   [Context and problem definition](docs/01-context-and-problem.md).
2. Perform only Phase 0 from the
   [Phased implementation plan](docs/03-implementation-plan.md).
3. Select one complex TVF and one reproducible historical defect for the Pilot.
4. Request required Snowflake permissions through a separate Terraform change;
   do not create them from the DDL repository.
5. Use the [draft test authoring guide](docs/06-test-authoring-guide.md) to
   prepare the Pilot inputs and oracle.

## When Starting with Cline

Open this repository in VS Code and use Cline Plan mode or `/deep-planning`.
Use the “First Cline task” prompt from the
[Cline + Opus implementation handoff](docs/05-ai-implementation-handoff.md)
verbatim.

Before implementation begins, confirm that Cline has read `AGENTS.md` and all
core documents.
