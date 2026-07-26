# Position-As-Of 샘플

> 상태: **DRAFT / ILLUSTRATIVE**
>
> Snowflake 검증: **NOT_RUN**
>
> 영어 [README](README.md)가 기준 문서다.

이 synthetic 예제는 대상 DDL, logical source contract, input row, 독립적으로
작성한 expected row와 test manifest를 함께 관리하는 방법을 보여준다.

업무 규칙:

> 상태가 `CANCELLED`인 거래는 요청한 as-of date의 position에 기여하지
> 않는다.

이 예제에는 실제 고객 데이터나 SOR 데이터가 없다. `ACCOUNT_A`,
`ACCOUNT_B`, `SEC_A`, `SEC_B`는 synthetic identifier다.

## Fixture row의 목적

| Trade | 목적 |
|---|---|
| `1` | 결과에 남아야 하는 `ACCOUNT_A`/`SEC_A` active 거래 |
| `2` | 수량 `50.000000`이 제외되어야 하는 cancelled 거래 |
| `3` | Grouping 격리를 증명하는 관련 없는 active account/instrument |

## Expected 계산

- `ACCOUNT_A`/`SEC_A`: `100.000000`; cancelled `50.000000`은 제외한다.
- `ACCOUNT_B`/`SEC_B`: `20.000000`.
- Output grain: account + instrument + 고정 as-of date.
- Row order는 무시하고 duplicate multiplicity는 보존한다. 이 fixture는 정확한
  `NUMBER(20,6)` 값을 사용하므로 quantity tolerance를 0으로 명시한다.

Governance metadata는 의도적으로 미확정이다. Requirement reference는
`SAMPLE-ONLY`, Business/Data Owner는 `TODO`다. 실제 Pilot을 선택하고 owner
검토를 받은 뒤에만 교체한다.

## 파일

- `ddl/position_as_of.sql`: logical source/target placeholder를 사용하는 설명용
  SQL TVF
- `contracts/trades.json`: logical source contract
- `cases/cancelled_trade_is_excluded/test.json`: 임시 manifest
- `cases/cancelled_trade_is_excluded/input/trades.csv`: input 세 행
- `cases/cancelled_trade_is_excluded/expected/result.csv`: expected 두 행

JSON 인코딩과 case-local 디렉터리 구조는 아키텍처 결정이 아니다. 이
오프라인 샘플에 YAML dependency를 추가하지 않기 위한 선택이며 Phase
0/Phase 1에서 실제 DDL 프로젝트와 조정해야 한다.

Expected 파일은 명시된 업무 규칙에서 직접 작성했다. 테스트를 통과시키기
위해 현재 TVF 결과에서 다시 생성하면 안 된다.

## 연결 TODO

`docs/implementation-discovery.md`의 다음 회사별 항목을 확인하기 전에는 이
DDL을 실행하지 않는다.

- 승인된 VS Code client/extension과 인증
- UAT Role, Warehouse, database와 schema
- Logical-source rendering 방식
- 허용된 create/drop namespace
- Query tag, statement timeout과 evidence 수집
- PROD mutation 불가 확인
