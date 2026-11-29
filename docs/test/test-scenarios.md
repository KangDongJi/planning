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
| TEST-005 | 단위·측정 실행 | W-022 | Python 3.9 이상, `claude`·`codex`·`agy` CLI | `python3 -m unittest tests.test_measure_doc_load` 실행 후 `python3 scripts/measure_doc_load.py . --out <임시 경로>` 실행 | 파서가 세 도구의 파일·토큰·답변을 추출하고 미완료 실행을 표시한다. 측정 대상 도구는 작업 트리를 바꾸지 않는다. | 통과 · TR-031 |
| TEST-006 | 시나리오·측정 실행 | W-023 | W-023 작업 트리 | `python3 -m unittest discover -s tests` 실행 후 `python3 scripts/measure_doc_load.py . --out <임시 경로> --cases A-simple,E-qa` 실행 | 호출명 표 누락·중복이 검사에서 실패한다. A 사례는 역할 문서를 열지 않고 답하며, 완료한 실행의 첫 줄이 `[호출명]` 형식이다. | 통과 · TR-032 |
| TEST-007 | 시나리오·측정 실행 | W-024 | 역할 스킬 설치 전후 작업 트리 | `python3 -m unittest discover -s tests` 실행 후 설치 전후에 `python3 scripts/measure_doc_load.py . --out <임시 경로> --cases F-dev-brief,G-test-brief,H-pm-delegate` 실행 | 에이전트 정의가 존재하는 역할 스킬 하나만 가리키고 짧은지 검사한다. 배정문을 받은 팀장은 역할 문서를 열지 않는다. PM 위임 결과의 첫 줄이 실제 수행 역할을 표시한다. | 통과 · TR-033 |
| TEST-008 | 이동 대조·측정 실행 | W-025 | 분리 전 `role-structure.md`(`a980ed2`)와 분리 후 작업 트리 | 분리 전 문서의 비어 있지 않은 줄이 분리 후 역할 문서·참조 문서 2개에 링크 대상을 제외하고 모두 있는지 대조한 뒤, `python3 scripts/measure_doc_load.py . --out <임시 경로> --cases A-simple,B-doc-edit,C-assign,D-cross-check,E-qa,H-pm-delegate` 실행 | 빠진 줄과 새로 생긴 문장이 없다. 링크 검사가 통과한다. PM 쪽 사례의 역할 문서 읽기 분량이 줄어든다. | 통과 · TR-034 |
| TEST-009 | 측정 실행 | W-026 | 간소 경로 추가 후 작업 트리 | `python3 scripts/measure_doc_load.py . --out <임시 경로> --cases A-simple,B-doc-edit,C-assign,E-qa` 실행 | 간소 경로 대상(A·B)은 다른 기준 문서를 열지 않는다. 대상이 아닌 배정(C)은 기존처럼 필요한 양식을 연다. | 통과 · TR-035 |
| TEST-010 | 단위·채점 실행 | W-029 | 저장된 측정 로그 7개 실행 폴더 | `python3 -m unittest tests.test_measure_doc_load` 실행 후 `python3 scripts/grade_replies.py <실행 폴더…>` 실행 | 채점기가 바꿔 쓴 표현을 인정하고 미완료 실행을 제외한다. 경량화(W-023~W-026) 전후로 같은 사례의 점수가 떨어지지 않는다. | 통과 · TR-036 |
| TEST-011 | 측정·채점 실행 | W-030 | W-026~W-030 반영 작업 트리 | `python3 scripts/measure_doc_load.py . --out <임시 경로>` 전 사례 실행 후 `python3 scripts/grade_replies.py <results.json>` 실행 | 기준선 대비 문서 읽기와 입력 토큰이 줄고, 채점 점수가 떨어지지 않으며, 첫 줄 형식을 지킨다. 교차 검증 사례(D)는 상세 문서 대신 확인 목록을 먼저 읽는다. | 통과 · TR-037 |
| TEST-012 | 이동 대조·측정·채점 | W-031 | 분리 전 `SKILL.md`(`8c6a415`)와 분리 후 작업 트리 | 분리 전 줄을 분리 후 `SKILL.md`·`assignment.md`·`routing-plan.md`와 대조하고, `python3 scripts/measure_doc_load.py . --out <임시 경로> --cases C-assign,D-cross-check,F-dev-brief,G-test-brief,H-pm-delegate`와 채점을 실행 | 빠진 줄이 없고 배정 묶음 검사가 통과한다. 라우팅 스킬 본문을 읽는 분량이 줄고 채점 점수가 유지된다. | 통과 · TR-038 |
| TEST-013 | 단위 테스트 | W-032 | Python 3.9 이상 | `python3 -m unittest tests.test_measure_doc_load` 실행 | 위임 표시 문구(완료형)와 계획 문구를 구분한다. Claude `Agent`, Codex `codex exec`·`collab_tool_call`, Antigravity `invoke_subagent`를 위임으로 인식하고 `define_subagent`는 제외한다. | 통과 · TR-039 |

실행 결과와 증거는 [테스트 결과](test-results.md)에 기록한다.
