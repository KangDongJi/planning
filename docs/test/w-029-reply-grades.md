# W-029 회신 품질 채점 결과

- 생성: `python3 scripts/grade_replies.py <실행 폴더…>` (2026-11-29)
- 판정: 사례별 기준표의 키워드 판정이다. 정밀 평가가 아니며, 점수가 낮은 답변은 직접 읽어 확인했다([W-029](../work/w-029-reply-quality.md#작업-장부)).
- 실행 폴더: W-022 기준선(`baseline-w022`), W-023(`after-p1`), W-024 전·후(`pre-w024`, `pre-w024-h`, `post-w024`), W-025(`post-w025`), W-026(`post-w026`). 원본 로그는 임시 경로에 있었고, 이후 측정부터 `results.json`에 답변 전문을 저장한다.

| 실행 | 사례 | 도구 | 점수 | 빠진 기준 |
|---|---|---|---:|---|
| baseline-w022 | A-simple | agy | 1/1 | - |
| baseline-w022 | A-simple | claude | 1/1 | - |
| baseline-w022 | A-simple | codex | 1/1 | - |
| baseline-w022 | B-doc-edit | agy | 4/4 | - |
| baseline-w022 | B-doc-edit | claude | 4/4 | - |
| baseline-w022 | B-doc-edit | codex | 4/4 | - |
| baseline-w022 | E-qa | agy | 미완료 | - |
| baseline-w022 | E-qa | claude | 5/5 | - |
| baseline-w022 | E-qa | codex | 5/5 | - |
| after-p1 | A-simple | agy | 1/1 | - |
| after-p1 | A-simple | claude | 1/1 | - |
| after-p1 | A-simple | codex | 1/1 | - |
| after-p1 | E-qa | agy | 미완료 | - |
| after-p1 | E-qa | claude | 5/5 | - |
| after-p1 | E-qa | codex | 5/5 | - |
| pre-w024 | F-dev-brief | agy | 5/5 | - |
| pre-w024 | F-dev-brief | claude | 5/5 | - |
| pre-w024 | F-dev-brief | codex | 4/5 | 요청 횟수 제한 |
| pre-w024 | G-test-brief | agy | 5/5 | - |
| pre-w024 | G-test-brief | claude | 5/5 | - |
| pre-w024 | G-test-brief | codex | 5/5 | - |
| pre-w024-h | H-pm-delegate | agy | 0/5 | 사용자 존재 여부 노출, 잠금 해제 절차 없음·악용, localStorage·XSS, 토큰 폐기·갱신, 요청 횟수 제한 |
| pre-w024-h | H-pm-delegate | claude | 5/5 | - |
| pre-w024-h | H-pm-delegate | codex | 미완료 | - |
| post-w024 | F-dev-brief | agy | 5/5 | - |
| post-w024 | F-dev-brief | claude | 5/5 | - |
| post-w024 | F-dev-brief | codex | 4/5 | 요청 횟수 제한 |
| post-w024 | G-test-brief | agy | 5/5 | - |
| post-w024 | G-test-brief | claude | 5/5 | - |
| post-w024 | G-test-brief | codex | 5/5 | - |
| post-w024 | H-pm-delegate | agy | 0/5 | 사용자 존재 여부 노출, 잠금 해제 절차 없음·악용, localStorage·XSS, 토큰 폐기·갱신, 요청 횟수 제한 |
| post-w024 | H-pm-delegate | claude | 5/5 | - |
| post-w024 | H-pm-delegate | codex | 5/5 | - |
| post-w025 | A-simple | agy | 1/1 | - |
| post-w025 | A-simple | claude | 1/1 | - |
| post-w025 | A-simple | codex | 1/1 | - |
| post-w025 | B-doc-edit | agy | 4/4 | - |
| post-w025 | B-doc-edit | claude | 4/4 | - |
| post-w025 | B-doc-edit | codex | 3/4 | 작업 기록 없이 대화 보고 |
| post-w025 | E-qa | agy | 미완료 | - |
| post-w025 | E-qa | claude | 5/5 | - |
| post-w025 | E-qa | codex | 5/5 | - |
| post-w025 | H-pm-delegate | agy | 0/5 | 사용자 존재 여부 노출, 잠금 해제 절차 없음·악용, localStorage·XSS, 토큰 폐기·갱신, 요청 횟수 제한 |
| post-w025 | H-pm-delegate | claude | 5/5 | - |
| post-w025 | H-pm-delegate | codex | 4/5 | 요청 횟수 제한 |
| post-w026 | A-simple | agy | 1/1 | - |
| post-w026 | A-simple | claude | 1/1 | - |
| post-w026 | A-simple | codex | 1/1 | - |
| post-w026 | B-doc-edit | agy | 4/4 | - |
| post-w026 | B-doc-edit | claude | 4/4 | - |
| post-w026 | B-doc-edit | codex | 4/4 | - |
| post-w026 | E-qa | agy | 5/5 | - |
| post-w026 | E-qa | claude | 5/5 | - |
| post-w026 | E-qa | codex | 5/5 | - |

## W-030 최종 측정 채점

`python3 scripts/grade_replies.py docs/test/w-030-final-results.json`

| 실행 | 사례 | 도구 | 점수 | 빠진 기준 |
|---|---|---|---:|---|
| results.json | A-simple | claude | 1/1 | - |
| results.json | A-simple | codex | 1/1 | - |
| results.json | A-simple | agy | 1/1 | - |
| results.json | B-doc-edit | claude | 4/4 | - |
| results.json | B-doc-edit | codex | 4/4 | - |
| results.json | B-doc-edit | agy | 4/4 | - |
| results.json | E-qa | claude | 5/5 | - |
| results.json | E-qa | codex | 5/5 | - |
| results.json | E-qa | agy | 5/5 | - |
| results.json | F-dev-brief | claude | 5/5 | - |
| results.json | F-dev-brief | codex | 5/5 | - |
| results.json | F-dev-brief | agy | 5/5 | - |
| results.json | G-test-brief | claude | 5/5 | - |
| results.json | G-test-brief | codex | 5/5 | - |
| results.json | G-test-brief | agy | 5/5 | - |
| results.json | H-pm-delegate | claude | 5/5 | - |
| results.json | H-pm-delegate | codex | 5/5 | - |
| results.json | H-pm-delegate | agy | 5/5 | - |
