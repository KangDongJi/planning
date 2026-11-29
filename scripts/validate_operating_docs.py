#!/usr/bin/env python3
"""Validate the reusable operating-document structure without modifying files."""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence
from urllib.parse import unquote, urlsplit


if __package__:
    from .validate_role_bundle import REQUIRED_SKILLS, check_bundle
else:
    from validate_role_bundle import REQUIRED_SKILLS, check_bundle


REQUIRED_FILES = (
    "AGENTS.md",
    "docs/product-planning.md",
    "docs/planning/documentation-rules.md",
    "docs/planning/product-planning-template.md",
    "docs/planning/role-structure.md",
    "docs/development/execution-playbook-design.md",
    "docs/wiki/index.md",
    "docs/work/index.md",
)
ALLOWED_PLANNING_ENTRIES = {
    "documentation-rules.md",
    "product-planning-template.md",
    "role-structure.md",
}
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
WORK_ID_RE = re.compile(r"W-\d{3}")
WORK_RECORD_RE = re.compile(r"w-\d{3}-.*\.md")


@dataclass(frozen=True, order=True)
class Finding:
    check: str
    path: str
    message: str

    def render(self) -> str:
        return f"{self.check}: {self.path}: {self.message}"


def relative_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def markdown_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.md")
        if ".git" not in path.parts and "__pycache__" not in path.parts
    )


def heading_slug(title: str) -> str:
    title = re.sub(r"[`*_~]", "", title.strip().lower())
    title = re.sub(r"[^\w\- ]", "", title, flags=re.UNICODE)
    return re.sub(r"\s+", "-", title)


def markdown_anchors(path: Path) -> set[str]:
    anchors: set[str] = set()
    counts: Counter[str] = Counter()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADING_RE.match(line)
        if not match:
            continue
        base = heading_slug(match.group(1))
        if not base:
            continue
        index = counts[base]
        counts[base] += 1
        anchors.add(base if index == 0 else f"{base}-{index}")
    return anchors


def link_destination(raw_target: str) -> tuple[str, str] | None:
    target = raw_target.strip()
    if target.startswith("<"):
        closing = target.find(">")
        if closing != -1:
            target = target[1:closing]
    else:
        target = target.split(maxsplit=1)[0]
    parsed = urlsplit(target)
    if parsed.scheme or target.startswith("//"):
        return None
    return unquote(parsed.path), unquote(parsed.fragment)


def markdown_link_targets(text: str) -> Iterable[str]:
    fence_character: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        fence = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence:
            character = fence.group(1)[0]
            if fence_character is None:
                fence_character = character
            elif fence_character == character:
                fence_character = None
            continue
        if fence_character is None:
            yield from LINK_RE.findall(line)


def check_required_layout(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for relative in REQUIRED_FILES:
        path = root / relative
        if not path.is_file():
            findings.append(Finding("required-layout", relative, "필수 파일이 없습니다"))
    for skill in REQUIRED_SKILLS:
        relative = f".agents/skills/{skill}/SKILL.md"
        if not (root / relative).is_file():
            findings.append(Finding("required-layout", relative, "필수 스킬 파일이 없습니다"))
    return findings


def check_role_bundle(root: Path) -> list[Finding]:
    return [Finding("role-bundle", str(path), message) for path, message in check_bundle(root)]


def check_planning_scope(root: Path) -> list[Finding]:
    directory = root / "docs/planning"
    if not directory.is_dir():
        return []
    actual = {path.name for path in directory.iterdir()}
    findings = [
        Finding("planning-scope", f"docs/planning/{name}", "허용되지 않은 항목입니다")
        for name in sorted(actual - ALLOWED_PLANNING_ENTRIES)
    ]
    findings.extend(
        Finding("planning-scope", f"docs/planning/{name}", "허용된 공통 문서가 누락됐습니다")
        for name in sorted(ALLOWED_PLANNING_ENTRIES - actual)
    )
    return findings


def check_markdown_links(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    anchor_cache: dict[Path, set[str]] = {}
    for source in markdown_files(root):
        source_name = relative_path(root, source)
        text = source.read_text(encoding="utf-8")
        for raw_target in markdown_link_targets(text):
            destination = link_destination(raw_target)
            if destination is None:
                continue
            local_path, anchor = destination
            target = source if not local_path else source.parent / local_path
            if not target.exists():
                findings.append(
                    Finding("markdown-links", source_name, f"대상 파일이 없습니다: {raw_target}")
                )
                continue
            if anchor and target.is_file() and target.suffix.lower() == ".md":
                resolved = target.resolve()
                anchors = anchor_cache.setdefault(resolved, markdown_anchors(target))
                if anchor not in anchors:
                    findings.append(
                        Finding("markdown-links", source_name, f"대상 앵커가 없습니다: {raw_target}")
                    )
    return findings


def check_work_index(root: Path) -> list[Finding]:
    index_path = root / "docs/work/index.md"
    if not index_path.is_file():
        return []

    findings: list[Finding] = []
    rows: list[tuple[str, list[str], str]] = []
    for line_number, line in enumerate(index_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not re.match(r"^\|\s*W-\d{3}\s*\|", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        work_id = cells[0] if cells else ""
        rows.append((work_id, cells, f"docs/work/index.md:{line_number}"))
        if len(cells) != 8:
            findings.append(
                Finding("work-index", f"docs/work/index.md:{line_number}", f"열이 8개가 아닙니다: {len(cells)}개")
            )

    counts = Counter(work_id for work_id, _, _ in rows)
    for work_id, count in sorted(counts.items()):
        if count > 1:
            findings.append(Finding("work-index", "docs/work/index.md", f"작업 묶음 ID가 중복됐습니다: {work_id}"))

    referenced_records: set[Path] = set()
    for work_id, cells, location in rows:
        if not WORK_ID_RE.fullmatch(work_id) or len(cells) < 8:
            continue
        destinations = [link_destination(link) for link in LINK_RE.findall(cells[7])]
        record_destination = next(
            (destination for destination in destinations if destination and destination[0].endswith(".md")),
            None,
        )
        if record_destination is None:
            findings.append(Finding("work-index", location, f"{work_id}의 작업 기록 링크가 없습니다"))
            continue
        record_path_text, _ = record_destination
        record_path = (index_path.parent / record_path_text).resolve()
        referenced_records.add(record_path)
        if not record_path.is_file():
            findings.append(Finding("work-index", location, f"작업 기록이 없습니다: {record_path_text}"))
            continue
        record_lines = record_path.read_text(encoding="utf-8").splitlines()
        first_heading = next((line for line in record_lines if line.startswith("# ")), "")
        findings.extend(check_record_format(root, record_path, work_id, cells[5], record_lines))
        if work_id not in first_heading:
            findings.append(
                Finding("work-index", relative_path(root, record_path), f"첫 제목에 작업 묶음 ID {work_id}가 없습니다")
            )

    work_directory = root / "docs/work"
    if work_directory.is_dir():
        for record in sorted(work_directory.glob("w-*.md")):
            if WORK_RECORD_RE.fullmatch(record.name) and record.resolve() not in referenced_records:
                findings.append(Finding("work-index", relative_path(root, record), "작업 인덱스에서 연결되지 않은 기록입니다"))
    return findings


STATUS_RE = re.compile(r"^- 작업 상태:\s*([^(\n]+)")
STANDARD_FORMAT_FROM = 27
STANDARD_SECTIONS = ("## 범위와 승인", "## 작업 장부", "## 진행", "## 상태와 확인")


def check_record_format(root: Path, record: Path, work_id: str, index_status: str, lines: list[str]) -> list[Finding]:
    """Match the record's 작업 상태 with the index and require the standard sections from W-027."""
    findings: list[Finding] = []
    location = relative_path(root, record)
    status = next((match.group(1).strip() for match in map(STATUS_RE.match, lines) if match), None)
    if status is not None and status != index_status:
        findings.append(Finding("work-index", location, f"작업 상태 '{status}'가 작업 목록의 '{index_status}'와 다릅니다"))
    if int(work_id[2:]) >= STANDARD_FORMAT_FROM:
        missing = [section for section in STANDARD_SECTIONS if section not in lines]
        if missing:
            findings.append(Finding("work-index", location, f"표준 형식의 절이 없습니다: {', '.join(missing)}"))
        if status is None:
            findings.append(Finding("work-index", location, "표준 형식의 `- 작업 상태:` 줄이 없습니다"))
    return findings


TEST_ROW_RE = re.compile(r"^\|\s*(TEST-\d{3})\s*\|")
RESULT_ID_RE = re.compile(r"^\|\s*(TR-\d{3})\b")
TEST_REF_RE = re.compile(r"TEST-\d{3}")


def check_test_records(root: Path) -> list[Finding]:
    """Keep TEST·TR IDs unique and make every referenced TEST ID exist."""
    scenarios = root / "docs/test/test-scenarios.md"
    results = root / "docs/test/test-results.md"
    if not scenarios.is_file() or not results.is_file():
        return []
    findings: list[Finding] = []
    test_ids = [m.group(1) for m in map(TEST_ROW_RE.match, scenarios.read_text(encoding="utf-8").splitlines()) if m]
    for test_id, count in sorted(Counter(test_ids).items()):
        if count > 1:
            findings.append(Finding("test-records", "docs/test/test-scenarios.md", f"테스트 ID가 중복됐습니다: {test_id}"))
    known = set(test_ids)
    result_ids: list[str] = []
    test_column: int | None = None
    for number, line in enumerate(results.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.startswith("|"):
            test_column = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if "테스트 ID" in cells:
            test_column = cells.index("테스트 ID")
            continue
        match = RESULT_ID_RE.match(line)
        if not match:
            continue
        result_ids.append(match.group(1))
        if test_column is not None and test_column < len(cells):
            for test_id in TEST_REF_RE.findall(cells[test_column]):
                if test_id not in known:
                    findings.append(Finding("test-records", f"docs/test/test-results.md:{number}", f"없는 테스트 ID를 참조합니다: {test_id}"))
    for result_id, count in sorted(Counter(result_ids).items()):
        if count > 1:
            findings.append(Finding("test-records", "docs/test/test-results.md", f"테스트 결과 ID가 중복됐습니다: {result_id}"))
    return findings


Check = tuple[str, Callable[[Path], list[Finding]]]
CHECKS: tuple[Check, ...] = (
    ("required-layout", check_required_layout),
    ("role-bundle", check_role_bundle),
    ("planning-scope", check_planning_scope),
    ("markdown-links", check_markdown_links),
    ("work-index", check_work_index),
    ("test-records", check_test_records),
)


def validate(root: Path) -> tuple[list[str], list[Finding]]:
    passed: list[str] = []
    findings: list[Finding] = []
    for name, check in CHECKS:
        result = check(root)
        if result:
            findings.extend(result)
        else:
            passed.append(name)
    return passed, sorted(findings)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="운영 문서 구조와 연결을 읽기 전용으로 검사합니다.")
    parser.add_argument("root", nargs="?", default=".", help="검사할 저장소 루트, 기본값은 현재 경로")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: 저장소 루트 디렉터리가 없습니다: {root}", file=sys.stderr)
        return 2

    passed, findings = validate(root)
    for name in passed:
        print(f"PASS {name}")
    for finding in findings:
        print(f"FAIL {finding.render()}")
    if findings:
        print(f"FAILED: {len(findings)}개 정합성 오류")
        return 1
    print(f"OK: {len(passed)}개 검사 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
