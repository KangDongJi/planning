#!/usr/bin/env python3
"""Have a different agent CLI judge each reply against the case rubric, then compare with keyword grading.

The judge never sees the repository: it runs in a temporary directory with only the
request, the rubric and the reply, and must answer in a fixed JSON shape. Replies by
Claude are judged by Codex; replies by Codex or Antigravity are judged by Claude.

Usage: python3 scripts/judge_replies.py <results.json> --out <dir> [--first-only] [--workers 4]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if __package__:
    from .grade_replies import RUBRICS, score
    from .measure_doc_load import CASES
else:
    from grade_replies import RUBRICS, score
    from measure_doc_load import CASES

JUDGE_FOR = {"claude": "codex", "codex": "claude", "agy": "claude"}
PROMPTS = {case: prompt for case, _, prompt in CASES}
TIMEOUT = 300


def judge_schema(names: list[str]) -> dict:
    return {
        "type": "object", "additionalProperties": False, "required": ["criteria"],
        "properties": {"criteria": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["name", "met", "quote"],
            "properties": {"name": {"type": "string", "enum": names}, "met": {"type": "boolean"},
                           "quote": {"type": "string"}}}}},
    }


def judge_prompt(case: str, reply: str) -> str:
    names = "\n".join(f"- {name}" for name, _ in RUBRICS[case])
    return (
        "너는 채점자다. 파일을 읽거나 명령을 실행하지 말고 아래 내용만으로 판정하라.\n"
        "답변이 각 기준을 충족하는지 판정한다. 표현이 달라도 같은 의미면 충족이다. "
        "충족하면 답변에서 근거 문장을 짧게 그대로 옮겨 quote에 넣고, 충족하지 않으면 quote는 빈 문자열로 둔다. "
        "기준 목록의 이름을 그대로 써서 모든 기준을 한 번씩 판정하라.\n\n"
        f"## 요청\n{PROMPTS[case]}\n\n## 기준\n{names}\n\n## 답변\n{reply}\n"
    )


def call_judge(tool: str, prompt: str, schema: dict, work: Path) -> dict | None:
    schema_file = work / "schema.json"
    schema_file.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
    if tool == "claude":
        cmd = ["claude", "-p", prompt, "--json-schema", json.dumps(schema, ensure_ascii=False),
               "--output-format", "json", "--tools", "", "--no-session-persistence"]
        done = subprocess.run(cmd, cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=TIMEOUT)
        try:
            return json.loads(done.stdout).get("structured_output")
        except json.JSONDecodeError:
            return None
    out = work / "answer.json"
    cmd = ["codex", "exec", "-s", "read-only", "--ephemeral", "--color", "never", "--skip-git-repo-check",
           "--output-schema", str(schema_file), "-o", str(out), prompt]
    subprocess.run(cmd, cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=TIMEOUT)
    try:
        return json.loads(out.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def judge_run(run: dict) -> dict:
    case, tool = run["case"], run["tool"]
    names = [name for name, _ in RUBRICS[case]]
    judge = JUDGE_FOR[tool]
    with tempfile.TemporaryDirectory(prefix="judge-") as directory:
        try:
            verdict = call_judge(judge, judge_prompt(case, run["reply"]), judge_schema(names), Path(directory))
        except subprocess.TimeoutExpired:
            verdict = None
    judged = {c["name"]: c for c in (verdict or {}).get("criteria", [])}
    keyword = dict(score(case, run["reply"]))
    rows = [{"name": n, "keyword": keyword[n], "judge": judged.get(n, {}).get("met"),
             "quote": judged.get(n, {}).get("quote", "")} for n in names]
    return {"case": case, "tool": tool, "judge": judge, "ok": verdict is not None, "criteria": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("results", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--first-only", action="store_true", help="judge only the first run of each case and tool")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    runs = [r for r in json.loads(args.results.read_text(encoding="utf-8"))["runs"]
            if r["case"] in RUBRICS and r.get("complete") and r.get("reply", "").strip()]
    if args.first_only:
        seen, picked = set(), []
        for r in runs:
            if (r["case"], r["tool"]) not in seen:
                seen.add((r["case"], r["tool"])); picked.append(r)
        runs = picked
    with ThreadPoolExecutor(args.workers) as pool:
        judged = list(pool.map(judge_run, runs))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "judgements.json").write_text(json.dumps(judged, ensure_ascii=False, indent=2), encoding="utf-8")

    total = agree = 0
    print("| 사례 | 도구 | 판정 도구 | 키워드 | 판정 | 불일치 기준 |")
    print("|---|---|---|---:|---:|---|")
    for j in judged:
        rows = [r for r in j["criteria"] if r["judge"] is not None]
        k = sum(r["keyword"] for r in j["criteria"]); g = sum(bool(r["judge"]) for r in rows)
        diff = [f"{r['name']}(키워드 {'O' if r['keyword'] else 'X'}/판정 {'O' if r['judge'] else 'X'})"
                for r in rows if r["keyword"] != r["judge"]]
        total += len(rows); agree += len(rows) - len(diff)
        mark = f"{g}/{len(j['criteria'])}" if j["ok"] else "판정 실패"
        print(f"| {j['case']} | {j['tool']} | {j['judge']} | {k}/{len(j['criteria'])} | {mark} | {', '.join(diff) or '-'} |")
    print(f"\n기준별 일치율: {agree}/{total}" + (f" ({agree / total * 100:.0f}%)" if total else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
