# Repository instructions for AI agents — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어 문서인
> [`AGENTS.md`](../../AGENTS.md)가 기준 규칙이다.

이 파일은 이 저장소에서 작업하는 Cline, Codex 및 기타 코딩 에이전트에 적용된다.

## 작업 전 필수 읽기

코드를 수정하기 전에 다음 문서를 순서대로 전부 읽는다.

1. `README.md`
2. `docs/01-context-and-problem.md`
3. `docs/02-target-architecture.md`
4. `docs/03-implementation-plan.md`
5. `docs/04-decision-log.md`
6. `docs/05-ai-implementation-handoff.md`
7. `docs/06-test-authoring-guide.md`

문서와 실제 저장소 상태가 다르면 실제 상태를 증거와 함께 기록하되, 아키텍처 결정을 조용히 뒤집지 않는다.

## 변경 불가 원칙

- Snowflake 안에서 실행되는 SQL을 테스트한다. 일반 데이터베이스나 로컬 SQL 엔진을 Snowflake의 동등한 대체물로 간주하지 않는다.
- SOR 전체 복사 또는 운영 데이터 대량 추출을 기본 테스트 전략으로 구현하지 않는다.
- 업무 로직 테스트의 정답은 작고 결정적인 synthetic fixture와 명시적 expected result다.
- 실제 SOR 데이터는 contract, compatibility, read-only differential 및 성능 검사에만 사용한다.
- 테스트 코드와 대상 DDL은 같은 저장소와 commit에서 관리한다.
- Role, Grant, Warehouse, Resource Monitor, Network Policy는 별도 Terraform 프로젝트의 책임이다.
- 이 저장소의 러너가 임의의 `GRANT`, `REVOKE`, 사용자·Role 생성 또는 운영 인프라 변경을 수행하게 만들지 않는다.
- 운영 환경에 DDL 또는 DML을 실행하지 않는다. 명시적 승인과 별도 배포 경로가 문서화되기 전에는 PROD 접근은 read-only로 취급한다.
- 인증정보, account identifier, private key, token, 개인정보 또는 실제 고객 식별자를 commit하지 않는다.
- Query tag, 객체명, 로그 및 테스트 결과에 민감정보를 넣지 않는다.
- 실패 행 원문 저장과 출력은 기본적으로 금지한다. count, aggregate, hash와 제한된 비민감 진단정보를 사용한다.

## 구현 방식

- 한 번에 하나의 Phase와 하나의 명확한 acceptance criterion만 다룬다.
- 첫 구현은 `docs/03-implementation-plan.md`의 Phase 0에서 시작한다.
- 저장소의 기존 DDL 구조, CI 명령, Python 표준과 formatting 도구를 먼저 조사한다.
- 승인되지 않은 dependency나 runtime version을 추측해 도입하지 않는다.
- Snowflake 연결 코드와 비즈니스 규칙을 분리한다.
- SQL 실행은 adapter/protocol 뒤에 두어 runner 자체를 Snowflake 연결 없이 단위 테스트할 수 있게 한다.
- 모든 생성 객체는 run ID로 식별하고, 허용된 CI namespace 밖의 객체는 삭제하지 않는다.
- cleanup은 success와 failure 양쪽에서 실행하고, 대상 이름을 allowlist로 검증한다.
- baseline과 candidate는 동일한 source binding과 동일 비교 조건을 사용한다.
- exact result 비교는 row order에 의존하지 않고 duplicate multiplicity를 보존한다.
- 날짜, timezone, role, session parameter 및 난수에 의존하는 테스트를 만들지 않는다.
- 테스트 실패는 원인 분류를 유지한다: `LOGIC_FAILURE`, `SOURCE_CONTRACT_FAILURE`, `INFRA_FAILURE`, `SECURITY_FAILURE`, `PERFORMANCE_FAILURE`.

## 검증과 보고

- 변경 전후에 관련 unit test, formatter, linter와 dry-run을 실행한다.
- Snowflake가 필요한 검증은 연결정보가 없으면 건너뛰지 말고 `NOT_RUN`으로 명시한다.
- 성공하지 않은 검증을 성공했다고 표현하지 않는다.
- 각 작업 완료 시 변경 파일, 실행한 명령, 검증 결과, 남은 위험과 다음 작업을 요약한다.
- 아키텍처 결정이 필요한 경우 `docs/04-decision-log.md`에 proposed decision을 추가하고 사람의 승인을 기다린다.

## Cline 사용

Cline은 `AGENTS.md`를 workspace rule로 인식할 수 있다. 큰 작업은 Plan 모드 또는 `/deep-planning`으로 조사한 뒤 Act 모드에서 실행한다. 작업 하나에 여러 Phase를 넣지 않는다.
