# Snowflake Tester 로컬 스켈레톤

> 상태: **DRAFT / ILLUSTRATIVE**
>
> 이 코드는 승인된 회사 runtime이나 완성된 Phase 1 runner가 아니다. 영어
> [README](README.md)가 기준 문서다.

이 외부 dependency 없는 스켈레톤은 Snowflake 연결을 추가하기 전에 다음
경계를 보여준다.

- 보수적인 uppercase Snowflake identifier 검증과 quoting
- Duplicate를 보존하고 NULL-safe한 exact-multiset assertion SQL 생성
- In-memory recording 구현을 가진 session protocol

다음은 의도적으로 포함하지 않았다.

- Snowflake connector와 인증
- Manifest parsing과 DDL template rendering
- Fixture upload, object 생성과 cleanup
- PROD/UAT account, Role, Warehouse, database 또는 schema 이름
- 생성된 SQL이 Snowflake에서 검증됐다는 주장

## 오프라인 단위 테스트

회사에서는 승인된 Python runtime을 사용한다. 이 초안은 Python version을
고정하지 않는다.

```bash
PYTHONPATH=tools/snowflake_tester/src \
python3 -m unittest discover -s tools/snowflake_tester/tests -v
```

이 테스트는 runner 코드만 검증한다. Snowflake 실행은
`docs/implementation-discovery.md`의 연결과 read/write 경계를 확인할 때까지
`NOT_RUN`이다.

## 다음 구현 경계

Phase 0에서 runtime과 dependency를 승인한 다음:

1. 현재 package 구조가 기존 DDL 저장소에 맞는지 결정한다.
2. Manifest와 DDL template 방식을 결정한다.
3. `validate`와 `plan` 명령을 추가한다.
4. 실행은 `SnowflakeSession` 뒤에 격리한다.
5. 승인된 UAT 범위에만 실제 connector를 추가한다.

이 package에 운영 mutation이나 Grant 관리를 추가하지 않는다.
