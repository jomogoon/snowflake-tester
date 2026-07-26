# Implementation discovery — 한국어 참고본

> 이 문서는 한국어 참고본이다. 영어
> [Implementation Discovery](../implementation-discovery.md)가 기준 문서다.

> 상태: `NOT_STARTED`
>
> 이 문서는 `docs/03-implementation-plan.md`의 Phase 0에서 실제 회사 저장소를 조사하며 갱신한다. `TBD`를 확인된 사실로 해석하지 않는다.

## 1. 조사 정보

- 조사 일시: TBD
- 조사자: TBD
- 대상 branch/commit: TBD
- 조사 범위: TBD
- 제외 범위: TBD

## 2. Repository inventory

### DDL 위치와 유형

TBD

### 기존 template과 dependency 표현

TBD

### Build, lint와 test 도구

TBD

### 관련 파일 근거

TBD

## 3. 현재 DDL release flow

```text
TBD
```

### 실행 명령

TBD

### 승인과 배포 주체

TBD

## 4. CI 환경

- CI 플랫폼: TBD
- 실행 runtime: TBD
- package manager: TBD
- artifact 방식: TBD
- workload identity/authentication: TBD
- network 제약: TBD

## 5. Snowflake 환경

### Account와 environment 관계

TBD

### SOR 제공 방식

TBD

### UAT create/drop 허용 범위

TBD

### PROD read-only test 가능 범위

TBD

### Query/cost metadata 접근

TBD

### VS Code와 Snowflake 연결 TODO

- 승인된 VS Code extension 또는 client: TBD
- 승인된 인증 방식: TBD
- Account/Role/Warehouse context 선택 절차: TBD
- 안전한 read-only 연결 확인 절차: TBD
- PROD mutation이 불가능함을 확인하는 절차: TBD
- 승인된 제한 source 조사 query template: TBD
- 데이터 조사 row/scan/time 한도: TBD
- Query ID와 증적 수집 절차: TBD

### Sample row와 비식별화 정책 TODO

- 개발자가 실제 sample row를 확인할 수 있는지: TBD
- Sample value를 commit되는 fixture로 사용할 수 있는지: TBD
- 민감정보 분류와 사용 금지 field: TBD
- 필요한 masking, tokenization 또는 synthetic replacement: TBD
- 필요한 Data Owner/Security/Privacy 승인: TBD
- 로컬/export 데이터 보존과 삭제 규칙: TBD
- 제한되지 않은 raw row를 제외하는 승인된 증적 형식: TBD

## 6. Terraform interface facts

- Terraform repository/module: TBD
- Role/Grant 관리 방식: TBD
- Warehouse 관리 방식: TBD
- 변경 요청 owner/process: TBD
- 필요한 최소 변경 후보: TBD

## 7. Pilot 후보

### 후보 object

TBD

### 선정 근거

TBD

### Source dependency

TBD

### Output contract와 business grain

TBD

### 재현할 과거 결함

TBD

### Business/Data owner

TBD

## 8. 확인된 가정

| ID | 확인된 사실 | 근거 |
|---|---|---|
| TBD | TBD | 파일/명령/담당자 |

## 9. Open questions

| ID | 질문 | 필요한 결정 | Owner | Blocked phase |
|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD |

## 10. Phase 1 proposed changes

### 변경 파일

TBD

### 승인된 runtime/dependency

TBD

### Unit test와 검증 명령

TBD

### 제외 범위

TBD

## 11. Risks and blockers

| 위험/Blocker | 영향 | 대응 또는 필요한 결정 |
|---|---|---|
| TBD | TBD | TBD |

## 12. Phase 0 exit criteria

- [ ] Pilot DDL 재현 명령 확인
- [ ] Pilot source와 output contract 식별
- [ ] UAT CI namespace 합의
- [ ] PROD read와 UAT mutation 권한 경계 합의
- [ ] runtime과 dependency 정책 확인
- [ ] 과거 결함의 fixture 표현 가능
- [ ] Sample row와 fixture data 처리 정책 확인
- [ ] Terraform interface와 owner 확인
- [ ] Phase 1 파일·test 계획 승인

## 13. Approval

- Technical owner: TBD
- DDL release owner: TBD
- Terraform owner: TBD
- Data/Business owner: TBD
- Security/Privacy reviewer if required: TBD
- 승인일: TBD
