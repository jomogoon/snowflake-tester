# Snowflake DDL testing — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어 문서인
> [`README.md`](../../README.md)가 기준 문서다.

이 저장소는 Snowflake View와 SQL TVF(UDTF)를 Git에서 관리하고, 운영 배포 전에 결정적으로 검증하기 위한 DDL 프로젝트다.

현재 문서는 구현 전 아키텍처 기준선이다. 실제 회사 저장소에 적용할 때는 기존 DDL 배포 방식, CI 도구, Snowflake 계정 구조와 명명 규칙을 먼저 조사하고 그 결과를 반영해야 한다.

## 핵심 방향

- 데이터 처리는 계속 Snowflake에서 수행한다.
- 대량 SOR 데이터 복사는 기본 전략으로 사용하지 않는다.
- 업무 로직의 정답은 작은 synthetic fixture로 검증한다.
- 실제 SOR는 contract 검사와 read-only differential 검사에 사용한다.
- 테스트 대상 DDL과 업무 테스트는 같은 저장소와 같은 commit에서 관리한다.
- 기존 Terraform 프로젝트가 Role, Grant, Warehouse 등 인프라 권한의 원본이다.
- 테스트 러너는 Grant나 운영 객체를 변경하지 않는다.
- 초기에는 UAT의 격리된 실행 namespace를 staging 대용으로 사용한다.
- Pilot이 안정화되기 전까지 테스트 결과는 advisory로 운영한다.

## 문서

1. [현재 상황과 문제 정의](01-context-and-problem.md)
2. [목표 아키텍처](02-target-architecture.md)
3. [단계별 구현 계획](03-implementation-plan.md)
4. [아키텍처 의사결정 로그](04-decision-log.md)
5. [Cline + Opus 구현 인수인계](05-ai-implementation-handoff.md)
6. [테스트 작성 가이드 초안](06-test-authoring-guide.md)
7. [Phase 0 조사 기록](implementation-discovery.md)
8. [AI 작업 규칙](AGENTS.md)
9. [Cline 프로젝트 규칙](clinerules-00-project.md)

## 제안 저장소 구조

아래 구조는 목표안이다. 실제 DDL 프로젝트를 조사한 뒤 기존 관례를 최대한 보존하면서 적용한다.

```text
snowflake-tester/
├── objects/
│   ├── views/
│   └── functions/
├── tests/
│   ├── cases/
│   ├── fixtures/
│   ├── expected/
│   └── contracts/
├── examples/
├── tools/
│   └── snowflake_tester/
├── config/
├── docs/
├── AGENTS.md
└── README.md
```

## 로컬 샘플 스켈레톤

외부 dependency가 없는 설명용 runner 스켈레톤과 synthetic case 한 건이
포함되어 있다.

- [Runner 스켈레톤](../../tools/snowflake_tester/README.ko.md)
- [Position-as-of 샘플](../../examples/position_as_of/README.ko.md)

승인된 Python runtime으로 오프라인 단위 테스트를 실행한다.

```bash
PYTHONPATH=tools/snowflake_tester/src \
python3 -m unittest discover -s tools/snowflake_tester/tests -v
```

이 샘플은 최종 runtime, manifest 또는 디렉터리 구조를 결정하지 않는다.
Snowflake에 연결하지 않으며, 회사별 연결과 권한 TODO를 완료할 때까지
Snowflake 검증은 `NOT_RUN`이다.

## 사람이 작업을 시작할 때

1. `docs/01-context-and-problem.md`의 가정과 미확정 사항을 검토한다.
2. `docs/03-implementation-plan.md`의 Phase 0만 먼저 수행한다.
3. 복잡한 TVF 한 개와 재현 가능한 과거 결함 한 개를 Pilot으로 선정한다.
4. 필요한 Snowflake 권한은 DDL 저장소에서 만들지 않고 Terraform 변경 요청으로 분리한다.
5. [테스트 작성 가이드 초안](06-test-authoring-guide.md)에 따라 Pilot 입력과
   oracle을 준비한다.

## Cline으로 작업을 시작할 때

VS Code에서 이 저장소를 열고 Cline의 Plan 모드 또는 `/deep-planning`을 사용한다. 첫 프롬프트는 [Cline + Opus 구현 인수인계](05-ai-implementation-handoff.md)의 “첫 번째 Cline 작업”을 그대로 사용한다.

구현을 시작하기 전에 Cline이 `AGENTS.md`와 모든 핵심 문서를 읽었는지 확인한다.
