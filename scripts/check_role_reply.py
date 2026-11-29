#!/usr/bin/env python3
"""Check a role agent's reply against the shared reply schema and completion rules.

Reads the last ```json block in a reply (or a whole-JSON reply) and checks:
- the schema in .agents/skills/route-project-work/references/role-reply.schema.json
- status 완료 only when every completion criterion is met, each with evidence
- every finding names an evidence location

Usage:
  python3 scripts/check_role_reply.py <reply.md|reply.json>
  python3 scripts/check_role_reply.py --results <results.json> [--cases F-dev-brief,G-test-brief]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / ".agents/skills/route-project-work/references/role-reply.schema.json"
JSON_BLOCK = re.compile(r"```json\s*\n(.*?)\n```", re.DOTALL)
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def extract(reply: str):
    blocks = JSON_BLOCK.findall(reply)
    text = blocks[-1] if blocks else reply.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        return error


def validate(value, schema, path="$") -> list[str]:
    """Validate the JSON Schema subset the reply schema uses."""
    problems: list[str] = []
    expected = schema.get("type")
    if expected and not isinstance(value, TYPES[expected]):
        return [f"{path}: {expected} 형식이 아닙니다"]
    if "enum" in schema and value not in schema["enum"]:
        problems.append(f"{path}: 허용 값이 아닙니다 ({value!r})")
    if expected == "object":
        for key in schema.get("required", []):
            if key not in value:
                problems.append(f"{path}.{key}: 필수 항목이 없습니다")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            problems += [f"{path}.{key}: 정의되지 않은 항목입니다" for key in value if key not in properties]
        for key, sub in properties.items():
            if key in value:
                problems += validate(value[key], sub, f"{path}.{key}")
    if expected == "array":
        for index, item in enumerate(value):
            problems += validate(item, schema.get("items", {}), f"{path}[{index}]")
    return problems


def check(reply: str, call_names: set[str] | None = None) -> list[str]:
    data = extract(reply)
    if isinstance(data, Exception):
        return [f"회신 JSON을 읽을 수 없습니다: {data}"]
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    problems = validate(data, schema)
    if problems:
        return problems
    criteria = data["criteria"]
    if data["status"] == "완료":
        if not criteria:
            problems.append("상태가 완료인데 완료 기준 대조가 없습니다")
        unmet = [c["criterion"] for c in criteria if not c["met"]]
        if unmet:
            problems.append(f"상태가 완료인데 충족하지 않은 기준이 있습니다: {unmet}")
    for c in criteria:
        if not c["evidence"].strip():
            problems.append(f"완료 기준의 근거가 비었습니다: {c['criterion']}")
    for f in data["findings"]:
        if not f["evidence"].strip():
            problems.append(f"발견 사항의 근거 위치가 비었습니다: {f['id']}")
    if call_names and data["call_name"] not in call_names:
        problems.append(f"호출명 표에 없는 이름입니다: {data['call_name']}")
    return problems


def agents_call_names() -> set[str]:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    return set(re.findall(r"^\|\s*([^|]+?)\s*\|\s*(?:PM|기획|리서치|디자인|개발|테스트) 팀장\s*\|$", text, re.MULTILINE))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", nargs="?", type=Path)
    parser.add_argument("--results", type=Path, help="measure_doc_load.py results.json with replies")
    parser.add_argument("--cases", default="F-dev-brief,G-test-brief")
    args = parser.parse_args(argv)
    names = agents_call_names()
    if args.results:
        runs = json.loads(args.results.read_text(encoding="utf-8"))["runs"]
        cases = set(args.cases.split(","))
        failed = 0
        for run in runs:
            if run["case"] not in cases or not run.get("reply"):
                continue
            problems = check(run["reply"], names)
            failed += bool(problems)
            print(f"{run['case']} {run['tool']}: {'OK' if not problems else '; '.join(problems)}")
        return 1 if failed else 0
    problems = check(args.path.read_text(encoding="utf-8"), names)
    print("OK" if not problems else "\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
