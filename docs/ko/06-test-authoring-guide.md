# 테스트 작성 가이드

> 상태: **DRAFT**
>
> 이 문서는 한국어 참고본이다. 영어
> [Test Authoring Guide](../06-test-authoring-guide.md)가 기준 문서다.
>
> 회사별 VS Code와 Snowflake 연결, 인증 및 확인 절차는 의도적으로 TODO로
> 남겨 두었다. 회사에서 승인된 실제 설정을 직접 확인한 뒤에만 작성한다.

## 1. 목적

이 가이드는 Snowflake View 또는 SQL TVF를 테스트하기 위해 개발자가 무엇을
준비해야 하는지, 어떤 oracle을 선택해야 하는지, 테스트 자산을 어떻게
검토해야 하는지를 설명한다.

현재 문서는 설계 초안이다. Manifest 문법, fixture 인코딩, 명령과 환경명은
Phase 0 조사와 Phase 1 구현에서 기존 DDL 프로젝트 관례를 확인할 때까지
확정하지 않는다.

## 2. 테스트 한 건에 필요한 입력

완전한 업무 로직 테스트에는 일반적으로 다음이 필요하다.

1. **테스트 대상**
   - View 또는 TVF 식별자
   - DDL 경로
   - 해당하는 경우 TVF 인자
   - Output 컬럼, Snowflake 타입과 business grain
2. **테스트 입력 모드**
   - `fixture`, `metadata`, `live-filtered` 또는 승인된 `snapshot`
   - 테스트 목적에 그 모드가 적합한 이유
3. **Logical source contract**
   - 변환에서 사용하는 source 이름
   - 컬럼과 Snowflake 타입
   - 업무 key 또는 grain
   - NULL, 단위, 통화와 timezone 의미
4. **입력 데이터 정의**
   - 관련 logical source별 작고 결정적인 데이터
   - Fixture가 아닌 모드에서는 제한되고 재현 가능한 selection rule
5. **실행 context**
   - 고정된 as-of date
   - 고정 timezone과 관련 session parameter
   - 명시적인 TVF 인자
6. **Oracle**
   - Expected rows, invariant, scalar, contract 또는 허용 차이
7. **비교 정책**
   - Key, 중복 의미, tolerance와 canonicalization
8. **Governance metadata**
   - Requirement 또는 control ID
   - Business owner
   - Severity와 변경 사유

모든 테스트에 전체 expected-result 파일이 필요한 것은 아니다.

| 테스트 유형 | 필요한 oracle | 전체 expected rows |
|---|---|---:|
| Compile | DDL 생성 성공 | 불필요 |
| Schema contract | 예상 컬럼, 타입과 signature | 불필요 |
| Exact business example | 예상 output rows | 필요 |
| No-rows invariant | 위반 행을 반환하는 query | 불필요 |
| Scalar expectation | 예상 count, sum 또는 threshold | 불필요 |
| Differential | Baseline, candidate, cohort, 허용 차이 | 불필요 |
| Performance | Workload 정의와 budget | 불필요 |

## 3. 적절한 Oracle 선택

### 3.1 Exact multiset

다음 경우 전체 expected rows를 사용한다.

- 입력이 작다.
- 업무 규칙에 명확하고 결정적인 답이 있다.
- 중복 개수가 의미 있다.
- 과거 결함을 작은 예제로 재현할 수 있다.

대표 사례:

- 취소된 거래 제외
- 최신 유효 레코드 선택
- 고정된 날짜 기준 rate 선택
- 집계 후 반올림과 집계 전 반올림의 차이

Expected rows는 순서 없는 multiset으로 비교한다. Row order는 계약이 아니지만
duplicate 개수는 계약에 포함된다.

### 3.2 No-rows invariant

“이 조건을 위반하는 결과가 하나도 없어야 한다”로 표현되는 규칙에 사용한다.

예:

- Output business key에 NULL이 없어야 한다.
- Account/instrument/date grain이 한 번보다 많이 나타나면 안 된다.
- Output date가 요청한 as-of date보다 늦으면 안 된다.
- Reference에 match되지 않은 행이 변환 결과에 남으면 안 된다.

Assertion SQL이 0행을 반환하면 PASS다.

### 3.3 Scalar expectation

Control total만 중요한 경우 사용한다.

예:

- Output row count는 3이다.
- 총 quantity는 250이다.
- Market-value 차이가 승인된 tolerance 이내다.

Decimal tolerance를 명시한다. 금융 decimal 값을 암시적인 floating-point
규칙으로 비교하지 않는다.

### 3.4 Differential expectation

실제 SOR 호환성 검사에는 differential을 사용한다. 모든 운영 expected row를
사람이 작성하지 않는다.

직전 승인 DDL과 candidate DDL을 동일한 logical input과 deterministic
cohort로 비교하고 다음을 기록한다.

- Schema 변경
- 업무 grain별 row-count 변경
- Control-total 변경
- Keyed difference
- 명시적으로 승인된 차이

Differential test는 의도하지 않은 변경을 찾지만 baseline 업무 규칙이
올바르다는 것을 증명하지는 않는다. 독립적으로 작성된 fixture test를
유지해야 한다.

`live-filtered` differential test에는 다음도 선언한다.

- 고정 business-date 범위와 stable key hash bucket 같은 결정적이고 제한된
  cohort
- Join되는 모든 source에서 cohort의 referential closure를 유지하는 방법
- 승인된 baseline version과 candidate version
- 동일한 statement snapshot에서 두 구현을 읽는 하나의 Snowflake statement
- 측정할 keyed/aggregate difference와 승인된 delta
- Read-only/no-persistence 규칙과 보존 가능한 evidence
- Warehouse, statement timeout, scan과 result-row budget
- Query tag, query ID와 비용/증적 수집 요건

승인된 read-only 접근으로 일관되고 referentially closed된 cohort를 만들 수
없다면 실제 SOR를 복사하지 말고 테스트가 안전하게 실패해야 한다.

## 4. 테스트 작성 절차

### Step 1 — 하나의 업무 규칙 작성

참 또는 거짓으로 판정할 수 있는 한 문장을 작성한다.

좋은 예:

> 상태가 `CANCELLED`인 거래는 취소일 기준 position에 기여하지 않는다.

너무 넓은 예:

> Position 계산이 올바르게 동작해야 한다.

가능하면 requirement, defect, ticket 또는 control ID를 기록한다.

### Step 2 — Output grain 정의

Row를 작성하기 전에 기대하는 uniqueness grain을 정의한다.

예:

```text
account_id + instrument_id + as_of_date + currency당 output 한 행
```

다음도 정의한다.

- 각 key를 소유하는 source
- 중복이 유효할 수 있는지
- Source row가 output에서 제외될 수 있는지
- 충돌하는 source row의 우선순위

### Step 3 — Logical source 식별

이 규칙에 필요한 source contract만 나열한다.

```yaml
sources:
  - logical_name: trades
    contract: tests/contracts/trades.yml
  - logical_name: instruments
    contract: tests/contracts/instruments.yml
```

변환은 logical source에 binding되어야 한다. Fixture test가 hard-coded PROD
database 이름을 요구해서는 안 된다.

### Step 4 — Source contract 정의

개념적 초안:

```yaml
version: 1
logical_name: trades
owner: TBD
grain:
  - trade_id

columns:
  - name: trade_id
    type: NUMBER(38,0)
    nullable: false
  - name: account_id
    type: VARCHAR
    nullable: false
  - name: instrument_id
    type: VARCHAR
    nullable: false
  - name: trade_date
    type: DATE
    nullable: false
  - name: quantity
    type: NUMBER(20,6)
    nullable: false
  - name: status
    type: VARCHAR
    nullable: false
```

SQL 타입으로 표현할 수 없는 업무 의미도 포함한다.

- Key와 grain
- 단위와 통화
- Effective timestamp 또는 date
- Timezone
- Late-arrival와 correction 처리
- NULL과 blank의 의미

### Step 5 — 가장 작은 fixture 설계

올바른 동작과 잘못된 동작을 구분하는 데 필요한 행만 포함한다.

취소 규칙이라면 다음과 같은 fixture가 유용하다.

- 남아야 하는 active 거래 한 건
- 제외되어야 하는 cancelled 거래 한 건
- 격리를 증명하는 관련 없는 account 한 건

Unit fixture에 운영과 비슷한 volume을 넣지 않는다. Volume이 중요하면 별도의
performance 또는 live-filtered test를 추가한다.

개념적 `trades.csv`:

```csv
trade_id,account_id,instrument_id,trade_date,quantity,status
1,A001,IBM,2026-06-29,100.000000,ACTIVE
2,A001,IBM,2026-06-30,50.000000,CANCELLED
3,A002,MSFT,2026-06-30,20.000000,ACTIVE
```

CSV NULL 인코딩은 아직 결정되지 않았다. Phase 1 manifest와 loader가
명시적 규칙을 정의하기 전에는 빈 필드를 NULL로 해석하지 않는다.

### Step 6 — Expected result를 독립적으로 작성

개념적 `result.csv`:

```csv
account_id,instrument_id,as_of_date,quantity
A001,IBM,2026-06-30,100.000000
A002,MSFT,2026-06-30,20.000000
```

규칙:

- 현재 TVF 결과가 아니라 업무 규칙에서 expected rows를 계산한다.
- 사람이 검토할 수 있는 계산으로 유지한다.
- 복잡한 금융 계산은 comment 또는 별도 설명을 추가한다.
- 의미 있는 expected-result 변경은 Business/Data Owner가 검토한다.
- Candidate를 통과시키기 위해 expected data를 덮어쓰지 않는다.

현재 운영 output은 시나리오 발견에 도움이 될 수 있지만 expected result의
권위 있는 원본이 아니다.

### Step 7 — 호출과 비교 방식 선언

개념적 초안:

```yaml
version: 1

object:
  id: position_as_of
  type: table_function
  ddl: objects/functions/position_as_of.sql

invoke:
  arguments:
    as_of_date: "2026-06-30"

context:
  timezone: UTC

inputs:
  trades:
    file: input/trades.csv
    contract: tests/contracts/trades.yml

expect:
  type: exact_multiset
  file: expected/result.csv
  keys:
    - account_id
    - instrument_id
    - as_of_date
  tolerances:
    quantity: "0.000001"
```

이 문법은 설명용이며 구현된 동작으로 간주하면 안 된다.

### Step 8 — Negative와 boundary case 추가

같은 규칙에 대해 다음 항목을 별도 case로 검토한다.

- 빈 입력
- NULL key 또는 value
- 중복 event
- As-of date 직전, 당일과 직후
- Business date 이후 도착한 correction
- 동일 timestamp의 tie-break
- Decimal 경계와 rounding
- 서로 충돌하는 SOR 값

모든 시나리오를 큰 fixture 하나에 넣지 않는다. 작은 테스트가 더 명확한
실패를 제공한다.

### Step 9 — 로컬 검증

Runner가 구현되기 전까지 이 단계는 문서상 TODO다.

Phase 1 이후 TODO:

- 승인된 manifest validation 명령 작성
- Dry-run/plan 명령 작성
- Fixture와 expected-file lint 규칙 작성
- 생성 SQL을 실행 없이 검토하는 방법 작성

### Step 10 — Snowflake 실행

회사 연결 설정과 Phase 2 runner가 준비되기 전까지 이 단계는 문서상 TODO다.

회사 환경 조사 후 TODO:

- 승인된 VS Code Snowflake extension 또는 연결 방식 작성
- 인증정보를 Git에 저장하지 않는 승인된 인증 방식 작성
- UAT Role, Warehouse, database와 schema 선택 규칙 작성
- 안전한 read-only 연결 확인 절차 작성
- Session이 PROD를 변경할 수 없음을 증명하는 절차 작성
- 제한된 source 조사 query template과 scan 한도 작성
- Query ID와 test output 수집 방법 작성

## 5. Draft 디렉터리 구조

```text
tests/
├── contracts/
│   ├── trades.yml
│   └── instruments.yml
└── cases/
    └── position_as_of/
        └── cancelled_trade_is_excluded/
            ├── test.yml
            ├── input/
            │   ├── trades.csv
            │   └── instruments.csv
            ├── expected/
            │   └── result.csv
            └── README.md
```

Case README에는 다음을 설명한다.

- 업무 규칙
- 각 fixture row가 필요한 이유
- Expected 계산
- Requirement, defect 또는 control 참조
- Business owner

이 case-local 구조와 저장소 개요의 중앙 `tests/fixtures` 및
`tests/expected` 구조는 대안 관계다. Phase 0에서 기존 DDL 프로젝트 관례를
확인하고 Phase 1에서 테스트 자산을 만들기 전에 한 가지 구조를 선택한다.
두 구조에 중복 사본을 유지하지 않는다.

## 6. 비교 규칙

### NULL과 blank

- 업무 contract에서 달리 정하지 않는 한 NULL과 blank는 다르다.
- CSV serialization은 모호하지 않은 NULL 표현을 정의해야 한다.
- Expected-result 검토에 NULL 동작을 포함한다.

### Decimal

- 금융 값에는 Snowflake decimal 타입을 사용한다.
- Scale과 비교 tolerance를 선언한다.
- 경계값에서 rounding 순서를 테스트한다.
- Binary floating point로 조용히 변환하지 않는다.

### Date와 timestamp

- 테스트에서 as-of 값을 고정한다.
- Timezone과 timestamp precision을 선언한다.
- 결정적 core logic에서 `CURRENT_DATE`, `CURRENT_TIMESTAMP`를 피한다.
- 명시적인 경계 case를 추가한다.

### Duplicate

- Exact 비교에서 duplicate multiplicity를 보존한다.
- `EXCEPT`에만 의존하지 않는다.
- 기대 업무 grain과 duplicate 정책을 선언한다.

### Row order

- Ordering이 명시적 공개 contract가 아니라면 결과를 unordered로 취급한다.
- Ordering이 필요하면 deterministic tie-break 컬럼을 명시한다.

### Semi-structured value

- `VARIANT`, array와 object 비교 전에 canonicalization을 정의한다.
- Text JSON의 property order에 의미가 있다고 가정하지 않는다.

## 7. 실제 SOR 데이터 확인

실제 데이터 확인은 다음을 발견하는 데 유용하다.

- 실제 값 분포
- NULL과 duplicate 패턴
- Date 범위
- Skew와 join multiplicity
- Requirement에 없는 edge case
- 제안 predicate의 선택성

그러나 PROD output을 expected oracle로 만들지는 않는다.

### 회사 환경 TODO

승인된 회사 VS Code와 Snowflake 설정으로 연결한 상태에서만 다음을 작성한다.

- TODO-CONNECTION-001: 승인된 VS Code extension 또는 client 기록
- TODO-CONNECTION-002: 인증과 credential 처리 규칙 기록
- TODO-CONNECTION-003: 실제 식별자나 secret을 commit하지 않고 account, Role,
  Warehouse와 context 선택 규칙 기록
- TODO-CONNECTION-004: 안전한 read-only 확인 절차 정의
- TODO-CONNECTION-005: UAT와 PROD account 분리 여부 확인
- TODO-CONNECTION-006: 각 SOR View 제공 방식 확인
- TODO-QUERY-001: 승인된 제한 metadata/profile query template 정의
- TODO-QUERY-002: 데이터 조사 row와 byte-scan 한도 정의
- TODO-QUERY-003: Query ID와 비용 증적 보존 방법 정의
- TODO-DATA-001: 실제 sample row를 fixture로 옮길 수 있는지, 어떤
  비식별화와 승인이 필요한지 확인

확인 결과는 `docs/implementation-discovery.md`에 기록한다. Credential, 실제
고객 식별자 또는 제한되지 않은 query 결과를 저장소에 붙여 넣지 않는다.

## 8. 검토와 승인

| 자산 | 작성자 | 필수 검토자 |
|---|---|---|
| DDL | DDL 개발자 | Peer reviewer |
| Source contract | DDL 개발자/SOR steward | SOR 또는 Data Owner |
| Synthetic fixture | DDL 개발자 | Peer reviewer |
| Expected rows/control totals | DDL 개발자 | Business/Data Owner |
| Tolerance 또는 allowed delta | DDL 개발자 | Business/Data Owner |
| Runner/framework | Platform/release owner | Framework CODEOWNER |

Expected-result 변경은 구현 변경과 별도로 주의 깊게 검토한다. Candidate와
expected result가 함께 변경됐다는 사실만으로 candidate가 옳다고 볼 수 없다.

## 9. 금지 패턴

- 현재 구현 결과에서 expected rows를 생성하고 독립 검토 없이 commit
- 품질이 낮은 UAT SOR 데이터를 unit-test oracle로 사용
- Fixture 준비를 위해 PROD table 전체 복사
- 실제 고객 식별자를 fixture에 저장
- 재현할 수 없는 random sample 사용
- 현재 날짜, 현재 timezone, 현재 Role 또는 우연한 row order에 의존
- Exact data를 `EXCEPT`만으로 비교
- 넓은 tolerance 안에 업무 차이를 숨김
- 관련 없는 규칙을 큰 fixture 하나에 결합
- Pipeline을 통과시키기 위한 expected result 변경

## 10. 작성자 체크리스트

- [ ] 테스트 하나가 업무 규칙 하나를 설명한다.
- [ ] Output grain과 key가 명시적이다.
- [ ] 모든 logical source에 contract가 있다.
- [ ] Fixture row가 최소이며 각각 이유가 있다.
- [ ] As-of date와 session context가 고정됐다.
- [ ] Oracle 유형이 테스트 목적에 맞다.
- [ ] Expected result를 독립적으로 계산했다.
- [ ] Duplicate, NULL, decimal, date와 timezone 의미가 명시적이다.
- [ ] 민감정보나 실제 고객 데이터를 commit하지 않는다.
- [ ] 비교가 우연한 row order에 의존하지 않는다.
- [ ] 필요한 Business/Data Owner 검토가 식별됐다.
- [ ] 연결이 필요한 검증은 실제 실행 전까지 `NOT_RUN`으로 표시한다.

## 11. Draft 완료 조건

다음을 만족하면 이 가이드를 `DRAFT`에서 승인 버전으로 전환할 수 있다.

- Phase 0에서 저장소와 DDL 관례를 확인
- 회사가 승인한 VS Code/Snowflake 설정 문서화
- Phase 1에서 manifest와 fixture 인코딩 구현
- Pilot case 한 건을 UAT에서 성공적으로 실행
- Business/Data Owner가 expected-result workflow 검토
- Security가 실제 SOR 조사와 evidence 처리를 승인

## 12. 저장소 설명용 샘플

[Position-as-of 샘플](../../examples/position_as_of/README.ko.md)에는 synthetic
`fixture` case 한 건이 있고,
[로컬 runner 스켈레톤](../../tools/snowflake_tester/README.ko.md)에는 오프라인
단위 테스트가 있다.

이들은 승인된 manifest, runtime 또는 layout 결정이 아닌 예제다. Snowflake
실행은 `NOT_RUN`이다.
