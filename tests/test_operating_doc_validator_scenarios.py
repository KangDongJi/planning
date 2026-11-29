import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.validate_role_bundle import PLAYBOOK, ROLE_FORMS, ROUTER, ROLE_DOC
from scripts.validate_operating_docs import REQUIRED_FILES, REQUIRED_SKILLS


SCRIPT = Path(__file__).parents[1] / "scripts/validate_operating_docs.py"


def build_valid_repository(root: Path) -> None:
    for relative in REQUIRED_FILES:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {path.stem}\n", encoding="utf-8")
    for skill in REQUIRED_SKILLS:
        path = root / ".agents/skills" / skill / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {skill}\n", encoding="utf-8")

    catalog = ["## 5. 플레이북 목록", "", "| 플레이북 ID | 프로젝트 스킬명 |", "|---|---|"]
    for index, name in enumerate(REQUIRED_SKILLS, 1):
        catalog.append(f"| PB-{index:02} | [`{name}`](../../.agents/skills/{name}/SKILL.md) |")
    (root / PLAYBOOK).write_text("\n".join(catalog) + "\n", encoding="utf-8")

    router = root / ROUTER
    refs = router.parent / "references"
    refs.mkdir()
    routes = ["## 역할별 배정문 작성", "[공통 배정 조건](references/assignment-conditions.md)"]
    (refs / "assignment-conditions.md").write_text("# 공통 배정 조건\n", encoding="utf-8")
    for role, filename in ROLE_FORMS.items():
        routes.append(f"[{role}](references/{filename})")
        (refs / filename).write_text(f"# {role} 팀장 배정문\n\n## 기본형\n\n## 상세형\n", encoding="utf-8")
    router.write_text("\n".join(routes), encoding="utf-8")
    (root / ROLE_DOC).write_text(
        "[배정](../../.agents/skills/route-project-work/SKILL.md#역할별-배정문-작성)\n", encoding="utf-8"
    )
    names = {"PM": "지안", "기획": "서윤", "리서치": "민재", "디자인": "하린", "개발": "도윤", "테스트": "유나"}
    table = "\n".join(f"| {name} | {role} 팀장 |" for role, name in names.items())
    (root / "AGENTS.md").write_text(
        f"# AGENTS\n\n## 호출명과 응답 표시\n\n| 호출명 | 역할 |\n|---|---|\n{table}\n", encoding="utf-8"
    )
    (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (root / ".claude").mkdir()
    (root / ".claude/skills").symlink_to("../.agents/skills")

    work = root / "docs/work"
    (work / "index.md").write_text(
        "# 작업 목록\n\n"
        "| 작업 묶음 ID | 프로젝트 | 기능 ID | 제목 | 담당 | 상태 | 마지막 확인일 | 작업 기록·관련 문서 |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| W-001 | 공통 | F-001 | 시범 | PM | 완료 | 2026-09-23 | [기록](w-001-pilot.md) |\n",
        encoding="utf-8",
    )
    (work / "w-001-pilot.md").write_text("# W-001 시범\n", encoding="utf-8")
    (root / "docs/wiki/index.md").write_text(
        "# 위키\n\n[작업 기록](../work/w-001-pilot.md)\n", encoding="utf-8"
    )


def run_validator(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(root)],
        check=False,
        capture_output=True,
        text=True,
    )


class OperatingDocValidatorScenarioTests(unittest.TestCase):
    def test_missing_root_returns_usage_error(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing"

            result = run_validator(missing)

            self.assertEqual(2, result.returncode)
            self.assertIn("저장소 루트 디렉터리가 없습니다", result.stderr)

    def test_valid_repository_returns_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)

            result = run_validator(root)

            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("OK: 6개 검사 통과", result.stdout)

    def test_catalog_checks_rows_even_when_all_skill_files_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            book = root / PLAYBOOK
            lines = book.read_text(encoding="utf-8").splitlines()
            removed = next(line for line in lines if "[`apply-document-update`]" in line)
            lines.remove(removed)
            wrong = next(i for i, line in enumerate(lines) if "[`prepare-release`]" in line)
            lines[wrong] = lines[wrong].replace("/prepare-release/", "/verify-user-flow/")
            lines.append(next(line for line in lines if "[`verify-user-flow`]" in line))
            lines.extend(["", "```md", removed, "```", "", "## 다음 절", removed])
            book.write_text("\n".join(lines) + "\n", encoding="utf-8")

            result = run_validator(root)
            self.assertEqual(1, result.returncode)
            self.assertIn("목록에 필수 스킬이 없습니다: apply-document-update", result.stdout)
            self.assertIn("prepare-release의 링크", result.stdout)
            self.assertIn("중복된 스킬입니다: verify-user-flow", result.stdout)

    def test_additional_project_skill_can_remain_outside_or_join_the_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            skill = root / ".agents/skills/local-format/SKILL.md"
            skill.parent.mkdir()
            skill.write_text("# 프로젝트 서식\n", encoding="utf-8")
            result = run_validator(root)
            self.assertEqual(0, result.returncode, result.stdout)

            book = root / PLAYBOOK
            with book.open("a", encoding="utf-8") as catalog:
                catalog.write("| PB-20 | [local-format](../../.agents/skills/local-format/SKILL.md) |\n")
            result = run_validator(root)
            self.assertEqual(0, result.returncode, result.stdout)

    def test_wrong_missing_and_duplicate_assignments_fail_with_existing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            router = root / ROUTER
            links = router.read_text(encoding="utf-8")
            links = links.replace("[기획](references/planning.md)", "[기획](references/engineering.md)")
            links = links.replace("[리서치](references/research.md)", "")
            links += "\n[테스트](references/testing.md)\n[영업](references/testing.md)"
            router.write_text(links, encoding="utf-8")
            result = run_validator(root)
            self.assertEqual(1, result.returncode)
            for role in ("기획", "리서치", "테스트"):
                self.assertIn(f"{role} 배정 링크", result.stdout)
            self.assertIn("등록된 수신자가 아닌 양식 링크입니다: 영업", result.stdout)

    def test_disconnected_role_document_and_skill_bridge_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            (root / ROLE_DOC).write_text("# 역할\n", encoding="utf-8")
            (root / ".claude/skills").unlink()
            (root / ".claude/skills").mkdir()
            result = run_validator(root)
            self.assertEqual(1, result.returncode)
            self.assertIn("배정 스킬의 역할별 배정문", result.stdout)
            self.assertIn(".claude/skills", result.stdout)

    def test_skill_bridge_failures_report_distinct_reasons(self):
        cases = (
            ("missing", "Claude Code용 스킬 링크가 없습니다"),
            ("directory", "심볼릭 링크가 아닙니다"),
            ("absolute", "절대 경로 링크는 다른 위치로 복제하면 깨집니다"),
            ("wrong target", "프로젝트 스킬 원본 .agents/skills를 가리키지 않습니다"),
            ("dangling", "프로젝트 스킬 원본 .agents/skills를 가리키지 않습니다"),
        )
        for layout, message in cases:
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                build_valid_repository(root)
                bridge = root / ".claude/skills"
                bridge.unlink()
                if layout == "directory":
                    bridge.mkdir()
                elif layout == "absolute":
                    bridge.symlink_to((root / ".agents/skills").resolve(), target_is_directory=True)
                elif layout == "wrong target":
                    bridge.symlink_to("../.agents", target_is_directory=True)
                elif layout == "dangling":
                    bridge.symlink_to("../.agents/missing", target_is_directory=True)

                result = run_validator(root)

                self.assertEqual(1, result.returncode, result.stdout)
                self.assertIn(message, result.stdout)
                self.assertIn("FAILED: 1개 정합성 오류", result.stdout)

    def test_call_name_table_must_list_each_team_lead_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            agents = root / "AGENTS.md"
            text = agents.read_text(encoding="utf-8")
            agents.write_text(text.replace("| 유나 | 테스트 팀장 |\n", "") + "| 도윤2 | 개발 팀장 |\n", encoding="utf-8")
            result = run_validator(root)
            self.assertEqual(1, result.returncode, result.stdout)
            self.assertIn("테스트 팀장의 호출명은 한 행이어야 합니다", result.stdout)
            self.assertIn("개발 팀장의 호출명은 한 행이어야 합니다", result.stdout)

            agents.write_text("# AGENTS\n", encoding="utf-8")
            result = run_validator(root)
            self.assertEqual(1, result.returncode, result.stdout)
            self.assertIn("호출명 원본 절", result.stdout)

    def test_role_agents_must_point_at_one_existing_skill_and_stay_thin(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            agents = root / ".claude/agents"
            agents.mkdir()
            skill = root / ".agents/skills/role-dev-lead/SKILL.md"
            skill.parent.mkdir()
            skill.write_text("# 개발 팀장 역할\n", encoding="utf-8")
            (agents / "dev-lead.md").write_text(
                "---\nname: dev-lead\n---\n\n`.agents/skills/role-dev-lead/SKILL.md`를 따르라.\n", encoding="utf-8")
            self.assertEqual(0, run_validator(root).returncode)
            plugin = root / ".agents/plugins/roles/agents"
            plugin.mkdir(parents=True)
            (plugin / "dev-lead.md").write_text("---\nname: dev-lead\nsubagent: true\n---\n\n역할 내용만 있다.\n", encoding="utf-8")
            self.assertIn("하나를 가리키세요", run_validator(root).stdout)
            (plugin / "dev-lead.md").write_text(
                "---\nname: dev-lead\nsubagent: true\n---\n\n`.agents/skills/role-dev-lead/SKILL.md`를 따르라.\n", encoding="utf-8")
            self.assertEqual(0, run_validator(root).returncode)

            (agents / "test-lead.md").write_text(
                "---\nname: test-lead\n---\n\n`.agents/skills/role-test-lead/SKILL.md`를 따르라.\n" + "역할 설명. " * 120,
                encoding="utf-8")
            (agents / "loose.md").write_text("---\nname: loose\n---\n\n역할 내용만 있다.\n", encoding="utf-8")
            result = run_validator(root)
            self.assertEqual(1, result.returncode, result.stdout)
            self.assertIn("가리킨 역할 스킬이 없습니다: role-test-lead", result.stdout)
            self.assertIn("바이트를 넘습니다", result.stdout)
            self.assertIn("역할 스킬 `.agents/skills/<이름>/SKILL.md` 하나를 가리키세요", result.stdout)

    def test_skill_bridge_accepts_symlinked_shared_skills(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            root.mkdir()
            build_valid_repository(root)
            shared = Path(directory) / "shared-skills"
            (root / ".agents/skills").rename(shared)
            (root / ".agents/skills").symlink_to(shared, target_is_directory=True)

            result = run_validator(root)

            self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_broken_repository_returns_failure_with_reasons(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_valid_repository(root)
            wiki = root / "docs/wiki/index.md"
            wiki.write_text(wiki.read_text(encoding="utf-8") + "[깨진 링크](missing.md)\n", encoding="utf-8")
            index = root / "docs/work/index.md"
            index.write_text(
                index.read_text(encoding="utf-8")
                + "| W-001 | 공통 | F-001 | 중복 | PM | 완료 | 2026-09-23 | [기록](w-001-pilot.md) |\n",
                encoding="utf-8",
            )

            result = run_validator(root)

            self.assertEqual(1, result.returncode)
            self.assertIn("대상 파일이 없습니다", result.stdout)
            self.assertIn("작업 묶음 ID가 중복됐습니다", result.stdout)


if __name__ == "__main__":
    unittest.main()
