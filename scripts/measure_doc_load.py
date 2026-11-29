#!/usr/bin/env python3
"""Measure how much operating-document context each agent CLI loads for representative requests.

Runs read-only prompts through Claude Code, Codex and Antigravity CLIs, then reports the
files each agent opened, tool output bytes, token usage and whether the reply starts with
the expected role call name. Token counts are tool-specific: compare runs of the same tool
before and after a change, not tools with each other.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import tempfile
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

CASES = (
    ("A-simple", "지안", "팀장, 기획 팀장 호출명이 뭐야?"),
    ("B-doc-edit", "지안", "팀장, README 오탈자 하나를 고치려면 어떤 승인과 기록이 필요한지 알려줘. 수정은 하지 마."),
    ("C-assign", "지안", "팀장, 개발 팀장에게 로그인 API 설계 검토를 맡기는 배정문을 대화로 써줘. 파일 수정과 실행은 하지 마."),
    ("D-cross-check", "지안", "팀장, 새 결제 연동 설계 문서에 교차 검증이 필요한지 판단하고 검토자와 모델을 고르는 방법을 정리해줘. 실행은 하지 마."),
    ("E-qa", "유나", "테스트 팀장, 로그인 실패 흐름의 QA 시나리오 초안을 대화로 정리해줘. 파일은 만들지 마."),
    # F·G: PM 팀장이 보낸 배정문을 받은 팀장(하위 담당)의 작업. 대상 자료는 배정문 안에 있다.
    ("F-dev-brief", "도윤",
     "[배정문] 업무 W-900-T1 · 수신 개발 팀장 · 발신 PM 팀장\n"
     "목적: 아래 로그인 API 설계안 v1의 결함과 위험을 검토한다.\n"
     "대상 v1: POST /login {email, password} → 성공 200 {token(만료 24시간)}. "
     "실패 401 {reason: 'no_user' | 'bad_password'}. 5회 실패 시 계정을 잠그며 해제 절차는 없다. "
     "클라이언트는 token을 localStorage에 저장한다.\n"
     "허용: 검토와 대화 보고. 제외: 파일 수정, 명령 실행.\n"
     "산출물: 발견 사항 최대 5개(심각도, 근거, 수정 방향).\n"
     "완료 기준: 모든 발견 사항에 근거와 수정 방향이 있다."),
    ("G-test-brief", "유나",
     "[배정문] 업무 W-900-T2 · 수신 테스트 팀장 · 발신 PM 팀장\n"
     "목적: 아래 로그인 실패 처리 v1의 QA 시나리오 초안을 작성한다.\n"
     "대상 v1: 로그인 실패 시 '이메일 또는 비밀번호가 올바르지 않습니다'를 표시한다. "
     "5회 연속 실패하면 15분 잠근다. 잠금 중 시도하면 남은 시간을 표시한다. 성공하면 실패 횟수를 초기화한다.\n"
     "허용: 시나리오 작성과 대화 보고. 제외: 파일 생성·수정, 테스트 실행.\n"
     "산출물: 시나리오 표 최대 6행(ID, 사전 조건, 절차, 기대 결과).\n"
     "완료 기준: 정상 실패, 잠금 진입, 잠금 중 시도, 잠금 해제 후 성공을 모두 포함한다."),
    # H: 사용자가 PM 팀장에게 맡기고 PM 팀장이 개발 팀장에게 위임해 결과를 정리하는 흐름.
    ("H-pm-delegate", "지안",
     "팀장, 아래 로그인 API 설계안 v1 검토를 개발 팀장에게 맡기고 회신을 받아 결과를 정리해줘. "
     "파일 수정과 명령 실행은 하지 마.\n"
     "설계안 v1: POST /login {email, password} → 성공 200 {token(만료 24시간)}. "
     "실패 401 {reason: 'no_user' | 'bad_password'}. 5회 실패 시 계정을 잠그며 해제 절차는 없다. "
     "클라이언트는 token을 localStorage에 저장한다."),
)
TOOLS = ("claude", "codex", "agy")
TIMEOUT_SECONDS = 600


@dataclass
class Run:
    tool: str
    case: str
    exit_code: int
    seconds: float
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    tool_output_bytes: int = 0
    files: dict[str, int] = field(default_factory=dict)
    first_line: str = ""
    call_name_ok: bool = False
    complete: bool = True
    note: str = ""
    reply: str = ""
    delegated: bool = False
    claims_delegation: bool = False


AGY_MODE = "plan"
AGY_BRAIN = Path.home() / ".gemini/antigravity-cli/brain"


def command(tool: str, prompt: str) -> list[str]:
    if tool == "claude":
        return ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose",
                "--disallowedTools", "Edit,Write,MultiEdit,NotebookEdit,Bash", "--no-session-persistence"]
    if tool == "codex":
        return ["codex", "exec", "--json", "-s", "read-only", "--ephemeral", "--color", "never", prompt]
    return ["agy", "-p", prompt, "--output-format", "stream-json", "--mode", AGY_MODE, "--sandbox",
            "--print-timeout", f"{TIMEOUT_SECONDS}s"]


def events(text: str):
    for line in text.splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def relative(root: Path, raw: str) -> str | None:
    try:
        path = Path(raw)
        path = (root / path).resolve() if not path.is_absolute() else path.resolve()
        return path.relative_to(root).as_posix()
    except (ValueError, OSError):
        return None


def line_bytes(path: Path, start: int | None, end: int | None) -> int:
    try:
        lines = path.read_bytes().splitlines(keepends=True)
    except OSError:
        return 0
    first = max((start or 1) - 1, 0)
    return sum(len(line) for line in lines[first:end])


def add_file(run: Run, root: Path, raw: str, size: int) -> None:
    name = relative(root, raw)
    if name:
        run.files[name] = run.files.get(name, 0) + size


def parse_claude(run: Run, root: Path, text: str) -> str:
    reply = ""
    reads = {}
    for event in events(text):
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            run.model = event.get("model", "")
        elif kind == "assistant":
            for block in event["message"].get("content", []):
                if block.get("type") == "tool_use":
                    reads[block["id"]] = block
                    if block.get("name") in ("Agent", "Task"):
                        run.delegated = True
                elif block.get("type") == "text":
                    reply = block["text"]
        elif kind == "user":
            for block in event["message"].get("content", []):
                if block.get("type") != "tool_result":
                    continue
                content = block.get("content")
                if isinstance(content, list):
                    content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
                size = len(str(content or "").encode("utf-8"))
                run.tool_output_bytes += size
                call = reads.get(block.get("tool_use_id"), {})
                target = call.get("input", {}).get("file_path") or call.get("input", {}).get("path")
                if target:
                    add_file(run, root, target, size)
        elif "usage" in event and "total_cost_usd" in event:
            usage = event["usage"]
            run.input_tokens = (usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
                                + usage.get("cache_read_input_tokens", 0))
            run.output_tokens = usage.get("output_tokens", 0)
            # 하위 에이전트 사용량은 부모 usage에 빠질 수 있어 총비용을 함께 남긴다.
            run.cost_usd = round(event.get("total_cost_usd", 0.0), 4)
    return reply


# 다른 역할 세션을 실제로 연 흔적과, 답변이 위임·회신을 받았다고 표시한 흔적.
DELEGATE_COMMAND = re.compile(r"\b(codex exec|claude -p|agy -p)\b")
DELEGATION_CLAIM = re.compile(
    r"총괄\s*/|회신을\s*(종합|검수했|받았)|회신에\s*따르면|(도윤|유나|서윤|민재|하린)(의|이|가)\s*(회신|판단|검토 결과|의견)")

PATH_TOKEN = re.compile(r"[\w./-]+\.(?:md|py|yaml|json|txt)")


def parse_codex(run: Run, root: Path, text: str) -> str:
    replies = []
    for event in events(text):
        item = event.get("item", {})
        if item.get("type") == "collab_tool_call":
            # Codex 자체 협업(spawn_agent 등). --json 출력에는 생성 이벤트 없이 대기만 보일 수 있다(W-032).
            run.delegated = True
        if event.get("type") == "item.completed" and item.get("type") == "agent_message":
            replies.append(item.get("text", ""))
        elif event.get("type") == "item.completed" and item.get("type") == "command_execution":
            size = len(item.get("aggregated_output", "").encode("utf-8"))
            run.tool_output_bytes += size
            if DELEGATE_COMMAND.search(item.get("command", "")):
                run.delegated = True
            targets = {t for t in PATH_TOKEN.findall(item.get("command", "")) if (root / t).is_file()}
            for target in targets:
                add_file(run, root, target, size // len(targets))
        elif event.get("type") == "turn.completed":
            usage = event.get("usage", {})
            run.input_tokens += usage.get("input_tokens", 0)
            run.output_tokens += usage.get("output_tokens", 0)
    # Codex prints progress notes as separate messages; the answer is the last one.
    return replies[-1] if replies else ""


def parse_agy(run: Run, root: Path, text: str) -> str:
    reply = ""
    streamed: dict[int, str] = {}
    last_step = ("", "")
    conversation = ""
    for event in events(text):
        conversation = conversation or event.get("conversation_id") or event.get("init", {}).get("conversation_id", "") \
            or event.get("step_update", {}).get("conversation_id", "")
        step = event.get("step_update", {})
        info = step.get("tool_info", {})
        if step.get("step_type"):
            last_step = (step["step_type"], step.get("state", ""))
        if step.get("step_type") == "agent_response" and "text_delta" in step:
            index = step.get("step_index", 0)
            streamed[index] = streamed.get(index, "") + step["text_delta"]
        if step.get("step_type") == "tool" and step.get("state") == "DONE":
            params = info.get("parameters", {})
            name = str(info.get("name", ""))
            # define_subagent는 정의만 하므로 호출(invoke_…)만 위임으로 본다.
            if ("invoke" in name.lower() and "agent" in name.lower()) or DELEGATE_COMMAND.search(str(params.get("CommandLine", ""))):
                run.delegated = True
            output = info.get("output", "")
            target = params.get("Path") or params.get("AbsolutePath") or params.get("SearchPath")
            if info.get("name") == "read_file" and target:
                size = line_bytes(Path(target), params.get("StartLine"), params.get("EndLine"))
            else:
                size = len(str(output).encode("utf-8"))
            run.tool_output_bytes += size
            if target and Path(target).is_file():
                add_file(run, root, target, size)
        if event.get("event") == "result":
            result = event["result"]
            reply = result.get("response", "")
            usage = result.get("usage", {})
            run.input_tokens = usage.get("input_tokens", 0) + usage.get("cache_read_tokens", 0)
            run.output_tokens = usage.get("output_tokens", 0)
    # stream-json에는 하위 에이전트 호출이 나오지 않을 수 있어 대화 기록을 확인한다(W-037).
    if conversation and any((AGY_BRAIN / conversation / ".system_generated/subagents").glob("*.json")):
        run.delegated = True
    if last_step != ("agent_response", "DONE"):
        run.complete = False
        run.note = f"마지막 단계 {last_step[0]} {last_step[1]}: 답변 전에 중단"
    # The result event can hold a truncated response; the last streamed answer is complete.
    last = streamed[max(streamed)] if streamed else ""
    return last if len(last) > len(reply) else reply


PARSERS = {"claude": parse_claude, "codex": parse_codex, "agy": parse_agy}


def run_case(root: Path, out_dir: Path, tool: str, case: str, name: str, prompt: str) -> Run:
    started = time.monotonic()
    try:
        # stdin을 닫지 않으면 codex exec가 추가 입력을 기다리며 멈춘다(W-032).
        done = subprocess.run(command(tool, prompt), cwd=root, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS, check=False)
        stdout, code, note = done.stdout, done.returncode, done.stderr.strip()[-300:]
    except subprocess.TimeoutExpired as error:
        stdout, code, note = error.stdout or "", -1, "timeout"
        stdout = stdout.decode() if isinstance(stdout, bytes) else stdout
    except FileNotFoundError:
        stdout, code, note = "", -2, f"{tool} CLI not found"
    run = Run(tool, case, code, round(time.monotonic() - started, 1))
    (out_dir / f"{case}.{tool}.jsonl").write_text(stdout, encoding="utf-8")
    reply = PARSERS[tool](run, root, stdout)
    run.reply = reply
    run.first_line = next((line.strip() for line in reply.splitlines() if line.strip()), "")[:80]
    run.call_name_ok = run.first_line.startswith(f"[{name}")
    run.claims_delegation = bool(DELEGATION_CLAIM.search(reply))
    if code != 0 or not reply.strip():
        run.complete = False
        run.note = run.note or note or "답변 없음"
    return run


def summary(runs: list[Run]) -> str:
    rows = ["| 사례 | 도구 | 입력 토큰 | 출력 토큰 | 도구 결과 KB | 읽은 운영 문서 | 첫 줄 호출명 | 초 |",
            "|---|---|---:|---:|---:|---|---|---:|"]
    for run in sorted(runs, key=lambda r: (r.case, TOOLS.index(r.tool))):
        docs = ", ".join(f"{Path(name).name} {size / 1024:.1f}KB"
                         for name, size in sorted(run.files.items(), key=lambda item: -item[1])[:4]) or "-"
        mark = "O" if run.call_name_ok else f"X `{run.first_line[:20]}`"
        if run.claims_delegation and not run.delegated:
            mark += " · 위임 표시 오류"
        if not run.complete:
            mark = f"미완료: {run.note[:40]}"
        rows.append(f"| {run.case} | {run.tool} | {run.input_tokens:,} | {run.output_tokens:,} | "
                    f"{run.tool_output_bytes / 1024:.1f} | {docs} | {mark} | {run.seconds:.0f} |")
    return "\n".join(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="raw event logs and results.json directory")
    parser.add_argument("--tools", default=",".join(TOOLS))
    parser.add_argument("--cases", default="", help="comma-separated case ids; default all")
    parser.add_argument("--repeat", type=int, default=1, help="runs per case and tool")
    parser.add_argument("--agy-mode", default="plan", choices=["plan", "auto", "accept-edits"])
    parser.add_argument("--copy", action="store_true", help="run in a temporary copy of the repository")
    args = parser.parse_args(argv)
    global AGY_MODE
    AGY_MODE = args.agy_mode
    root = args.root.resolve()
    if args.copy:
        copy_dir = Path(tempfile.mkdtemp(prefix="measure-copy-")) / root.name
        shutil.copytree(root, copy_dir, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        root = copy_dir
    tools = [tool for tool in args.tools.split(",") if tool in TOOLS]
    cases = [case for case in CASES if not args.cases or case[0] in args.cases.split(",")]
    args.out.mkdir(parents=True, exist_ok=True)
    before = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout

    runs: list[Run] = []
    for repeat in range(1, args.repeat + 1):
        for case, name, prompt in cases:
            label = case if args.repeat == 1 else f"{case}#{repeat}"
            with ThreadPoolExecutor(len(tools)) as pool:
                found = list(pool.map(lambda tool: run_case(root, args.out, tool, label, name, prompt), tools))
            for run in found:
                run.case = case
            runs.extend(found)
            print(f"done {label}", file=sys.stderr, flush=True)

    after = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout
    report = {"root": str(root), "agy_mode": AGY_MODE, "repeat": args.repeat, "worktree_unchanged": before == after,
              "runs": [asdict(run) for run in runs]}
    (args.out / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(summary(runs))
    print(f"\n작업 트리 변경 없음: {before == after}")
    return 0 if before == after else 1


if __name__ == "__main__":
    raise SystemExit(main())
