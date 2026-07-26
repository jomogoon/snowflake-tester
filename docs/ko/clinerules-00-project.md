# Snowflake testing project rule — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Cline project rule](../../.clinerules/00-project.md)이 기준 규칙이다.

모든 작업 전에 `/AGENTS.md`와 `/docs/01-context-and-problem.md`부터
`/docs/06-test-authoring-guide.md`까지 읽는다.

- 현재 승인된 Phase 하나만 수행한다.
- no-copy, least-privilege, Terraform responsibility separation을 지킨다.
- PROD mutation, Grant 변경, 데이터 추출과 unrestricted scan을 수행하지 않는다.
- 미확정 회사 정보를 추측하지 않는다.
- 구현 전 Plan을 제시하고, 검증 결과는 PASS/FAIL/NOT_RUN으로 구분한다.
