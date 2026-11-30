# 프로젝트 운영 기본 구조

새 프로젝트 또는 아이디어를 이미 이관받은 프로젝트에 역할 운영 체계를 적용하기 위한 기본 파일 묶음이다.

- 준비일: 2026-09-14
- 배치 위치: `~/projects/planning`
- 원본 출처: 장바구니 인큐베이션 워크스페이스의 공통 문서·플레이북·스킬
- 포함 범위: 직책 기반 책임, 호출명 관리, 승인 유지, 리뷰·수정 인계, 대상 기준 식별, 읽기·실행 구분
- 포함 범위 보완: 병렬 배정·통합 조건, 검토 독립성, 의견 충돌 처리, 작업 기록·재개 절차
- 포함하지 않은 범위: 개별 아이디어·제품 코드·과거 승인 및 테스트 통과 기록, 병렬 실행이나 외부 변경의 포괄 승인

## 구성

```text
AGENTS.md
CLAUDE.md                       # @AGENTS.md
.claude/skills                   # 상대 링크 → ../.agents/skills
.claude/agents/                  # Claude Code 역할 에이전트 정의(역할 스킬을 가리킴)
.agents/plugins/planning-roles/   # Antigravity 역할 하위 에이전트 정의(역할 스킬을 가리킴)
scripts/validate_role_bundle.py  # 플레이북 스킬 목록·배정 양식·CLI 진입점 검사
scripts/check_role_reply.py      # 역할 에이전트 회신 JSON(회신 스키마·완료 기준) 검사
scripts/measure_doc_load.py      # 세 CLI의 문서 로드·위임·형식 측정
scripts/grade_replies.py         # 키워드 판정(빠른 1차 확인)
scripts/judge_replies.py         # 다른 CLI가 판정 기준표로 채점
README.md
.agents/skills/                 # 공통 스킬 8개, 개발·테스트 역할 스킬 2개와 참조 파일
docs/
  product-planning.md           # 새 프로젝트용 미작성 초안
  planning/
    role-structure.md
    documentation-rules.md
    product-planning-template.md
  development/
    execution-playbook-design.md
  wiki/
    index.md                    # 현재 저장소의 유효 지식 탐색 인덱스
  work/
    index.md                     # 현재 저장소의 작업 묶음 목록
  history/
    common-structure-history.md  # 현재 저장소의 공통 구조 변경 이력
```

## 새 프로젝트에서 사용

1. 새 프로젝트 루트에 `AGENTS.md`, `.agents/skills/`, `docs/planning/`의 3개 공통 문서와 `docs/development/execution-playbook-design.md`를 복사한다. 숨김 폴더 `.agents`(스킬·`plugins/planning-roles/` 역할 하위 에이전트), `CLAUDE.md`, `.claude/skills` 상대 링크, `.claude/agents/` 역할 에이전트 정의, `scripts/validate_role_bundle.py`·`scripts/validate_operating_docs.py`·`scripts/check_role_reply.py`도 포함한다. 측정·채점 도구(`measure_doc_load.py`, `grade_replies.py`, `judge_replies.py`)와 `docs/work/`·`docs/test/`·`docs/history/`의 기록은 이 저장소의 개발용이므로 복사하지 않는다. 링크가 없으면 새 프로젝트 루트에서 만든다.

   ```bash
   mkdir -p .claude && ln -s ../.agents/skills .claude/skills
   ```

   `.claude/skills`가 이미 실제 폴더이면 지우지 않는다. 복사 도구가 링크를 폴더로 바꾼 사본인지, 프로젝트 전용 스킬이 들어 있는지 먼저 확인한다. 전용 스킬은 `.agents/skills/`로 옮긴 뒤 폴더를 링크로 바꾼다.
2. `docs/planning/product-planning-template.md`를 `docs/product-planning.md`로 복사하고 실제 프로젝트의 목표·범위·요구사항·완료 기준으로 채운다. 이 초안은 승인된 제품 기획서가 아니다.
3. `docs/wiki/index.md`는 새 프로젝트의 현재 기준 문서를 연결하는 빈 탐색 인덱스로 초기화하고, `docs/work/index.md`는 빈 작업 목록으로 초기화한다. `docs/history/common-structure-history.md`에는 원본 위치·버전 또는 확인일·적용 범위만 새 프로젝트의 최초 기록으로 남긴다. 이 저장소의 위키 링크, `W-` 항목, 승인·작업·검증 이력은 복사하지 않는다.
4. 이관된 자료가 있으면 필요한 기획·조사·설계·검증 근거를 연결하고, 과거 사실과 현재 승인 범위를 구분한다.
5. `AGENTS.md`의 승인 규칙을 확인하고 프로젝트별 기술·실행·테스트 제약을 필요한 만큼 추가한다.
6. 새 프로젝트에서 역할 호출, 기준 문서 참조, 스킬 발견과 대표 요청 처리 방식을 확인한다.
7. 준비가 끝나면 승인된 범위의 실제 작업을 시작한다.

이미 이관된 프로젝트에는 기존 `AGENTS.md`·기획서·동일 이름 스킬을 덮어쓰지 않는다. 비교 후 공통 규칙과 누락 항목만 통합하며 `docs/product-planning.md`는 기존 기획서를 유지한다. 현재 저장소의 위키·작업·이력은 프로젝트별로 관리한다. 새 프로젝트는 자체 기준 문서와 현재 인계를 사용한다. 이력 조회는 경위 확인이나 버전 비교를 요청한 범위에 한한다.

호출명을 바꾸려면 `AGENTS.md`의 호출명 표만 변경한다. 책임·절차는 직책명으로 유지한다. 사용자 전역 도구·플러그인·스킬은 이 묶음에 포함되지 않으므로 대상 환경에서 가용성을 확인한다.

### 역할 문서와 스킬을 함께 적용할 때

- [ ] 기존 역할 문서의 프로젝트 전용 설정을 프로젝트 운영 지침에 보존하고 공통 책임·승인·완료 기준과 대조한다.
- [ ] 역할 문서의 배정 안내, 배정 스킬과 공통 배정 조건·모델 전환 자료, 승인된 문서 반영 스킬, PM·기획·리서치·디자인·개발·테스트 양식, 실행 플레이북의 선택 안내를 함께 반영한다.
- [ ] Codex와 Antigravity CLI의 `AGENTS.md`·`.agents/skills/`를 확인한다. Claude Code에는 `@AGENTS.md`를 가져오는 `CLAUDE.md`와 `../.agents/skills`를 가리키는 `.claude/skills` 상대 링크를 제공한다. 기존 개별 설정은 보존한다. 링크는 반드시 상대 경로로 만들고, Claude Code 개인 설정 `.claude/settings.local.json`은 `.gitignore`에 넣는다. 각 스킬의 `agents/openai.yaml`은 Codex 전용 선택 메타데이터라 다른 도구에는 영향이 없다. Windows는 심볼릭 링크 지원이 환경마다 달라 검증 대상에서 제외한다. [Claude Code 지침 가져오기](https://code.claude.com/docs/en/memory) · [Antigravity의 프로젝트 검색 경로](https://antigravity.google/docs/customization-discovery/)
- [ ] 프로젝트 루트에서 `python3 scripts/validate_role_bundle.py .`를 실행하고 기존 역할을 하나 지정해 해당 양식으로 배정되는지 확인한다. 결과와 남은 적용 범위를 프로젝트의 공통 구조 이력에 기록한다.

## 시작 요청 예시

> PM 팀장, 공통 역할 문서와 스킬에서 빠지거나 충돌하는 운영 지침을 찾아줘. 현재 기준으로 다음 작업을 정리해줘.

## 협업·모델 선택·진행 현황 적용

- [역할 구조](.agents/skills/route-project-work/references/collaboration.md#협업모델-선택대시보드-통합-운영)에 따라 에이전트 협업, 작업별 모델 선택, 대시보드를 같은 작업 묶음·업무 ID로 연결한다.
- 협업·작업별 모델 선택은 지원되는 기존 멀티 에이전트 도구로 적용한다. PM 팀장이 문서 기준으로 모델·추론 강도를 선택하고, [도구 적용 절차](.agents/skills/route-project-work/references/collaboration.md#멀티-에이전트-도구-적용-절차)에 따라 배정·상태 확인·결과 통합을 수행한다. 이 흐름은 별도 자동 선택 프로그램 없이 사용할 수 있다.
- 전체 이력 상속과 다른 모델 지정의 지원 조건을 배정 전에 확인한다. 부모 설정을 유지하는 상속 방식에서 다른 모델이 필요하면 별도 작업 지시로 기준·승인·자료를 전달한다.
- [교차 검증](.agents/skills/route-project-work/references/review-and-verification.md#분야-간-교차-검증과-검토-도구-선택)은 호출 에이전트가 Codex·Claude·Gemini 등 어느 도구인지와 관계없이 적용한다. 각 분야 팀장의 필요 요청을 PM 팀장이 확인해 모델·방법을 결정하고 지시한다. 호출 에이전트 자신과 작성자를 제외하고 기존 수행자·신규 생성 또는 호출 가능한 수행자를 후보로 확인한다. 다른 수행 경로를 사용할 수 없으면 같은 도구의 별도 에이전트 생성 경로를 확인한다. 기존 승인 안에서 검토 문맥 분리와 실제 모델 적용을 확인하고 필수 검증의 미충족 항목은 보류한다.
- [실행 플레이북](docs/development/execution-playbook-design.md#협업모델-선택현황-연결)으로 배정·피드백·검수·기록을 이어가고, 작업·위키 인덱스를 현황과 근거의 진입점으로 활용한다.
- 이 묶음은 운영 지침을 제공한다. 메시지 전송 도구, 자동 모델 배정 설정, 실시간 수집 프로그램과 대시보드 화면은 대상 환경에서 지원·구현 여부를 확인한다. 복사는 별도 채팅 생성·전송·에이전트 실행·설정 변경·설치·개발을 승인하지 않는다.
- 실행 구현이 승인되면 작은 작업 하나로 협업·모델 배정부터 상태 수집·화면 표시까지 연결한다. 사용자 개입 시간·전체 완료 시간·사용량·재작업 횟수로 효과를 확인한다.

## 로컬 정합성 검사

Python 3 표준 라이브러리만 사용하는 [운영 문서 정합성 검증기](scripts/validate_operating_docs.py)로 필수 문서·스킬과 플레이북 목록, 역할 양식과 CLI 진입점, Markdown 링크·앵커, 작업 인덱스와 `docs/planning/` 보호 범위를 확인한다.

```bash
python3 scripts/validate_operating_docs.py .
```

모든 검사가 통과하면 종료 코드 0, 정합성 오류가 있으면 1, 지정한 루트가 없으면 2를 반환한다. 검증기는 파일을 수정하지 않는다. 요구사항과 적용 범위는 [검증기 스펙](docs/development/operating-doc-validator-spec.md)에서 확인한다.

## 유지 관리

### v1 운영 방침

2026-11-30에 개선 작업을 멈추고 이 구조를 **v1**으로 고정했다. 기준은 [W-041](docs/work/w-041-freeze-v1.md)을 반영한 `main`이다. 그때까지의 측정과 판단 근거는 [W-022~W-040](docs/work/index.md)에 있다.

- 수정은 실제 프로젝트에서 드러난 문제, 도구 정책 변경(스킬·에이전트 경로, CLI 옵션), 승인·보안 규칙의 결함이 있을 때만 한다. 합성 사례만으로 하는 경량화·재구성은 하지 않는다.
- 측정·채점 도구는 구조를 크게 바꾼 뒤 회귀를 확인할 때만 쓴다. 판단·탐색이 많은 사례(C·D·E·H)는 실행마다 12~24% 흔들리므로 3회 이상 반복한 평균으로 비교한다([W-038](docs/work/w-038-repeat-measurement.md)). 품질은 다른 CLI의 판정([W-040](docs/work/w-040-cross-tool-judge.md))으로 본다.
- 변경할 때마다 검증기 두 개와 단위 테스트를 실행한다: `python3 scripts/validate_operating_docs.py .`, `python3 -m unittest discover -s tests`.


현재 기준은 [위키 인덱스](docs/wiki/index.md)와 이 README에서 연결된 운영 문서에서 확인한다. 사용자가 과거 변경 경위를 요청한 경우에만 [공통 구조 변경 이력](docs/history/common-structure-history.md)에서 해당 범위를 확인한다. 다른 프로젝트에는 현재 기준과 빈 위키·작업 기록만 적용하며 이 저장소의 승인·작업·검증 이력을 복사하지 않는다.
