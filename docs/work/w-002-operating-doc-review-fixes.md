# W-002 전체 문서 검토 권장 사항 반영

- 대상: 공통 운영 구조
- 상태: 완료
- 확인일: 2026-09-23
- 요청·승인: 전체 문서 검토 결과에 대해 사용자가 권장안 반영을 요청했다.
- 기준: 이 저장소의 `AGENTS.md`, 2026-09-23 작업 트리와 직전 운영 구조 검토 결과

## 반영 범위

- README의 공통 구조 복사 범위와 현재 저장소 이력의 경계를 분리한다.
- README에 누적된 과거 갱신 기록을 별도 이력 문서로 이동한다.
- 작업 묶음·기능·개발 작업·테스트·결과 ID의 역할과 형식을 구분한다.
- 라우팅 출력, 역할 흐름, 인계와 완료 게이트에 작업 묶음을 연결한다.
- 릴리스 준비 이후 위키 반영과 대상 버전 변경 시 재검토 조건을 명시한다.
- 기획서 완료 기준과 저장소의 문서 파일 정리를 현재 운영 규칙에 맞춘다.

## 결과 위치

- 복사·이력 경계: [README](../../README.md), [공통 구조 이력](../history/common-structure-history.md)
- ID·문서 관리 기준: [문서 규칙](../planning/documentation-rules.md)
- 역할·완료 기준: [역할 구조](../planning/role-structure.md)
- 실행·인계 기준: [실행 플레이북](../development/execution-playbook-design.md)
- 작업 라우팅: [라우팅 스킬](../../.agents/skills/route-project-work/SKILL.md)
- 기획서 완료 기준: [기획서 템플릿](../planning/product-planning-template.md), [현재 기획서 초안](../product-planning.md)

## 검토·검증

- Markdown 문서 18개의 상대 링크를 검사했고 깨진 링크가 없었다.
- `git diff --check`를 통과했다.
- `skill-creator`의 `quick_validate.py`로 `route-project-work`와 함께 영향을 받은 `verify-user-flow` 구조를 확인했고 둘 다 통과했다.
- 역할·문서 규칙·플레이북·라우팅 출력에서 작업 묶음 ID와 위키 재검토 조건이 연결되는지 자체 검토했다. 별도·독립 검토는 수행하지 않았다.
- 재검증에서 작업 인덱스의 프로젝트·기능·담당 분리와 QA 출력의 테스트 결과 ID·대상 버전·환경·실제 결과·증거 위치 누락을 발견해 보완한 뒤 같은 검사를 다시 수행했다.
- 제품 코드와 실제 QA 실행은 이 문서 작업의 대상이 아니다.
- 미해결 사항: 없음.
