# Cline + Opus 구현 인수인계 — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Cline + Opus Implementation Handoff](../05-ai-implementation-handoff.md)가
> 기준 문서다.

## 1. 목적

이 문서는 회사의 VS Code, Cline과 Claude Opus 4.6 환경에서 다음 AI 작업자가 안전하게 구현을 시작하고 여러 task에 걸쳐 이어갈 수 있게 하는 실행 지시서다.

이 문서만 읽고 전체 framework를 한 번에 구현하지 않는다. 먼저 저장소와 회사 환경을 조사하고 [단계별 구현 계획](03-implementation-plan.md)의 한 Phase씩 진행한다.

## 2. Cline 설정과 작업 방식

### 권장 방식

- 저장소 root를 VS Code workspace로 연다.
- Cline Rules에서 `AGENTS.md`가 감지되고 활성화되었는지 확인한다.
- 큰 작업은 Plan 모드 또는 `/deep-planning`으로 시작한다.
- 계획 승인 후 Act 모드에서 한 Phase 또는 하나의 work package만 구현한다.
- Checkpoint를 활성화한다.
- 하나의 Cline task에는 하나의 명확한 목표만 둔다.
- context가 커지면 완료 내용을 문서화한 뒤 `/newtask`로 다음 목표를 시작한다.

Cline은 `AGENTS.md`를 cross-tool workspace rule로 인식하며 `.clinerules/`의 Markdown rules와 workflows도 지원한다. 자세한 동작은 [Cline Rules](https://docs.cline.bot/customization/cline-rules), [Plan & Act](https://docs.cline.bot/core-workflows/plan-and-act), [Tasks](https://docs.cline.bot/core-workflows/task-management)를 참고한다.

## 3. 모든 AI task의 필수 시작 절차

1. `git status`와 현재 branch를 확인한다.
2. `AGENTS.md`와 다음 문서를 전부 읽는다.
   - `README.md`
   - `docs/01-context-and-problem.md`
   - `docs/02-target-architecture.md`
   - `docs/03-implementation-plan.md`
   - `docs/04-decision-log.md`
   - `docs/06-test-authoring-guide.md`
   - 이 문서
3. 기존 파일 구조, build/test command와 conventions를 조사한다.
4. 사용자가 지정한 Phase/work package의 범위를 다시 진술한다.
5. 변경할 파일, test, 검증 명령과 위험을 먼저 계획한다.
6. 미확정 corporate fact를 추측하지 말고 증거를 찾거나 질문한다.
7. 승인된 범위만 구현한다.
8. 관련 검증을 실행하고 실제 결과를 기록한다.
9. 완료 보고에 남은 위험과 다음 한 작업을 제시한다.

## 4. AI가 절대로 추측하면 안 되는 항목

- UAT와 PROD의 account 관계
- 실제 database/schema/role/warehouse 이름
- CI 플랫폼
- Snowflake 인증 방식
- Python 버전과 package manager
- 승인된 third-party dependency
- Terraform module의 위치와 interface
- PROD shadow namespace 존재 여부
- SOR가 imported share인지 여부
- 민감정보 분류와 evidence 보존기간

이 정보가 저장소에서 발견되지 않으면 `docs/implementation-discovery.md`의 open questions에 기록하고 담당자에게 질문한다.

## 5. AI에 허용되지 않은 작업

명시적인 사람 승인 없이는 다음을 수행하지 않는다.

- PROD DDL 또는 DML
- UAT/PROD `GRANT`, `REVOKE`, Role/User 변경
- Terraform apply
- PROD 데이터 copy, unload 또는 로컬 추출
- unrestricted live query 또는 전체 table scan
- 실제 credential 생성·변경·출력
- 임의 database/schema drop
- 기존 release pipeline 교체
- 새로운 staging 환경 생성
- expected result를 현재 구현 결과에서 자동 생성해 정답으로 commit

Phase 0에서는 Snowflake 연결과 모든 외부 변경 자체가 금지된다.

## 6. 첫 번째 Cline 작업

### 목적

`docs/03-implementation-plan.md`의 Phase 0만 수행해 실제 회사 저장소 기준의 discovery 문서를 만든다. 구현 코드는 작성하지 않는다.

### Cline에 붙여넣을 프롬프트

```text
/deep-planning

이 저장소의 Snowflake DDL testing initiative에서 Phase 0 Discovery만 수행하라.

먼저 다음 파일을 전부 읽고 준수하라.
- @AGENTS.md
- @README.md
- @docs/01-context-and-problem.md
- @docs/02-target-architecture.md
- @docs/03-implementation-plan.md
- @docs/04-decision-log.md
- @docs/05-ai-implementation-handoff.md
- @docs/06-test-authoring-guide.md

목표:
1. 실제 DDL 저장소 구조와 기존 release/CI conventions를 증거 기반으로 조사한다.
2. View/TVF DDL 위치, templating, 실행 순서, lint/test/build 명령을 찾는다.
3. Snowflake, Terraform, 인증, account 구조와 관련해 저장소에서 확인 가능한 사실과 확인 불가능한 사항을 분리한다.
4. Pilot 후보 TVF 선정 기준을 적용하고, 가능한 후보가 있으면 근거와 함께 제시한다.
5. Phase 1에서 변경할 정확한 파일과 필요한 test를 제안한다.

제약:
- 구현 코드를 작성하지 않는다.
- Snowflake에 연결하거나 query를 실행하지 않는다.
- Terraform을 수정하거나 실행하지 않는다.
- 기존 DDL을 변경하지 않는다.
- corporate fact를 추측하지 않는다.
- 발견한 secret이나 민감정보를 응답 또는 문서에 복사하지 않는다.

산출물:
- docs/implementation-discovery.md 갱신

문서에는 아래 섹션을 포함한다.
- 조사 일시와 범위
- Repository inventory
- 현재 DDL release flow
- CI/build/test commands
- Snowflake object/dependency conventions
- Terraform interface facts
- Pilot 후보와 선정 근거
- 확인된 가정
- Open questions와 decision owner
- Phase 1 proposed changes
- Risks and blockers

Plan 모드에서 조사와 계획을 완료한 뒤 나에게 요약하고 승인을 기다려라.
승인받은 뒤 Act 모드에서는 discovery 문서만 갱신하고 멈춰라.
```

### Phase 0 완료 검토

사람 reviewer는 다음을 확인한다.

- 문서의 사실마다 파일 경로나 명령 등 근거가 있는가
- AI가 account와 권한을 추측하지 않았는가
- 실제 release 명령이 확인되었는가
- Pilot 후보의 business owner와 과거 결함이 확인 가능한가
- Phase 1의 runtime/dependency 결정에 필요한 정보가 충분한가
- Terraform 변경 요구가 최소 권한으로 표현됐는가

## 7. 두 번째 Cline 작업

Phase 0가 승인된 뒤 Phase 1 local foundation만 구현한다.

```text
승인된 @docs/implementation-discovery.md와
@docs/03-implementation-plan.md의 Phase 1을 기준으로 local foundation만 구현하라.

작업 전:
1. 모든 repository rules와 architecture 문서를 다시 읽는다.
2. discovery에서 승인된 runtime, package manager와 conventions를 확인한다.
3. 변경할 파일과 unit test 목록을 Plan 모드에서 제시하고 승인을 기다린다.

구현 범위:
- 최소 CLI scaffold
- versioned configuration/manifest validation
- run namespace planner
- strict identifier/allowlist validation
- Snowflake session protocol과 fake recording implementation
- deterministic statement plan
- comparison plan의 unit tests
- cleanup target safety negative tests
- validate와 dry-run/plan command

금지:
- 실제 Snowflake 연결
- connector credential 처리
- UAT/PROD object 생성
- Terraform 변경
- Pilot DDL 변경
- 승인되지 않은 dependency 추가

완료 조건:
- discovery에서 확인한 formatter/linter/unit test 통과
- invalid manifest와 unsafe cleanup target test 포함
- sample manifest와 CLI usage 문서화
- 실행하지 않은 external validation은 NOT_RUN으로 보고
```

## 8. Phase 2 이후 Cline task 분할

하나의 task에서 Phase 2 전체를 구현하지 않는다. 다음처럼 분할한다.

1. Snowflake session adapter와 fake contract test
2. safe namespace provision/cleanup
3. fixture schema와 typed loader
4. Pilot DDL rendering/deploy
5. exact multiset comparison
6. JUnit/JSON reporting
7. query tag와 query metadata
8. CI advisory integration
9. cleanup failure와 orphan janitor

각 task는 자체 acceptance criterion과 test를 가진다.

Phase 3도 다음처럼 분할한다.

1. baseline artifact resolver
2. deterministic cohort specification
3. live-filtered adapter
4. single-statement progressive differential
5. cost budget와 timeout
6. sanitized evidence

## 9. 구현 설계 규칙

### 9.1 모듈 경계

권장 dependency 방향:

```text
CLI
  → application/orchestration
    → domain models and planners
      ← infrastructure adapters
```

- domain과 planning은 Snowflake connector를 import하지 않는다.
- Snowflake adapter는 session protocol을 구현한다.
- SQL template rendering과 SQL execution을 분리한다.
- environment configuration과 business test manifest를 분리한다.
- reporting은 execution result model만 받는다.

### 9.2 Safety by construction

- identifier는 typed value object 또는 validated model로 표현한다.
- arbitrary SQL interpolation을 공통 helper로 숨기지 않는다.
- environment별 allowed statement type을 명시한다.
- cleanup 전에 resolved fully qualified target를 검증한다.
- drop command는 test에서 금지 대상이 거부됨을 먼저 증명한다.
- 모든 mutating operation은 dry-run plan으로 확인 가능해야 한다.

### 9.3 Test strategy

- orchestration unit test는 fake recording session을 사용한다.
- generated SQL은 stable snapshot/golden test로 검증할 수 있다.
- fixture expected는 현재 구현을 실행해 자동 생성하지 않는다.
- duplicate와 NULL의 negative test를 반드시 포함한다.
- actual Snowflake test는 별도 marker/tag로 분리한다.
- credential이 없으면 integration test는 `NOT_RUN`으로 명확히 보고한다.

## 10. 구현 상태 인수인계 형식

각 Cline task가 끝날 때 다음 형식으로 보고하고 필요하면 `docs/implementation-discovery.md` 또는 별도 status 문서를 갱신한다.

```markdown
## Task result

### Scope
- 수행한 work package

### Changed
- 파일과 핵심 변경

### Verified
- 실행 명령
- PASS/FAIL/NOT_RUN

### Decisions
- 새 decision 또는 기존 decision 영향

### Risks
- 남은 위험과 blocker

### Next
- 다음에 수행할 하나의 work package
```

## 11. AI review checklist

AI가 “완료”라고 말하기 전에 확인한다.

- [ ] 지정된 Phase 밖의 변경이 없는가
- [ ] 운영 또는 Terraform mutation이 없는가
- [ ] 신규 dependency가 승인·고정됐는가
- [ ] safety negative test가 있는가
- [ ] cleanup이 success/failure 모두에서 실행되는가
- [ ] row order와 duplicate semantics가 올바른가
- [ ] sensitive row가 로그에 노출되지 않는가
- [ ] 실제 실행하지 않은 검증을 구분했는가
- [ ] 관련 문서와 decision log가 일치하는가
- [ ] 다음 작업이 하나의 명확한 목표인가

## 12. Cline custom workflow

이 저장소에는 `.clinerules/workflows/start-snowflake-testing.md`도 포함한다. Cline에서 custom workflow가 활성화된 경우 `/start-snowflake-testing.md`로 동일한 시작 절차를 불러올 수 있다.
