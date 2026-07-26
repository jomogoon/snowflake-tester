# Start Snowflake testing work

1. Read `AGENTS.md`, `README.md` and all files under `docs/01-*.md` through
   `docs/06-*.md`.
2. Inspect `git status`, repository structure and existing build/test/release conventions.
3. State the single Phase or work package that is in scope.
4. Work in Plan mode first. List evidence, proposed files, tests, validation commands and risks.
5. Do not connect to Snowflake, mutate Terraform or change PROD unless the current approved work package explicitly authorizes it.
6. Do not assume corporate account names, roles, authentication, CI tooling or approved dependencies.
7. Wait for human approval before switching to Act mode.
8. In Act mode, implement only the approved scope and run proportionate verification.
9. Report changed files, commands, PASS/FAIL/NOT_RUN results, decisions, risks and exactly one recommended next work package.

If no Phase has been approved, perform only Phase 0 from `docs/03-implementation-plan.md` and create or update `docs/implementation-discovery.md`.
