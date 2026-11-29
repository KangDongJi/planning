"""Check the shared skill catalog, role assignment forms and CLI entry points."""

import argparse
import os
import re
from collections import defaultdict
from pathlib import Path


ROUTER = Path(".agents/skills/route-project-work/SKILL.md")
ROLE_DOC = Path("docs/planning/role-structure.md")
ROLE_FORMS = {
    "PM": "pm.md",
    "기획": "planning.md",
    "리서치": "research.md",
    "디자인": "design.md",
    "개발": "engineering.md",
    "테스트": "testing.md",
}
PLAYBOOK = Path("docs/development/execution-playbook-design.md")
REQUIRED_SKILLS = (
    "apply-document-update",
    "prepare-release",
    "review-code-change",
    "review-engineering-plan",
    "review-operating-structure",
    "review-product-direction",
    "route-project-work",
    "verify-user-flow",
)
ASSIGNMENT_HEADING = "역할별 배정문 작성"
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")


def instructions(path):
    """Read active Markdown lines, excluding examples in fenced code blocks."""
    if not path.is_file():
        return []
    lines = []
    fence = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.lstrip()
        marker = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence:
            closing = stripped.rstrip()
            if len(closing) >= len(fence) and closing.strip(fence[0]) == "":
                fence = ""
        elif marker:
            fence = marker.group(1)
        else:
            lines.append(line.strip())
    return lines


def check_skill_catalog(root):
    """Check skill entries in the playbook table, excluding prose and fenced examples."""
    problems = []
    seen = set()
    in_catalog = False
    skill_column = None
    id_column = None
    for line in instructions(root / PLAYBOOK):
        if re.match(r"^#{1,2}\s", line):
            in_catalog = bool(re.fullmatch(r"##\s+(?:\d+\.\s*)?플레이북 목록", line))
            skill_column = None
            continue
        if not in_catalog or "|" not in line:
            skill_column = None
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if "플레이북 ID" in cells and "프로젝트 스킬명" in cells:
            id_column = cells.index("플레이북 ID")
            skill_column = cells.index("프로젝트 스킬명")
            continue
        if skill_column is None or len(cells) <= max(id_column, skill_column):
            continue
        identifier = cells[id_column]
        if not re.fullmatch(r"PB-\d+", identifier):
            continue
        entry = LINK.fullmatch(cells[skill_column])
        if not entry:
            problems.append((PLAYBOOK, f"{identifier}: 스킬 이름을 해당 SKILL.md에 연결하세요."))
            continue
        name, target = entry.groups()
        name = name.strip("`")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            problems.append((PLAYBOOK, f"{identifier}: 스킬 이름을 확인하세요: {name}"))
            continue
        if name in seen:
            problems.append((PLAYBOOK, f"스킬 목록에 중복된 스킬입니다: {name}"))
        seen.add(name)
        expected = Path(".agents/skills") / name / "SKILL.md"
        link_path = Path(target.partition("#")[0])
        if link_path.is_absolute() or (root / PLAYBOOK.parent / link_path).resolve() != (root / expected).resolve():
            problems.append((PLAYBOOK, f"{identifier}: {name}의 링크를 {expected}에 연결하세요."))
        elif not (root / expected).is_file():
            problems.append((expected, f"{identifier}: 연결한 스킬 파일이 없습니다."))
    for name in REQUIRED_SKILLS:
        if name not in seen:
            problems.append((PLAYBOOK, f"목록에 필수 스킬이 없습니다: {name}"))
    return problems


def check_bundle(root):
    problems = check_skill_catalog(root)
    router = root / ROUTER
    router_lines = instructions(router)
    section = False
    form_targets = {"references/" + filename for filename in ROLE_FORMS.values()}
    links = defaultdict(list)
    for line in router_lines:
        if line.startswith("# ") or line.startswith("## "):
            section = line == "## " + ASSIGNMENT_HEADING
        elif section:
            for label, target in LINK.findall(line):
                if label in ROLE_FORMS:
                    links[label].append(target)
                elif line.startswith("수신자별 양식:") or target in form_targets:
                    problems.append((ROUTER, f"등록된 수신자가 아닌 양식 링크입니다: {label} → {target}"))
    for role, filename in ROLE_FORMS.items():
        target = "references/" + filename
        if links[role] != [target]:
            problems.append((ROUTER, f"{role} 배정 링크는 {target} 한 개여야 합니다. 발견: {links[role]}"))
        form = ROUTER.parent / target
        headings = instructions(root / form)
        if not headings or headings[0] != f"# {role} 팀장 배정문":
            problems.append((form, f"{role} 팀장 양식의 파일 또는 제목을 확인하세요."))
        elif not {"## 기본형", "## 상세형"}.issubset(headings):
            problems.append((form, f"{role} 팀장 기본형과 상세형을 확인하세요."))

    role_doc = root / ROLE_DOC
    expected_anchor = ASSIGNMENT_HEADING.replace(" ", "-")
    targets = [target for _, target in LINK.findall("\n".join(instructions(role_doc)))]
    destination = "../../" + ROUTER.as_posix() + "#" + expected_anchor
    if destination not in targets:
        problems.append((ROLE_DOC, "배정 스킬의 역할별 배정문 작성 절로 연결하세요."))

    common = "references/assignment-conditions.md"
    router_targets = [target for _, target in LINK.findall("\n".join(router_lines))]
    if common not in router_targets or not (router.parent / common).is_file():
        problems.append((ROUTER, "공통 배정 조건 파일과 연결을 확인하세요."))
    if not (root / "AGENTS.md").is_file():
        problems.append((Path("AGENTS.md"), "공통 운영 지침이 없습니다."))
    else:
        problems.extend(check_call_name_table(root))
    if "@AGENTS.md" not in instructions(root / "CLAUDE.md"):
        problems.append((Path("CLAUDE.md"), "공통 운영 지침을 가져오는 @AGENTS.md가 없습니다."))
    problems.extend(check_skill_bridge(root))
    problems.extend(check_role_agents(root))
    return problems


AGENT_SKILL = re.compile(r"\.agents/skills/([\w-]+)/SKILL\.md")
AGENT_BODY_LIMIT = 1000


def check_role_agents(root):
    """Check that each Claude Code or Antigravity agent definition only points at an existing shared role skill."""
    problems = []
    agents = sorted((root / ".claude/agents").glob("*.md")) + sorted((root / ".agents/plugins").glob("*/agents/*.md"))
    for agent in agents:
        relative = agent.relative_to(root)
        text = agent.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        body = parts[2] if text.startswith("---") and len(parts) == 3 else text
        skills = AGENT_SKILL.findall(body)
        if len(skills) != 1:
            problems.append((relative, "본문에서 따를 역할 스킬 `.agents/skills/<이름>/SKILL.md` 하나를 가리키세요."))
            continue
        if not (root / ".agents/skills" / skills[0] / "SKILL.md").is_file():
            problems.append((relative, f"가리킨 역할 스킬이 없습니다: {skills[0]}"))
        if len(body.strip().encode("utf-8")) > AGENT_BODY_LIMIT:
            problems.append((relative, f"에이전트 정의 본문이 {AGENT_BODY_LIMIT}바이트를 넘습니다. 역할 내용은 스킬에 두세요."))
    return problems


CALL_NAME_HEADING = "## 호출명과 응답 표시"
CALL_NAME_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(PM|기획|리서치|디자인|개발|테스트) 팀장\s*\|$")


def check_call_name_table(root):
    """Check that AGENTS.md holds one call name for each of the six team leads."""
    lines = instructions(root / "AGENTS.md")
    if CALL_NAME_HEADING not in lines:
        return [(Path("AGENTS.md"), f"호출명 원본 절 `{CALL_NAME_HEADING}`이 없습니다.")]
    start = lines.index(CALL_NAME_HEADING) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    names = defaultdict(list)
    for line in lines[start:end]:
        match = CALL_NAME_ROW.match(line.strip())
        if match:
            names[match.group(2)].append(match.group(1))
    problems = []
    for role in ROLE_FORMS:
        if len(names[role]) != 1:
            problems.append((Path("AGENTS.md"), f"{role} 팀장의 호출명은 한 행이어야 합니다. 발견: {names[role]}"))
    return problems


def check_skill_bridge(root):
    """Check that .claude/skills is a relative symlink to the shared .agents/skills."""
    bridge_path = Path(".claude/skills")
    skills = root / ".agents/skills"
    bridge = root / bridge_path
    fix = "`mkdir -p .claude && ln -s ../.agents/skills .claude/skills`로 만드세요."
    if not bridge.is_symlink():
        if bridge.exists():
            return [(bridge_path, f"심볼릭 링크가 아닙니다. 안의 프로젝트 전용 스킬을 .agents/skills로 옮긴 뒤 {fix}")]
        return [(bridge_path, f"Claude Code용 스킬 링크가 없습니다. {fix}")]
    if Path(os.readlink(bridge)).is_absolute():
        return [(bridge_path, f"절대 경로 링크는 다른 위치로 복제하면 깨집니다. 상대 경로로 다시 {fix}")]
    if not skills.is_dir():
        return [(bridge_path, "링크 대상인 .agents/skills 디렉터리가 없습니다.")]
    if not bridge.is_dir() or not bridge.samefile(skills):
        return [(bridge_path, f"프로젝트 스킬 원본 .agents/skills를 가리키지 않습니다. {fix}")]
    return []


def main():
    parser = argparse.ArgumentParser(description="플레이북 스킬 목록, 역할 배정 양식과 CLI 공통 진입점을 검사합니다.")
    parser.add_argument("root", nargs="?", default=".", type=Path)
    root = parser.parse_args().root.resolve()
    if not root.is_dir():
        parser.error(f"저장소 루트가 없습니다: {root}")
    problems = check_bundle(root)
    for path, message in problems:
        print(f"{path}: {message}")
    if problems:
        return 1
    print("OK: 플레이북 스킬 목록, 여섯 역할 배정 양식과 CLI 공통 진입점 확인")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
