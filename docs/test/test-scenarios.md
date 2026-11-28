# 운영 문서 정합성 검증기 테스트 시나리오

## 문서 정보

- 문서 목적: F-001의 단위 테스트와 사용자 시나리오 테스트 기준을 정의한다.
- 문서 상태: 확정
- 관련 작업 묶음: [W-005](../work/w-005-operating-doc-validator-pilot.md), [W-021](../work/w-021-skill-link-hardening.md)
- 관련 기능: [F-001](../development/operating-doc-validator-spec.md)
- 대상 버전: 2026-09-23 작업 트리

## 테스트 시나리오

| 테스트 ID | 테스트 유형 | 관련 개발 작업 | 사전 조건 | 절차 | 기대 결과 | 실행 상태 |
|---|---|---|---|---|---|---|
| TEST-001 | 단위 테스트 | DEV-001, DEV-002 | Python 3.9 이상 | `python3 -m unittest tests.test_operating_doc_validator` 실행 | 개별 검사 함수의 정상·누락·중복·깨진 링크 사례가 모두 통과한다. | 통과 · TR-001 |
| TEST-002 | 사용자 시나리오 테스트 | DEV-001, DEV-003 | 현재 저장소의 작업 트리 | `python3 scripts/validate_operating_docs.py .` 실행 | 모든 검사 항목이 통과하고 종료 코드 0을 반환한다. | 통과 · TR-004 |
| TEST-003 | 사용자 시나리오 테스트 | DEV-001, DEV-003 | 임시 정상·오류 저장소와 존재하지 않는 루트 | `python3 -m unittest tests.test_operating_doc_validator_scenarios` 실행 | 정상 저장소는 0, 오류 저장소는 원인과 1, 잘못된 루트는 2를 반환한다. | 통과 · TR-002 |
| TEST-004 | 사용자 시나리오 테스트 | DEV-005 | 정상 링크 저장소, `.agents/skills`가 링크인 저장소, 링크 없음·실제 폴더·절대 경로·잘못된 대상·끊어진 링크 저장소 | `python3 -m unittest tests.test_operating_doc_validator_scenarios` 실행 | 앞의 두 저장소는 0을, 나머지 다섯은 각각의 원인 메시지와 1을 반환한다. | 통과 · TR-030 |

실행 결과와 증거는 [테스트 결과](test-results.md)에 기록한다.
