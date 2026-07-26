# Snowflake testing project rule

Before any work, read `/AGENTS.md` and every document from
`/docs/01-context-and-problem.md` through
`/docs/06-test-authoring-guide.md`.

- Perform only the one currently approved Phase.
- Preserve no-copy, least-privilege, and Terraform responsibility separation.
- Do not perform PROD mutations, Grant changes, data extraction, or
  unrestricted scans.
- Do not guess unresolved corporate facts.
- Present a Plan before implementation and classify validation results as
  PASS, FAIL, or NOT_RUN.

See the [Korean reference](../docs/ko/clinerules-00-project.md).
