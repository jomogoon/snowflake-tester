# 아키텍처 의사결정 로그 — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Architecture Decision Log](../04-decision-log.md)가 기준 문서다.

## 1. 사용 방법

이 문서는 프로젝트의 핵심 결정을 추적한다.

상태:

- `Accepted`: 현재 설계 기준이며 변경에는 명시적 검토가 필요
- `Proposed`: 구현 전 담당자 승인이 필요
- `Superseded`: 새로운 결정으로 대체됨
- `Rejected`: 검토했으나 채택하지 않음

AI나 개발자가 기존 결정을 변경해야 한다고 판단하면 기존 내용을 조용히 수정하지 않고 새 decision ID를 추가한다.

## 2. Accepted decisions

### D-001 — 테스트와 DDL의 동일 저장소 관리

- 상태: `Accepted`
- 결정: 대상 View/TVF DDL, fixture, expected result와 test manifest를 같은 DDL 저장소와 commit에서 관리한다.
- 이유: DDL 버전과 통과한 테스트를 원자적으로 추적하고 두 저장소 간 변경 조정을 피한다.
- 결과: runner가 나중에 package로 분리되더라도 business test는 이 저장소에 남는다.

### D-002 — Runner의 초기 in-repository 구현

- 상태: `Accepted`
- 결정: 초기 runner를 `tools/snowflake_tester` 아래에 구현한다.
- 이유: Pilot 단계의 별도 package release와 compatibility overhead를 피한다.
- 결과: blocking Gate 전환 전에 runner 경로에 CODEOWNERS와 branch protection이 필요하다.

### D-003 — Terraform 책임 분리

- 상태: `Accepted`
- 결정: Role, Grant, Warehouse, Resource Monitor, Network Policy와 workload identity는 별도 Terraform 프로젝트가 관리한다.
- 이유: 기존 인프라 원본과 segregation of duties를 유지한다.
- 결과: runner는 인프라 DDL이나 `GRANT`를 실행하지 않고 필요한 변경을 interface 문서로 요청한다.

### D-004 — No-copy 기본 전략

- 상태: `Accepted`
- 결정: SOR 전체 복사 또는 일반적인 snapshot을 기본 테스트 경로로 사용하지 않는다.
- 이유: storage, compute, lifecycle과 보안 overhead를 최소화한다.
- 결과: 업무 테스트는 synthetic fixture, 실제 호환성은 metadata/live-filtered mode로 수행한다.

### D-005 — Synthetic fixture가 업무 정답

- 상태: `Accepted`
- 결정: 품질이 불확실한 UAT SOR 데이터를 expected result의 원본으로 사용하지 않는다.
- 이유: upstream data defect와 downstream logic defect를 분리해야 한다.
- 결과: fixture와 expected result는 business/data owner의 검토 대상이다.

### D-006 — Compile-time source binding

- 상태: `Accepted`
- 결정: 핵심 SQL의 물리 SOR 의존성을 logical source와 환경별 binding으로 분리한다.
- 이유: SQL UDTF의 relation runtime injection 제약 속에서 동일 로직을 fixture와 live source에 적용하기 위함이다.
- 결과: core logic hash와 rendered DDL hash를 별도로 추적한다.

### D-007 — UAT run-scoped namespace

- 상태: `Accepted`
- 결정: staging이 없는 초기 단계에서는 UAT의 전용 CI database 아래 run별 transient schema를 사용한다.
- 이유: staging 구축을 기다리지 않고 Pilot을 시작하되 공유 namespace 충돌을 피한다.
- 결과: strict naming, TTL janitor와 cleanup allowlist가 필수다.

### D-008 — Baseline/candidate 동일 statement 비교

- 상태: `Accepted`
- 결정: live differential은 baseline과 candidate를 하나의 SQL statement에서 비교한다.
- 이유: 순차 query 사이의 source 변경으로 인한 false diff를 줄인다.
- 결과: 두 구현은 동일 source adapter와 cohort를 사용해야 한다.

### D-009 — PROD는 read-only test input

- 상태: `Accepted`
- 결정: tester의 PROD 접근은 승인된 source의 read-only compatibility/differential 검사로 제한한다.
- 이유: 테스트 도구와 배포 도구의 책임 및 권한을 분리한다.
- 결과: PROD candidate DDL이 필요한 경우 별도 shadow 설계와 승인이 선행되어야 하며 runner가 임의로 생성하지 않는다.

### D-010 — Advisory에서 blocking으로 점진적 전환

- 상태: `Accepted`
- 결정: Pilot test는 advisory로 시작하고 repeatability, 비용과 false positive를 관찰한 뒤 blocking으로 승격한다.
- 이유: 불안정한 신규 Gate가 release를 방해하는 위험을 피한다.
- 결과: blocking 전환은 Phase 4 exit criteria와 독립 승인 대상이다.

### D-011 — Raw failure row 비저장

- 상태: `Accepted`
- 결정: 테스트 실패 원문 row는 기본적으로 CI 로그와 장기 evidence에 저장하지 않는다.
- 이유: 금융회사 데이터 보호와 국가 간 데이터 이동 위험을 줄인다.
- 결과: count, aggregate, hash, query ID와 제한된 비민감 진단을 사용한다.

### D-012 — Snapshot은 예외

- 상태: `Accepted`
- 결정: snapshot은 규제 재현성, provider 제약 또는 비용 분석으로 정당화된 최소 범위에만 사용한다.
- 이유: no-copy만으로 해결할 수 없는 경우는 존재하지만 snapshot을 일반화하면 원래 비용 문제로 돌아간다.
- 결과: owner, 범위, masking, TTL과 삭제 증적이 필요하다.

## 3. Rejected alternatives

### R-001 — UAT SOR를 unit test oracle로 사용

- 상태: `Rejected`
- 이유: 알려진 데이터 품질 문제 때문에 test 결과가 비결정적이며 결함 원인 분리가 불가능하다.

### R-002 — Imported SOR database clone

- 상태: `Rejected`
- 이유: imported/shared database는 consumer clone에 제약이 있고, clone된 qualified reference가 원본을 계속 가리킬 수 있다.

### R-003 — 로컬 데이터베이스로 Snowflake SQL 검증

- 상태: `Rejected`
- 이유: Snowflake UDTF, 타입, 함수, 권한과 optimizer semantics를 정확히 대체할 수 없다.
- 참고: runner 자체 unit test에는 fake session을 사용하지만 DDL acceptance test는 실제 Snowflake에서 수행한다.

### R-004 — 별도 runner repository부터 구축

- 상태: `Rejected` for Pilot
- 이유: 아직 사용자와 interface가 하나뿐이라 package release와 버전 조정 overhead가 가치보다 크다.

### R-005 — 테스트 도구가 Grant까지 관리

- 상태: `Rejected`
- 이유: Terraform 원본과 충돌하고 권한 분리 원칙을 위반한다.

## 4. Proposed decisions requiring discovery

### P-001 — Runner 언어와 runtime

- 상태: `Proposed`
- 현재 선호: 회사 표준에 맞는 Python thin CLI
- 확인 필요: 승인 Python 버전, connector, package registry, dependency 정책

### P-002 — Manifest와 templating

- 상태: `Proposed`
- 현재 선호: versioned YAML manifest와 기존 DDL template 방식 재사용
- 확인 필요: 현재 release project의 Jinja 또는 variable substitution 지원

### P-003 — CI execution identity

- 상태: `Proposed`
- 현재 선호: 사람 계정이 아닌 단기 workload identity/service role
- 확인 필요: 회사 표준 인증, AWS/CI integration과 network policy

### P-004 — Run 격리 단위

- 상태: `Proposed`
- 기본안: 전용 UAT database 아래 run별 transient schema
- 대안: 정책이 허용하면 run별 transient database
- 확인 필요: create 권한과 object quota

### P-005 — PROD live-filtered 실행 위치

- 상태: `Proposed`
- 선택지:
  - 같은 account의 승인된 CI namespace
  - PROD 내부 read-only shadow namespace
  - 별도 account로 제공되는 승인된 share
- 확인 필요: UAT/PROD account 구조와 보안 승인

### P-006 — 장기 evidence store

- 상태: `Proposed`
- 초기안: CI JUnit/JSON artifact
- 확장안: 보호된 Snowflake result schema 또는 기업 evidence store
- 확인 필요: 보존기간, 감사와 개인정보 정책

### P-007 — Staging 환경

- 상태: `Proposed`
- 결정 시점: Phase 5
- 판단 근거: Pilot coverage, PROD shadow 제약, release 위험도와 운영비용

## 5. 결정 변경 절차

1. 변경하려는 기존 decision과 관찰된 문제를 명시한다.
2. 대안, 비용, 보안과 migration 영향을 기록한다.
3. 새 decision ID를 `Proposed`로 추가한다.
4. 관련 architecture/plan 문서를 함께 갱신한다.
5. owner 승인 후 `Accepted`로 변경하고 기존 결정을 `Superseded`로 표시한다.
