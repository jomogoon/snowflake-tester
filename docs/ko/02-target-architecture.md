# 목표 아키텍처 — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Target Architecture](../02-target-architecture.md)가 기준 문서다.

## 1. 아키텍처 결론

Snowflake를 테스트 대상이자 테스트 실행 엔진으로 사용한다. 외부 runner는 데이터를 처리하지 않고 다음 작업만 수행한다.

1. 실행 계획 생성
2. 격리 namespace 생성
3. source binding과 fixture 준비
4. Git의 View/TVF DDL 배포
5. assertion 실행과 결과 판정
6. query metadata와 증적 수집
7. 안전한 cleanup

대량 데이터를 테스트 환경으로 복제하는 플랫폼은 만들지 않는다. 기능 정확성은 synthetic fixture로, 실제 SOR 호환성은 metadata 검사와 read-only no-copy differential 검사로 해결한다.

## 2. 아키텍처 원칙

1. **Snowflake-native execution**
   View와 TVF는 실제 Snowflake에서 compile하고 실행한다.

2. **No-copy by default**
   SOR 전체 복사와 일반적인 snapshot 생성을 기본 경로에서 제외한다.

3. **Known oracle**
   업무 로직의 정답은 품질이 불확실한 UAT 데이터가 아니라 작은 fixture와 명시적 expected result다.

4. **Replaceable source binding**
   핵심 로직은 환경별 물리 SOR 이름에 직접 결합하지 않는다.

5. **Same input, two implementations**
   differential test에서 baseline과 candidate는 동일 source binding과 동일 statement snapshot을 사용한다.

6. **Repository co-location**
   대상 DDL과 업무 테스트는 동일 저장소와 commit에서 관리한다.

7. **Infrastructure separation**
   Role, Grant, Warehouse와 Network Policy는 Terraform 프로젝트가 관리한다.

8. **Least privilege and no raw leakage**
   CI는 허용된 namespace만 변경하며 PROD는 read-only다. 실패 원문은 기본적으로 저장하거나 출력하지 않는다.

9. **Advisory before blocking**
   Pilot 결과의 안정성과 비용을 확인한 뒤에만 release blocking Gate로 승격한다.

## 3. 논리 구성

```mermaid
flowchart TB
    G["Git DDL repository<br/>DDL · contracts · tests"] --> CI["Existing CI pipeline"]
    CI --> R["Snowflake test runner"]

    subgraph CP["Control plane"]
        R
        M["Test manifest compiler"]
        O["Result formatter<br/>JUnit · JSON"]
        R --> M
        R --> O
    end

    subgraph EP["Snowflake execution plane"]
        I["Run-scoped INPUT"]
        B["BASELINE implementation"]
        C["CANDIDATE implementation"]
        A["Assertion engine"]
        E["Test evidence"]
        I --> B
        I --> C
        B --> A
        C --> A
        A --> E
    end

    M --> I
    M --> B
    M --> C
    A --> O
```

### 3.1 Control plane

Control plane은 DDL 저장소 안의 thin runner다.

- manifest와 configuration 검증
- identifier allowlist 검증
- DDL template rendering
- dependency 순서 계산
- Snowflake session orchestration
- test selection과 comparison SQL 생성
- query ID와 timing 수집
- JUnit/JSON 출력
- cleanup과 orphan 탐지

Control plane은 SOR row를 로컬로 가져와 변환하지 않는다.

### 3.2 Execution plane

Execution plane은 Snowflake 안의 run-scoped namespace다.

- `INPUT`: fixture 또는 read-only source adapter
- `BASELINE`: 직전 승인 release DDL
- `CANDIDATE`: 현재 branch의 DDL
- `ACTUAL` 또는 result object: 필요한 경우에만 제한된 중간 결과
- `CONTROL`: 결과 metadata

실제 object naming은 회사 naming standard를 따른다. 예시 이름을 그대로 운영에 사용하지 않는다.

## 4. Source adapter와 compile-time binding

### 4.1 문제

다음처럼 PROD 물리 객체를 TVF 본문에 직접 쓰면 fixture로 바꾸기 어렵다.

```sql
SELECT ...
FROM PROD_SOR_DB.TRADING.V_TRADES
JOIN PROD_REF_DB.SECURITY.V_INSTRUMENT ...
```

SQL UDF/UDTF는 테이블명을 일반 scalar 인자처럼 전달해 `IDENTIFIER()`로 동적으로 참조하는 방식에 제약이 있다. 따라서 source 주입은 runtime이 아니라 DDL rendering 또는 database-relative logical object를 통해 수행한다.

### 4.2 목표 형태

핵심 SQL은 논리 source만 사용한다.

```sql
SELECT ...
FROM {{ source("trades") }} AS t
JOIN {{ source("instruments") }} AS i
  ON ...
```

환경별 binding 예:

```yaml
sources:
  trades:
    fixture: RUN_INPUT.TRADES
    uat_live: UAT_INPUT.TRADES
    prod_live: PROD_SOR_DB.TRADING.V_TRADES
```

실제 manifest 문법은 Phase 1에서 회사의 기존 templating과 release 도구를 조사한 뒤 확정한다. 이미 Jinja, variable substitution 또는 자체 배포 template이 있다면 중복 구현하지 않는다.

### 4.3 Adapter contract

각 logical source는 다음 계약을 갖는다.

- logical name과 owner
- physical binding
- 컬럼명과 Snowflake 타입
- key 또는 업무 grain
- nullable 규칙
- 날짜, timezone, 통화와 단위
- freshness 기준
- 허용된 test modes
- 민감도 등급

업무 로직은 adapter contract에 의존하고 provider의 내부 View 구현에는 의존하지 않는다.

## 5. 네 가지 테스트 입력 모드

### 5.1 `fixture`

업무 로직 테스트의 기본 모드다.

```mermaid
flowchart LR
    F["Small synthetic fixture"] --> I["Run INPUT"]
    I --> C["Candidate View/TVF"]
    C --> X["Expected result comparison"]
```

- 실제 SOR를 읽지 않는다.
- 수십 또는 수백 행의 typed fixture를 사용한다.
- 과거 버그, NULL, 중복, 날짜 경계, 통화와 정정 이벤트를 표현한다.
- row order와 session 상태에 독립적이어야 한다.
- PR의 blocking Gate 후보가 된다.

fixture는 inline `VALUES`, CSV/JSON manifest 또는 작은 Snowflake temporary/transient table로 표현할 수 있다. 최종 형식은 기존 회사 도구와 보안정책에 맞춰 선택한다.

### 5.2 `metadata`

실제 SOR의 interface 호환성을 가볍게 검사한다.

- object 존재와 접근 가능 여부
- 컬럼명, 순서와 타입
- key, NULL과 accepted value의 제한된 검사
- freshness와 volume 범위

실패는 `SOURCE_CONTRACT_FAILURE`로 분류하며 로직 test와 섞지 않는다.

### 5.3 `live-filtered`

데이터를 저장하지 않고 실제 SOR의 제한된 cohort로 baseline과 candidate를 비교한다.

```mermaid
flowchart LR
    S["PROD SOR<br/>read-only"] --> A["Filtered INPUT adapter"]
    A --> B["Baseline DDL"]
    A --> C["Candidate DDL"]
    B --> D["One-statement differential"]
    C --> D
```

권장 cohort:

- 명시적 business date 범위
- 공통 business key의 deterministic hash bucket
- 과거 중요 결산일 또는 알려진 결함 구간
- 참조관계를 유지하는 closed cohort

baseline과 candidate를 하나의 SQL statement 안에서 비교하면 statement 시작 전에 commit된 동일 상태를 읽는다. 두 개의 순차 query로 비교하지 않는다.

UAT와 PROD가 별도 account라면 이 모드는 PROD 내부의 승인된 read-only shadow namespace 또는 승인된 share가 필요하다. 그 권한이 없을 때 runner가 우회 복사를 시도해서는 안 된다.

### 5.4 `snapshot`

기본값이 아닌 예외 모드다.

다음과 같은 경우에만 사용을 검토한다.

- Tier-0 규제·재무 산출의 historical reproducibility
- provider가 일관된 시점 interface를 제공하지 않음
- secure View의 predicate pushdown이 없어 no-copy query 비용이 더 큼
- 결함 분석을 위해 특정 최소 입력을 보존해야 함

snapshot은 범위, owner, 보존기간, masking, 비용과 삭제 기준을 명시적으로 승인받아야 한다.

## 6. 격리와 객체 lifecycle

### 6.1 초기 격리 모델

staging 환경이 없으므로 초기에는 UAT의 전용 CI database 아래 run별 transient schema를 사용한다.

```text
CI_TEST_DB.RUN_<id>_INPUT
CI_TEST_DB.RUN_<id>_BASELINE
CI_TEST_DB.RUN_<id>_CANDIDATE
```

회사 정책이 허용하면 run별 transient database가 더 강한 격리를 제공할 수 있지만 Pilot의 필수 조건은 아니다.

### 6.2 Lifecycle

```text
validate configuration
→ create run record
→ create run namespace
→ create source bindings/fixtures
→ deploy baseline/candidate
→ execute tests
→ collect metadata
→ publish results
→ cleanup
```

Snowflake DDL은 일반적인 transaction rollback만으로 정리할 수 없으므로 명시적 cleanup이 필요하다.

Cleanup 안전 규칙:

- run ID와 고정 prefix를 모두 만족하는 이름만 삭제
- account/database/schema allowlist 확인
- fully qualified identifier 사용
- resolved target를 로그에 남긴 뒤 실행
- failure에서도 `finally` cleanup 수행
- 별도 janitor가 TTL을 넘은 orphan만 정리
- PROD namespace는 cleanup 대상 allowlist에 포함하지 않음

## 7. 테스트와 비교 모델

Contract, fixture, expected result와 비교 정책을 준비할 때
[테스트 작성 가이드 초안](06-test-authoring-guide.md)을 사용한다.

### 7.1 공통 assertion contract

기본 assertion은 “위반 행을 반환하는 SQL”이다.

```text
0 rows     PASS
1+ rows    FAIL
SQL error  ERROR
미실행     NOT_RUN
```

### 7.2 지원할 비교 유형

| 유형 | 용도 |
|---|---|
| compile | DDL 생성과 dependency 유효성 |
| schema contract | 컬럼, 타입, 순서와 signature |
| no-rows assertion | 중복, NULL, 참조 무결성 등 |
| scalar expectation | count, sum, min/max와 threshold |
| exact multiset | fixture actual과 expected 비교 |
| keyed differential | business key별 baseline/candidate 비교 |
| aggregate differential | grain별 count와 control total |
| performance budget | duration, bytes scanned와 spill |
| security smoke | 승인된 role별 접근 결과 |

### 7.3 Exact result 규칙

- 결과 row order를 계약으로 간주하지 않는다.
- `EXCEPT`만으로 비교하지 않는다. duplicate multiplicity를 보존한다.
- 모든 비교 컬럼 또는 지정 key로 group하고 count 차이를 확인한다.
- decimal tolerance를 컬럼별로 선언한다.
- timestamp timezone과 precision을 정규화한다.
- `VARIANT`는 합의한 canonicalization 후 비교한다.
- NULL과 blank를 자동으로 동일시하지 않는다.

### 7.4 금융 업무 fixture

Pilot부터 다음 중 대상 로직에 해당하는 사례를 포함한다.

- as-of/effective date 경계
- 월말·분기말·연말과 business calendar
- timezone와 DST
- 통화별 scale과 rounding 순서
- 중복, 취소, 정정과 late-arriving event
- NULL, blank, zero와 음수
- 동률 timestamp의 deterministic tie-break
- source 간 충돌과 precedence
- 조인 증폭과 grain 보존

## 8. Differential test의 비용 절감

비교는 저비용 단계부터 진행한다.

```text
schema/signature
→ grain별 row count
→ business aggregate/control total
→ deterministic hash bucket
→ 차이가 있는 bucket만 detailed row diff
```

PR에서는 fixture가 기본이다. `live-filtered`의 범위는 변경 위험도와 query budget에 따라 확장한다.

전체 데이터에 대해 baseline과 candidate가 동일함을 증명하려면 두 구현을 계산하거나 결과를 보존해야 한다. 전체 coverage, 저장비용 0, 재계산비용 0을 동시에 달성할 수는 없다. 이 trade-off를 감추지 않고 위험 기반 Gate로 관리한다.

## 9. 저장소와 artifact

### 9.1 목표 구조

```text
objects/
  views/
  functions/
tests/
  cases/<object-id>/
  fixtures/
  expected/
  contracts/
tools/snowflake_tester/
config/
docs/
```

테스트 case는 대상 object와 명확히 연결한다. runner 자체는 business-specific rule을 포함하지 않는다.

### 9.2 Artifact identity

각 test run은 최소한 다음을 기록한다.

- repository commit SHA
- 대상 object와 DDL content hash
- runner version
- configuration hash
- baseline release identifier
- test case identifier와 version
- source mode와 contract version
- query ID

환경별 source binding 때문에 rendered DDL이 달라질 수 있으므로 core logic hash와 rendered DDL hash를 모두 기록한다.

## 10. 기존 DDL release와의 통합

초기 pipeline:

```text
Pull request
→ existing lint
→ tester validate/dry-run
→ fixture tests in UAT
→ advisory report
→ peer/data owner review
→ merge
→ existing DDL release process
```

안정화 후:

```text
Pull request
→ blocking fixture/contract tests
→ risk-based live-filtered tests
→ merge
→ existing release approval
→ existing DDL deployment
→ post-deploy read-only smoke
```

tester는 초기에는 PROD deployment command를 소유하지 않는다.

## 11. Terraform 프로젝트와의 계약

이 저장소는 필요한 인프라를 선언적으로 문서화하지만 직접 생성하지 않는다.

필요할 가능성이 높은 리소스:

- UAT CI test database 또는 managed schema
- test runner service role
- 전용 user-managed warehouse
- auto-suspend와 statement timeout
- Resource Monitor 또는 동등한 budget control
- UAT SOR read grant
- 승인된 PROD SOR read-only grant
- test result schema의 제한된 INSERT 권한
- Query History/관측 metadata 접근
- CI workload identity와 network policy

Terraform owner에게 제공할 interface 문서는 Phase 0에서 실제 naming과 module 구조를 확인한 뒤 작성한다.

## 12. 보안과 통제

### 12.1 권한

- 개발자의 UAT/PROD read 권한을 CI credential로 재사용하지 않는다.
- CI role은 UAT CI namespace 안에서만 create/drop할 수 있다.
- PROD role은 read-only이며 Grant, DDL, DML 권한이 없어야 한다.
- 기존 PROD deploy role과 test runner role을 분리한다.
- runner에서 `GRANT`, `REVOKE`, 사용자와 Role DDL을 금지한다.

### 12.2 데이터

- CI 로그에 actual row 전체를 출력하지 않는다.
- failure evidence는 count, aggregate, hash와 비민감 key를 기본으로 한다.
- 실제 key가 민감하면 deterministic test-local surrogate를 사용한다.
- query tag와 object comment에 고객정보를 넣지 않는다.
- snapshot은 명시적 승인과 TTL 없이는 만들지 않는다.

### 12.3 SQL 안전

- identifier와 environment name을 자유 문자열로 연결하지 않는다.
- configuration schema와 allowlist를 통과한 identifier만 렌더링한다.
- statement type을 분류해 환경별로 허용한다.
- cleanup target를 prefix만으로 신뢰하지 않고 database/schema allowlist까지 확인한다.

## 13. 관측성과 결과 모델

### 13.1 Run 상태

```text
PLANNED
→ PROVISIONING
→ RUNNING
→ PASSED | FAILED | ERROR | CANCELLED
→ CLEANED | CLEANUP_FAILED
```

### 13.2 Test 결과

권장 필드:

```text
run_id
test_id
object_id
test_type
source_mode
status
failure_category
failure_count
query_id
duration_ms
bytes_scanned
baseline_id
git_sha
ddl_hash
started_at
completed_at
```

PR에서는 JUnit과 JSON을 기본 산출물로 사용한다. 중앙 Snowflake result table과 장기 증적은 Pilot 안정화 후 도입한다.

### 13.3 Query tag

민감정보가 없는 구조화된 값을 사용한다.

```json
{
  "run_id": "ci-123",
  "test_id": "position-cancelled-trade",
  "git_sha": "abcdef1",
  "mode": "fixture"
}
```

## 14. Release와 rollback

- baseline은 직전 승인 release artifact에서 가져온다.
- expected result 변경은 business owner 검토 대상이다.
- candidate test 통과는 PROD 배포 승인이 아니라 기술 Gate다.
- 실제 release는 기존 DDL release 프로젝트의 승인·배포 흐름을 유지한다.
- breaking signature는 V1을 즉시 교체하지 않고 V2와 병행한다.
- rollback은 과거 worksheet를 찾는 작업이 아니라 직전 승인 artifact를 재배포하는 작업이다.
- `CREATE OR REPLACE`는 객체 단위 atomicity만 제공한다. 여러 객체 release 전체를 원자적이라고 가정하지 않는다.
- View에 Stream이 연결된 경우 replace가 Stream을 stale하게 만들 수 있으므로 dependency 검사가 필요하다.

## 15. Snowflake 기능의 역할

| 기능 | 사용 | 사용하지 않는 용도 |
|---|---|---|
| transient schema/table | multi-session CI 격리 | 보안 masking 대체 |
| zero-copy clone | 소유한 제한 snapshot의 예외적 재사용 | imported SOR fixture 주입 |
| query tag/history | 추적, 실행시간과 scan 관측 | 테스트 결과 저장소 대체 |
| Snowflake Scripting exception | 최종 CI 실패 신호 | 테스트 DSL 전체 |
| Task/finalizer | 향후 scheduled regression/janitor | 초기 동기 PR runner |
| DMF/Expectations | 운영중 DQ monitoring | TVF 업무 로직 unit test |

## 16. 공식 기술 근거

- [Imported database limitations](https://docs.snowflake.com/en/user-guide/data-share-consumers)
- [SQL UDF limitations](https://docs.snowflake.com/en/developer-guide/udf/sql/udf-sql-limitations)
- [SQL UDTFs](https://docs.snowflake.com/en/developer-guide/udf/sql/udf-sql-tabular-functions)
- [View name resolution and atomic replace](https://docs.snowflake.com/en/sql-reference/sql/create-view)
- [Cloning considerations](https://docs.snowflake.com/en/user-guide/object-clone)
- [Temporary and transient tables](https://docs.snowflake.com/en/user-guide/tables-temp-transient)
- [Transactions and READ COMMITTED isolation](https://docs.snowflake.com/en/sql-reference/transactions)
- [Set operators and duplicate elimination](https://docs.snowflake.com/en/sql-reference/operators-query)
- [Query History](https://docs.snowflake.com/en/sql-reference/functions/query_history)
- [Data metric functions](https://docs.snowflake.com/en/user-guide/data-quality-system-dmfs)
