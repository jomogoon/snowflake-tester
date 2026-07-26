# 현재 상황과 문제 정의 — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Context and Problem Definition](../01-context-and-problem.md)이 기준 문서다.

## 1. 문서 목적

이 문서는 Snowflake DDL 프로젝트에 테스트 기능을 추가하려는 배경, 해결해야 할 문제, 목표와 제약을 정의한다. 구현 방식은 [목표 아키텍처](02-target-architecture.md), 실행 순서는 [단계별 구현 계획](03-implementation-plan.md)에 기술한다.

## 2. 현재 확인된 상황

### 2.1 데이터 처리 방식

- Snowflake는 AWS 환경에서 운영된다.
- 각 SOR(Source of Record) 팀이 데이터를 생성한 뒤 View 형태로 downstream에 제공한다.
- 이 프로젝트의 downstream 사용자는 여러 SOR View를 조합하고 조인해 필요한 데이터 제품을 만든다.
- 비교적 단순한 로직은 View로 구현한다.
- 데이터 규모가 크거나 업무 로직이 복잡한 경우 SQL TVF/UDTF를 사용한다.
- 데이터 처리를 외부 애플리케이션으로 가져와 저장하는 구조가 아니라, Snowflake 객체가 조회 시점에 로직을 실행하는 구조다.

### 2.2 환경과 접근

- 개발자는 UAT와 PROD 데이터를 모두 읽을 수 있다.
- 별도의 staging 또는 pre-production 환경은 아직 없다.
- UAT의 SOR 데이터는 업무 로직의 정답으로 신뢰하기 어려울 정도로 품질이 낮을 수 있다.
- 운영 데이터 전체 또는 대량 부분집합을 테스트 환경으로 복사하는 것은 비용과 운영 overhead 때문에 피하고자 한다.

개발자의 현재 read 권한은 자동화 계정의 권한 설계 근거가 아니다. CI와 배포 자동화는 사람 계정이 아닌 별도 service role을 사용하고 최소 권한을 적용해야 한다.

### 2.3 코드와 인프라 관리

- 이 저장소는 Snowflake View와 TVF의 DDL을 관리하는 Git 프로젝트로 간주한다.
- 별도의 Terraform 프로젝트가 Role, Grant 등 Snowflake 인프라와 권한을 관리한다.
- 기존 DDL release 절차가 있으며 테스트 기능은 그 절차를 대체하지 않고 앞단의 품질 Gate로 통합한다.

## 3. 문제 정의

현재 View와 TVF는 Snowflake에서 직접 생성되고 실행된다. 그 결과 다음 문제가 발생한다.

### 3.1 변경 전 기능 검증 부재

- View 또는 TVF를 변경해도 PROD 배포 전에 예상 결과를 자동 검증할 방법이 없다.
- 버그를 수정해도 해당 결함이 재현되고 수정되었는지 결정적으로 증명하기 어렵다.
- 개발 중인 로직의 피드백 주기가 길고 수동 query 결과에 의존한다.

### 3.2 물리 SOR 의존성

- 로직이 `PROD_DB.SCHEMA.OBJECT` 같은 물리 객체명에 직접 결합되어 있으면 테스트 입력으로 바꾸기 어렵다.
- SQL UDF/UDTF는 테이블명을 일반 함수 인자처럼 동적으로 주입하는 방식에 제약이 있다.
- SOR가 shared/imported database로 제공될 경우 consumer가 이를 clone해 테스트 fixture로 바꾸는 방식은 사용할 수 없다.

### 3.3 재현할 수 없는 입력

- live SOR 데이터는 계속 변한다.
- 이전 버전과 후보 버전을 서로 다른 query로 실행하면 입력 변경 때문에 거짓 차이가 발생할 수 있다.
- 품질이 낮은 UAT SOR를 expected result로 사용하면 upstream 결함과 downstream 로직 결함을 구분할 수 없다.

### 3.4 릴리즈 증적과 통제 부족

- 특정 commit의 DDL이 어떤 입력과 테스트를 통과했는지 일관되게 남기기 어렵다.
- 업무 로직 변경, expected result 변경, 권한 변경의 승인 책임이 분리되어 있지 않을 수 있다.
- 실행시간, scan 양과 비용 회귀를 변경 Gate에 포함하기 어렵다.

## 4. 근본 원인

문제는 “Snowflake 안의 SQL은 테스트할 수 없다”가 아니다. 근본 원인은 다음 경계가 없는 것이다.

1. Git에 저장된 재현 가능한 DDL artifact
2. SOR 물리 객체를 테스트 입력으로 교체하는 source binding
3. 알고 있는 정답을 가진 deterministic fixture
4. baseline과 candidate를 격리해 실행하는 namespace
5. 결과 판정, 비용 측정과 감사 증적을 만드는 CI Gate

## 5. 목표

### 5.1 기능 목표

- View와 TVF를 PROD 배포 전에 실제 Snowflake에서 생성하고 호출한다.
- synthetic fixture로 업무 규칙과 과거 버그를 결정적으로 검증한다.
- SOR schema와 핵심 데이터 contract 위반을 별도로 탐지한다.
- 복사 없이 실제 SOR의 제한된 cohort에서 baseline과 candidate를 비교한다.
- schema, exact multiset, scalar assertion, differential aggregate와 성능 테스트를 지원한다.
- CI가 이해할 수 있는 non-zero exit code, JUnit 또는 JSON 결과를 제공한다.
- 모든 임시 객체를 성공과 실패 시 안전하게 정리한다.

### 5.2 엔터프라이즈 목표

- 대상 DDL과 업무 테스트를 동일 commit에서 추적한다.
- Terraform이 관리하는 권한 경계를 침범하지 않는다.
- 사람 계정 대신 최소 권한 service role을 사용한다.
- 민감정보가 CI 로그, query tag와 실패 결과에 노출되지 않게 한다.
- 테스트 실행시간과 Snowflake 비용을 측정하고 상한을 적용할 수 있게 한다.
- 작은 Pilot에서 시작해 안정성이 확인된 테스트만 blocking Gate로 승격한다.

## 6. 초기 비목표

다음은 초기 Pilot의 범위가 아니다.

- 기존 DDL release 도구의 전면 교체
- Terraform 프로젝트를 이 저장소로 통합
- staging account 또는 전체 pre-production 플랫폼 구축
- PROD SOR 전체 복제
- 로컬 SQL 엔진으로 Snowflake semantics를 모사
- 전사 데이터 품질 플랫폼 구축
- 전체 lineage 자동 분석
- Dashboard와 self-service UI
- 모든 기존 View와 TVF의 일괄 전환
- 자동 PROD 배포 또는 자동 업무 rollback

## 7. 핵심 요구사항

### 7.1 필수 요구사항

- 같은 입력과 같은 DDL commit은 같은 판정을 내야 한다.
- row order에 의존하지 않아야 한다.
- duplicate 개수 차이를 탐지해야 한다.
- `NUMBER` precision, timestamp, timezone, NULL과 `VARIANT` 비교 규칙을 명시할 수 있어야 한다.
- PROD write 없이 실제 SOR compatibility를 확인할 수 있어야 한다.
- 허용된 CI namespace 밖의 객체를 생성하거나 삭제하지 않아야 한다.
- Snowflake 연결이 없어도 runner의 핵심 orchestration과 비교 계획을 단위 테스트할 수 있어야 한다.
- 테스트별 query ID, duration과 query tag를 수집할 수 있어야 한다.
- source 데이터 품질 실패와 로직 실패를 구분해야 한다.

### 7.2 바람직한 요구사항

- 변경된 객체와 영향받는 downstream 테스트만 선택 실행
- 병렬 테스트
- configurable query budget와 timeout
- baseline release artifact 자동 선택
- contract version과 requirement/control ID 연결
- 제한된 live cohort를 위한 deterministic key selection

## 8. 주요 사용자와 책임

| 역할 | 책임 |
|---|---|
| DDL 개발자 | DDL, fixture와 테스트 case 작성 |
| Peer reviewer | 구현과 테스트 충분성 검토 |
| Data/Business owner | expected result와 의도된 차이 승인 |
| DDL release owner | 기존 배포 절차와 테스트 Gate 통합 |
| Terraform owner | CI role, Grant, Warehouse와 Resource Monitor 제공 |
| Security/Privacy | PROD read, 실패 증적과 데이터 처리 통제 승인 |
| SOR owner | source contract, 변경 통지와 가능하면 UAT interface 제공 |

## 9. 현재 가정

아래는 설계를 진행하기 위한 가정이며 Phase 0에서 검증해야 한다.

- 주요 TVF는 SQL UDTF다.
- DDL은 파일로 저장되어 CI 또는 release 도구가 실행할 수 있다.
- UAT에 테스트 전용 database 또는 schema를 만들 수 있다.
- PROD 접근은 read-only differential 검사로 제한할 수 있다.
- Python 기반 thin runner를 회사 표준 runtime과 dependency 정책에 맞게 사용할 수 있다.
- 별도 Terraform 변경을 통해 CI service role과 전용 warehouse를 제공받을 수 있다.

## 10. 미확정 사항

다음 항목을 확인하기 전에는 관련 구현 결정을 확정하지 않는다.

1. UAT와 PROD가 같은 Snowflake account인지 별도 account인지
2. SOR가 imported share, 같은 account의 secure view 또는 다른 방식인지
3. 현재 DDL 파일 구조와 배포 도구
4. CI 플랫폼과 실행 runtime
5. Snowflake 인증 방식과 회사가 허용하는 workload identity 방식
6. Python 버전, package repository와 승인된 dependency
7. UAT에서 CI가 생성할 수 있는 객체 범위
8. PROD에서 candidate DDL을 생성할 수 있는 제한된 shadow namespace 존재 여부
9. Terraform 프로젝트와 변경 요청 interface
10. Query History와 Account Usage에 대한 CI 또는 관측 역할의 접근
11. 기존 naming, tagging, masking, managed access 정책
12. 테스트 증적의 보존기간과 규제 요구사항

## 11. 성공의 정의

Pilot 성공은 기능 수가 아니라 다음 결과로 판단한다.

- 과거의 실제 결함을 fixture test가 탐지한다.
- 같은 commit을 반복 실행했을 때 판정이 안정적이다.
- UAT SOR 품질과 무관하게 업무 로직 테스트가 동작한다.
- PROD 데이터를 복사하지 않고 제한된 compatibility 검사가 가능하다.
- 테스트 비용과 실행시간이 합의된 budget 안에 있다.
- 실패 원인이 개발자에게 명확하다.
- orphan CI 객체가 남지 않는다.
- DDL release와 Terraform의 기존 책임이 유지된다.
