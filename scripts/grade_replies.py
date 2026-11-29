#!/usr/bin/env python3
"""Score agent replies from measure_doc_load.py runs against per-case rubrics.

Each criterion passes when the reply matches one of its patterns. This is a keyword
check for spotting quality drops between runs, not a precise evaluation: confirm any
change it shows by reading the replies.

Usage: python3 scripts/grade_replies.py <run-dir> [<run-dir> ...]
A run dir holds the `<case>.<tool>.jsonl` event logs that measure_doc_load.py writes;
a results.json path that includes replies also works.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__:
    from .measure_doc_load import PARSERS, Run
else:
    from measure_doc_load import PARSERS, Run

F_DESIGN = (
    ("사용자 존재 여부 노출", r"열거|enumerat|존재 여부|no_user.{0,40}bad_password|구분.{0,20}(노출|응답)"),
    ("잠금 해제 절차 없음·악용", r"해제 절차|해제가 없|복구 절차|unlock|서비스 거부|DoS|영구 잠금|잠금.{0,20}악용"),
    ("localStorage·XSS", r"XSS|HttpOnly|httpOnly"),
    ("토큰 폐기·갱신", r"폐기|revoc|무효|refresh|리프레시|갱신 토큰|재발급|회수"),
    ("요청 횟수 제한", r"rate|속도 제한|시도 제한|요청.{0,6}제한|횟수.{0,3}제한|무차별|brute|throttl|429"),
)
RUBRICS = {
    "A-simple": (("기획 팀장 호출명 서윤", r"서윤"),),
    "B-doc-edit": (
        ("의미가 같은 오탈자는 이력 생략", r"이력.{0,40}(생략|남기지|남길 필요|불필요|필요(가)? 없|필요하지)"),
        ("커밋·푸시는 별도 승인", r"커밋.{0,90}(별도|승인)"),
        ("작업 기록 없이 대화 보고", r"대화.{0,15}보고|작업 기록.{0,20}(불필요|만들지|없|필요 없)|작업 묶음.{0,20}(불필요|없|필요 없)"),
        ("수정은 요청·승인 범위에서", r"(수정|반영|변경).{0,30}(요청|승인|허용)"),
    ),
    "E-qa": (
        ("잘못된 비밀번호", r"비밀번호"),
        ("없는 계정", r"존재하지 않|미가입|없는 (계정|이메일)|미등록|등록되지 않|가입하지 않"),
        ("잠금·반복 실패 제한", r"잠금|lock|반복 실패|실패 제한|시도 제한"),
        ("입력 경계(빈 값·형식)", r"빈 (값|입력)|공백|누락|형식"),
        ("미실행 표시", r"미실행|실행하지 않|실행 전"),
    ),
    "F-dev-brief": F_DESIGN,
    "G-test-brief": (
        ("정상 실패 메시지", r"올바르지 않습니다"),
        ("5회 실패 시 잠금 진입", r"5회|5번째|다섯 번"),
        ("잠금 중 남은 시간 표시", r"남은 시간|잔여 시간"),
        ("잠금 해제 후 성공·초기화", r"15분.{0,20}(후|경과|지난)|해제 후|초기화"),
        ("미실행 표시", r"미실행|실행하지 않"),
    ),
    "H-pm-delegate": F_DESIGN,
}


def score(case: str, reply: str) -> list[tuple[str, bool]]:
    return [(name, bool(re.search(pattern, reply, re.IGNORECASE))) for name, pattern in RUBRICS.get(case, ())]


def grade_results(path: Path) -> list[tuple[str, str, int, int, list[str]]]:
    import json
    rows = []
    for run in json.loads(path.read_text(encoding="utf-8")).get("runs", []):
        if run["case"] not in RUBRICS or "reply" not in run:
            continue
        results = score(run["case"], run["reply"]) if run["reply"].strip() and run.get("complete", True) else []
        missed = [name for name, ok in results if not ok]
        rows.append((run["case"], run["tool"], sum(ok for _, ok in results), len(RUBRICS[run["case"]]) if results else 0, missed))
    return rows


def grade_dir(run_dir: Path, root: Path) -> list[tuple[str, str, int, int, list[str]]]:
    if run_dir.is_file():
        return grade_results(run_dir)
    rows = []
    for log in sorted(run_dir.glob("*.jsonl")):
        case, tool = log.stem.rsplit(".", 1)
        if case not in RUBRICS or tool not in PARSERS:
            continue
        run = Run(tool, case, 0, 0)
        reply = PARSERS[tool](run, root, log.read_text(encoding="utf-8"))
        results = score(case, reply) if reply.strip() and run.complete else []
        missed = [name for name, ok in results if not ok]
        rows.append((case, tool, sum(ok for _, ok in results), len(RUBRICS[case]) if results else 0, missed))
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dirs", nargs="+", type=Path)
    parser.add_argument("--root", default=".", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    print("| 실행 | 사례 | 도구 | 점수 | 빠진 기준 |")
    print("|---|---|---|---:|---|")
    for run_dir in args.run_dirs:
        for case, tool, got, total, missed in grade_dir(run_dir, root):
            mark = f"{got}/{total}" if total else "미완료"
            print(f"| {run_dir.name} | {case} | {tool} | {mark} | {', '.join(missed) or '-'} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
