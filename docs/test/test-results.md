# 운영 문서 정합성 검증기 테스트 결과

## 문서 정보

- 문서 목적: F-001의 단위 테스트와 사용자 시나리오 테스트 실행 결과를 기록한다.
- 문서 상태: 확정
- 관련 작업 묶음: [W-005](../work/w-005-operating-doc-validator-pilot.md)
- 관련 기능: [F-001](../development/operating-doc-validator-spec.md)
- 대상 변경 버전: 2026-09-23 작업 트리
- 실행 환경: macOS 로컬 작업 공간, Python 3.9.6, 외부 의존성 없음

## 실행 결과

| 테스트 결과 ID | 테스트 ID | 관련 개발 작업 | 실행 명령 | 실제 결과 | 상태 | 증거 위치 |
|---|---|---|---|---|---|---|
| TR-001 | TEST-001 | DEV-001, DEV-002 | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_operating_doc_validator -v` | 단위 테스트 4건이 통과했다. | 통과 | [`tests/test_operating_doc_validator.py`](../../tests/test_operating_doc_validator.py)와 2026-09-23 명령 출력 |
| TR-002 | TEST-003 | DEV-001, DEV-003 | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_operating_doc_validator_scenarios -v` | 정상·오류 저장소와 잘못된 루트의 CLI 시나리오 3건이 통과했다. | 통과 | [`tests/test_operating_doc_validator_scenarios.py`](../../tests/test_operating_doc_validator_scenarios.py)와 2026-09-23 명령 출력 |
| TR-003 | TEST-002 | DEV-001, DEV-003 | `PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_operating_docs.py .` | `docs/test/test-scenarios.md`의 `test-results.md` 링크 대상이 없어 종료 코드 1을 반환했다. | 실패 | [테스트 시나리오](test-scenarios.md)의 결과 문서 링크와 2026-09-23 명령 출력 |
| TR-004 | TEST-002 | DEV-001, DEV-003 | `PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_operating_docs.py .` | 필수 구조, 보호 폴더, Markdown 링크·앵커와 작업 인덱스 검사 4개가 모두 통과해 종료 코드 0을 반환했다. | 통과 | [`scripts/validate_operating_docs.py`](../../scripts/validate_operating_docs.py)와 2026-09-23 재검증 명령 출력 |

## 실패 처리

- 원인: 테스트 시나리오에서 결과 문서 위치를 먼저 연결했지만 실제 결과 문서가 아직 생성되지 않았다.
- 영향: 문서 링크 정합성 검사만 실패했으며 검증기 구현과 단위·오류 저장소 시나리오는 통과했다.
- 조치: 이 결과 문서를 생성해 링크 대상을 확보했다.
- 재검증 대상: TEST-002 실제 저장소 실행과 전체 Markdown 링크.
- 반복 판단: 같은 원인의 반복이 아니며 상태가 변경됐으므로 한 차례 재검증한다.
- 재검증 결과: TR-004 통과. 실패 원인이 해소됐으며 미검증 항목은 없다.
