# W-004 작업 추적 필드와 릴리스·위키 인계 정합화

- 대상: 공통 운영 구조
- 상태: 완료
- 확인일: 2026-09-23
- 요청·승인: 전체 운영 구조 검토에서 제시한 1번 작업 추적 정보와 2번 릴리스·위키 인계 보완을 사용자가 요청했다.
- 기준: 이 저장소의 `AGENTS.md`, 2026-09-23 작업 트리, W-003 이후 운영 구조

## 반영 범위

- 제품 방향·기술 계획·코드 변경·릴리스 준비 스킬에 작업 묶음 ID를 유지하는 입력·출력 계약을 추가한다.
- 기능·개발 작업·테스트 결과 ID를 해당 단계의 실제 범위에 맞게 연결한다.
- 역할별 상세 프롬프트와 실행 플레이북의 출력 계약을 같은 추적 기준으로 맞춘다.
- 릴리스 준비 결과에서 위키 반영 필요 후보와 대상 문서·기준 버전·근거·담당을 PM 팀장에게 인계한다.
- 최종 위키 반영 판단과 문서 갱신 책임은 기존대로 PM 팀장과 관련 분야 팀장에게 유지한다.

## 결과 위치

- 역할별 입력·출력 계약: [역할 구조](../planning/role-structure.md)
- 단계별 출력·위키 인계: [실행 플레이북](../development/execution-playbook-design.md)
- 제품 방향 검토: [review-product-direction](../../.agents/skills/review-product-direction/SKILL.md)
- 기술 계획 검토: [review-engineering-plan](../../.agents/skills/review-engineering-plan/SKILL.md)
- 코드 변경 검토: [review-code-change](../../.agents/skills/review-code-change/SKILL.md)
- 릴리스 준비 검토: [prepare-release](../../.agents/skills/prepare-release/SKILL.md)
- 현재 지식 탐색: [위키 인덱스](../wiki/index.md)

## 검토·검증

- 네 개 변경 스킬을 포함한 프로젝트 스킬 7개의 구조를 `skill-creator`의 `quick_validate.py`로 확인했고 모두 통과했다.
- 역할 문서·플레이북·스킬의 작업 묶음 ID와 위키 인계 필드가 일치하는지 자체 검토했고 누락된 계약이 없었다.
- Markdown 문서 21개의 상대 링크를 검사했고 깨진 링크가 없었다.
- `git diff --check`를 통과했다.
- 제품 코드와 실제 QA 실행은 이 문서 작업의 대상이 아니다.
- 별도·독립 검토는 수행하지 않았다.
