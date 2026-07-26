# 단계별 구현 계획 — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Phased Implementation Plan](../03-implementation-plan.md)이 기준 문서다.

## 1. 구현 전략

이 프로젝트는 전사 플랫폼을 먼저 만드는 방식이 아니라, 복잡한 TVF 한 개를 실제 release 흐름에서 검증하는 vertical slice로 시작한다.

각 Phase는 다음 원칙을 따른다.

- 하나의 Phase가 독립적으로 가치를 제공해야 한다.
- 다음 Phase는 이전 Phase의 exit criteria를 만족한 뒤 시작한다.
- 기술 기능보다 deterministic result, 안전한 cleanup과 운영 비용을 우선한다.
- Pilot 기간에는 advisory로 실행하고 충분한 관측 없이 blocking으로 전환하지 않는다.
- 회사 정보가 없는 부분은 구현자가 추측하지 않고 Phase 0에서 확인한다.

## 2. 전체 Roadmap

```mermaid
flowchart LR
    P0["Phase 0<br/>Discovery"] --> P1["Phase 1<br/>Local foundation"]
    P1 --> P2["Phase 2<br/>UAT fixture Pilot"]
    P2 --> P3["Phase 3<br/>No-copy differential"]
    P3 --> P4["Phase 4<br/>CI Gate & governance"]
    P4 --> P5["Phase 5<br/>Scale & staging decision"]
```

## 3. Phase 0 — Discovery와 Pilot 선정

### 목표

실제 DDL 저장소와 회사 환경을 조사해 구현 전제와 권한 경계를 확정한다. 이 단계에서는 Snowflake 객체나 Terraform을 변경하지 않는다.

### 작업

#### 저장소 조사

- 현재 View/TVF DDL 경로와 파일 naming 파악
- DDL template, variable substitution과 배포 순서 파악
- 기존 lint, formatter, test와 package manager 파악
- CI 설정과 release command 파악
- object dependency를 표현하는 기존 manifest 유무 확인
- Git branch protection과 CODEOWNERS 확인

#### Snowflake 환경 조사

- UAT/PROD account 분리 여부 확인
- SOR 제공 방식 확인: imported share, secure view, 동일 account object 등
- CI가 사용할 수 있는 UAT namespace 확인
- temporary/transient 객체 정책 확인
- PROD read-only shadow 실행 가능 여부 확인
- Query History와 cost metadata 접근 가능 여부 확인
- naming, tagging, masking, managed access 기준 확인

#### Terraform interface 조사

- Role과 Grant module 구조 확인
- CI workload identity와 secret 전달 방식 확인
- warehouse와 Resource Monitor 생성 방식 확인
- DDL 저장소가 Terraform 변경을 요청하는 절차 확인

#### Pilot 선정

아래 조건을 만족하는 TVF 한 개를 고른다.

- 2개 이상의 SOR를 조인
- 명확한 업무 owner가 존재
- 최근 결함이나 변경 사례가 있음
- expected result를 작은 입력으로 설명 가능
- 전체 실행이 지나치게 비싸지 않음
- output grain과 key가 정의됨

### 산출물

- `docs/implementation-discovery.md`
- Pilot object와 source dependency 목록
- 현재 release 흐름 diagram
- 미확정 사항과 decision owner
- Terraform 변경 요구사항 초안
- Phase 1의 구체적 파일 변경 계획

### Exit criteria

- Pilot DDL을 Git에서 재현하는 명령이 확인됨
- Pilot의 모든 source와 output contract가 식별됨
- CI가 생성해도 되는 UAT namespace가 합의됨
- PROD read와 UAT create/drop 권한 경계가 합의됨
- 사용할 runtime과 승인된 dependency 정책이 확인됨
- 과거 결함 하나를 fixture로 표현할 수 있음

### 이 단계에서 하지 않는 것

- Snowflake 연결 코드 구현
- 운영 DDL 실행
- Terraform 적용
- framework dependency 추가

## 4. Phase 1 — Local foundation

### 목표

Snowflake 연결 없이 runner의 configuration, planning, lifecycle과 비교 의미를 검증할 수 있는 최소 구조를 만든다.

Python thin CLI가 현재 권장안이지만 Phase 0에서 회사 표준과 기존 도구를 확인한 뒤 확정한다.

> 현재 저장소 상태: `tools/snowflake_tester`에는 identifier 검증,
> exact-multiset SQL planning과 recording session을 보여주는 외부 dependency
> 없는 로컬 스켈레톤이 있다. 이는 승인된 runtime 선택이 아니며 Phase 1
> exit criteria를 충족하지 않는다. Snowflake 검증은 `NOT_RUN`이다.

### 권장 모듈

```text
tools/snowflake_tester/
├── src/snowflake_tester/
│   ├── cli
│   ├── config
│   ├── manifest
│   ├── planning
│   ├── execution
│   ├── comparison
│   ├── reporting
│   └── safety
└── tests/
```

### 작업

- CLI entry point
- versioned manifest schema
- configuration validation
- environment와 source mode enum
- identifier validation과 allowlist
- run ID와 namespace resolver
- statement plan model
- Snowflake session protocol/interface
- fake/in-memory recording session
- comparison SQL generator의 unit test
- cleanup target safety validator
- JUnit/JSON result model
- `validate` command
- `plan` 또는 `dry-run` command

### 최소 manifest 예시

최종 문법이 아니라 Phase 1 설계 출발점이다.

```yaml
version: 1

object:
  id: position_as_of
  type: table_function
  ddl: objects/functions/position_as_of.sql

sources:
  - logical_name: trades
    contract: tests/contracts/trades.yml

tests:
  - id: cancelled_trade_is_excluded
    mode: fixture
    fixture: tests/fixtures/position_as_of/cancelled_trade
    expected: tests/expected/position_as_of/cancelled_trade.csv
    comparison: exact_multiset
```

### Exit criteria

- 잘못된 manifest가 명확한 오류로 거부됨
- 임의 identifier가 SQL에 직접 연결되지 않음
- plan 결과가 deterministic하게 snapshot test됨
- cleanup validator가 허용되지 않은 database/schema를 거부함
- Snowflake 연결 없이 runner unit test가 실행됨
- 문서화된 CLI help와 sample manifest가 존재함

### 이 단계에서 하지 않는 것

- 실제 Snowflake object 생성
- fixture upload
- PROD 연결
- full SQL parser 또는 lineage engine 구현

## 5. Phase 2 — UAT fixture vertical slice

### 목표

Pilot TVF의 실제 DDL을 UAT의 격리 namespace에 배포하고 synthetic fixture로 과거 결함을 탐지한다.

Pilot contract, fixture, expected result와 검토 증적은
[테스트 작성 가이드 초안](06-test-authoring-guide.md)에 따라 준비한다.

### Terraform 선행조건

실제 이름은 회사 표준에 맞춰야 한다.

- CI test database 또는 managed schema
- test runner service role
- 전용 test warehouse
- UAT create/drop 범위
- UAT source read가 필요한 경우 최소 SELECT
- authentication/network 설정
- timeout과 cost guardrail

### 작업

- Snowflake connector/session adapter
- session parameter 고정: timezone 등
- query tag 설정
- run namespace provision
- fixture table 생성과 typed row load
- source binding/adapter 생성
- Pilot candidate DDL rendering과 배포
- compile/signature test
- exact multiset comparison
- no-rows와 scalar assertion
- query ID와 duration 수집
- failure category 분류
- JUnit/JSON output
- `finally` cleanup
- TTL orphan janitor의 dry-run과 안전성 검사

### Pilot fixture set

대상 업무에 해당하는 항목 중 최소 8~12개 case를 선정한다.

- happy path
- 과거 결함 재현
- NULL key/value
- duplicate input
- cancelled/corrected event
- as-of date 직전·당일·직후
- currency scale와 rounding
- late-arriving record
- source conflict와 precedence
- join multiplicity
- empty input
- output schema/signature

### 운영 방식

- PR에 결과를 게시하되 초기에는 advisory
- 결과가 불안정하면 release를 막지 않고 원인을 분류
- 실제 failure row를 CI 로그에 출력하지 않음
- 테스트별 query ID로 Snowflake에서 세부 조사 가능하게 함

### Exit criteria

- 과거 결함을 원래 DDL에서 FAIL, 수정 DDL에서 PASS로 재현
- 같은 commit의 반복 실행 결과가 동일
- UAT SOR 상태와 무관하게 fixture test가 실행
- 정상/실패/취소 경로에서 namespace가 정리됨
- 허용되지 않은 namespace 삭제 시도가 테스트로 차단됨
- 합의된 runtime과 cost budget 안에서 완료
- 개발자가 실패 원인을 JUnit/JSON과 query ID로 확인 가능

## 6. Phase 3 — No-copy live differential

### 목표

PROD 데이터를 저장하지 않고 제한된 cohort에서 직전 release와 candidate의 차이를 탐지한다.

### 선행조건

- PROD read-only service role 승인
- 실행 위치 결정:
  - 같은 account이면 승인된 test namespace에서 PROD SOR read
  - 별도 account이면 PROD 내부 shadow namespace 또는 승인된 share
- 허용 source/view와 date 범위 합의
- query budget와 timeout 합의
- 민감정보가 없는 failure evidence 형식 합의

### 작업

- baseline artifact resolver
- 동일 logical source에 대한 baseline/candidate binding
- deterministic cohort specification
- referentially closed source adapter
- 한 SQL statement의 baseline/candidate comparison
- schema → aggregate → bucket → detail 단계형 diff
- decimal/timestamp tolerance
- query history metric 수집
- bytes scanned와 duration budget
- source contract failure와 logic delta 분리
- 의도된 차이 waiver manifest

### Cohort 원칙

- 무작위 sample을 사용하지 않는다.
- 공통 business key의 deterministic hash를 사용한다.
- 각 SOR에 동일 cohort closure를 적용한다.
- date predicate는 가능한 한 source adapter 단계에서 적용한다.
- secure View가 predicate pushdown을 제공하지 않으면 실제 scan 비용을 먼저 측정한다.

### Exit criteria

- sequential live query에서 발생할 수 있는 input drift가 제거됨
- 데이터 복사 없이 baseline/candidate 비교가 수행됨
- 동일 cohort 재실행 결과가 안정적임
- 의도된 변경과 예상하지 않은 차이를 구분할 수 있음
- query budget 초과 시 안전하게 중단되고 분류됨
- raw PROD row가 CI artifact에 남지 않음

### Gate 정책

처음에는 advisory다. 최소 여러 실제 PR에서 false positive, false negative, runtime과 비용을 관찰한 뒤 변경 위험도별 blocking 여부를 결정한다.

## 7. Phase 4 — CI Gate와 governance

### 목표

검증된 Pilot을 기존 DDL release workflow의 공식 품질 Gate로 만들고 다른 중요 객체로 확장한다.

### 작업

- CI pipeline의 required check 연결
- changed object와 test selection
- test/DDL mapping validation
- CODEOWNERS:
  - runner 변경은 platform/release owner
  - expected result 변경은 business/data owner
- append-only 또는 보호된 evidence 저장
- baseline release catalog
- waiver owner와 expiry
- contract test schedule
- post-deploy read-only smoke
- cost와 flakiness dashboard 또는 report
- incident와 break-glass runbook

### Exit criteria

- Pilot fixture test가 required PR check
- expected result 변경에 독립 승인 적용
- tester 변경으로 Gate를 우회하기 어려운 branch protection 적용
- 모든 실행에 commit, DDL hash, runner version과 query ID 존재
- flaky test와 orphan object가 합의한 목표 이하
- release owner와 운영 지원팀의 runbook 승인

## 8. Phase 5 — 확장과 staging 재평가

### 목표

Pilot에서 검증된 패턴을 중요 데이터 제품으로 확장하고 staging 환경의 필요성을 근거 기반으로 판단한다.

### 선택 작업

- source contract registry
- affected downstream graph와 selective execution
- scheduled broader-cohort regression
- 중앙 result/evidence schema
- regional execution과 중앙 metadata aggregation
- runner를 내부 versioned package로 추출
- AWS CodeArtifact 등 승인된 package registry 사용
- DMF/Expectations를 활용한 runtime data quality monitoring
- staging/pre-production account 도입
- Tier-0 historical snapshot과 재현성 통제

### Runner 분리 기준

다음 조건이 생기기 전에는 별도 repository/package로 성급히 분리하지 않는다.

- 두 개 이상의 DDL 저장소에서 사용
- 독립 release cadence가 필요
- manifest와 CLI가 안정화
- 전담 owner와 support model 존재
- version compatibility 정책 존재

## 9. Work package backlog

| ID | Phase | 작업 | 완료 조건 |
|---|---:|---|---|
| P0-01 | 0 | DDL/release 구조 조사 | 실제 command와 파일 근거 문서화 |
| P0-02 | 0 | Snowflake/account 구조 조사 | UAT/PROD/SOR 경계 확인 |
| P0-03 | 0 | Pilot TVF 선정 | owner, bug, sources, expected grain 확인 |
| P0-04 | 0 | Terraform interface 초안 | 필요한 최소 권한과 리소스 합의 |
| P1-01 | 1 | Runner scaffold | 로컬 test와 CLI help 통과 |
| P1-02 | 1 | Manifest validator | invalid case test 통과 |
| P1-03 | 1 | Safe namespace planner | allowlist safety test 통과 |
| P1-04 | 1 | Comparison planner | deterministic snapshot test 통과 |
| P2-01 | 2 | UAT session adapter | fake/real adapter contract test 통과 |
| P2-02 | 2 | Fixture loader | typed fixture 재현 |
| P2-03 | 2 | Pilot DDL deploy | UAT compile test 통과 |
| P2-04 | 2 | Exact multiset compare | duplicate 차이 탐지 |
| P2-05 | 2 | Cleanup/janitor | 허용 namespace만 정리 |
| P2-06 | 2 | CI advisory report | JUnit/JSON 게시 |
| P3-01 | 3 | Baseline resolver | 직전 승인 artifact 식별 |
| P3-02 | 3 | Live-filtered adapter | no-copy cohort 실행 |
| P3-03 | 3 | Single-statement diff | source drift 없는 비교 |
| P3-04 | 3 | Query budget | scan/time 초과 분류 |
| P4-01 | 4 | Required Gate | Pilot PR blocking |
| P4-02 | 4 | Evidence/governance | 승인과 artifact traceability |

## 10. 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| UAT 데이터 품질 불량 | 잘못된 expected result | fixture를 oracle로 사용 |
| live SOR 변경 | false differential | 같은 statement에서 비교 |
| secure View predicate pushdown 부족 | 예상보다 높은 비용 | query profile 측정, cohort 축소, provider interface 협의 |
| cleanup 오류 | 다른 객체 삭제 | strict allowlist, prefix+database 검증, dry-run |
| runner와 expected 동시 수정 | Gate 우회 | CODEOWNERS와 독립 승인 |
| 환경별 DDL 차이 | 승격 artifact 불명확 | core hash와 rendered hash 모두 보존 |
| fixture가 현실을 못 반영 | false confidence | contract/live differential 병행 |
| Python/dependency 미승인 | 구현 지연 | Phase 0에서 표준 확인 |
| PROD read가 자동화에 미승인 | Phase 3 차단 | Phase 2 가치 독립 유지, 별도 security review |
| 과도한 framework 개발 | delivery 지연 | Pilot에 필요한 type만 구현 |

## 11. 측정 지표

Pilot부터 다음 지표를 수집한다.

- test pass/fail/error/not-run
- repeatability와 flaky rate
- total runtime와 test별 duration
- bytes scanned와 warehouse 사용량
- cleanup 성공률과 orphan 개수
- known defect detection
- PR당 test 유지비용
- escaped defect
- contract failure와 logic failure 비율
- waiver 수와 만료 위반

수치 목표는 회사 baseline을 측정한 뒤 확정하며 문서에서 임의의 숫자를 약속하지 않는다.

## 12. 공통 Definition of Done

모든 구현 작업은 다음을 만족해야 완료다.

- acceptance criterion을 자동 test로 증명
- 문서와 sample 갱신
- 관련 formatter/linter/unit test 통과
- Snowflake 검증이 필요한 경우 query ID 기록
- security와 cleanup negative test 포함
- 신규 dependency의 승인과 version pin
- 실제 실행하지 못한 검증을 `NOT_RUN`으로 명시
- 남은 위험과 후속 작업 기록
