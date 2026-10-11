import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
            self.assertIn("OK: 4개 검사 통과", result.stdout)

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
