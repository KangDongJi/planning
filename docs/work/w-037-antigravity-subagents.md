# W-037 Antigravity 하위 에이전트 정의와 위임 확인

## 범위와 승인

- 대상: 공통, `/Users/kang/projects/planning` 브랜치 `w-035-slim-operating-docs`, 확인일 2026-11-29
- 승인 근거: 남은 약점 5번(Antigravity 제약)에 대한 사용자의 “1부터 진행하고 2,4,5 도 같이 진행” 지시
- 허용: Antigravity 작업 공간 플러그인 추가, 측정 스크립트 보완, 저장소 복사본에서의 실행 / 제외: 명령을 자동 허용하는 hook 등 보안 설정, 권한 검사를 끄는 옵션
- 수행·검토: PM 팀장(Claude Code) 직접 수행·자체 검토

## 변경

| 위치 | 내용 |
|---|---|
| `.agents/plugins/planning-roles/` | Antigravity 작업 공간 플러그인이다. `agents/dev-lead.md`·`test-lead.md`를 `subagent: true`, `tools: [read_file]`로 정의했다. 본문은 역할 스킬을 가리키는 한 줄이다. Antigravity 내장 `migrate-agent-settings` 문서의 Claude Code 하위 에이전트 변환 형식을 따랐다. |
| [위임 절차](../../.agents/skills/route-project-work/references/assignment.md#역할-에이전트에-맡기기) | 도구별 전달 방법을 실제 확인한 경로로 고쳤다. Codex는 `spawn_agent`, Antigravity는 플러그인 하위 에이전트이고, 계획 모드에서는 실행하지 않는다. |
| [배정 묶음 검사](../../scripts/validate_role_bundle.py) | `.agents/plugins/*/agents/*.md`도 역할 스킬 하나만 가리키는 얇은 정의인지 검사한다. 테스트를 보강했다. |
| [측정 스크립트](../../scripts/measure_doc_load.py) | ① Antigravity 대화 기록의 `subagents` 폴더로 실제 위임 감지 ② `--copy`(저장소 복사본에서 실행) ③ `--agy-mode` ④ `--repeat` |
| AGENTS.md, README | Antigravity 에이전트 정의 위치를 추가했다. |

## 작업 장부

| 구분 | 내용 | 근거 위치 |
|---|---|---|
| 사실 | 저장소 복사본에서 `agy -p --mode auto --sandbox`로 H 사례를 실행하자, Antigravity가 `dev-lead` 하위 에이전트를 실제로 띄웠다(`subagentDescriptor.typeName: dev-lead`). 하위 대화는 `gemini-4-neon-high` 모델로 역할 스킬을 읽고 검토했다. 복사본의 파일은 바뀌지 않았다. | `~/.gemini/antigravity-cli/brain/3fde4ded…/.system_generated/subagents/170247f0….json` |
| 사실 | `stream-json` 출력에는 하위 에이전트 호출 단계가 나오지 않았다. Codex(W-032)와 같은 측정 사각지대다. | 측정 로그 |
| 사실 | W-024~W-032에서 Antigravity가 H 사례에서 검토하지 않은 원인은 측정에 쓴 계획 모드(`--mode plan`)였다. 이 모드는 실행하지 않고 계획만 세운다. | W-029·W-031 기록 |
| 결정 | 명령 권한 요청에서 멈추는 문제(D·E 사례)를 풀려면 `.agents/hooks.json`에서 읽기 전용 명령을 자동 허용해야 한다. 이는 프로젝트 보안 설정이라 이번 범위에서 제외하고 사용자 결정으로 남긴다. | Antigravity 내장 `agy-customizations/docs/hooks.md` |
| 미해결 | 반복 측정(W-038)은 저장소 복사본과 Antigravity 실행 모드로 진행한다. 이전 측정(계획 모드)과는 Antigravity 수치를 직접 비교할 수 없다. | |

## 진행

| 단계 | 담당 | 상태 | 다음 행동 | 차단 사유 |
|---|---|---|---|---|
| 하위 에이전트 정의·위임 확인 | PM 팀장 | 완료 | - | - |
| 위임 감지·복사본 실행 | PM 팀장 | 완료 | - | - |
| 읽기 전용 명령 자동 허용 hook | 사용자 | 보류 | 보안 설정이라 사용자 결정 | 권한 설정 변경 |

## 상태와 확인

- 문서 상태: 확정
- 작업 상태: 완료
- 확인: 실제 위임 1회(복사본 실행), 테스트·검증기·배정 묶음 검사 통과
- 미검증: 테스트 팀장 하위 에이전트 실행, 실행 모드에서의 반복 안정성(W-038)
- 다음 행동: PM 팀장, W-038 반복 측정 결과 분석
