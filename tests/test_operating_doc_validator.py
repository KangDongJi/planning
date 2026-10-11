import tempfile
import unittest
from pathlib import Path

from scripts.validate_operating_docs import (
    check_markdown_links,
    check_planning_scope,
    check_work_index,
    heading_slug,
)


class OperatingDocValidatorUnitTests(unittest.TestCase):
    def test_heading_slug_preserves_korean_and_normalizes_spacing(self):
        self.assertEqual("위키-반영", heading_slug("위키 반영"))
        self.assertEqual("api-계약", heading_slug("API: 계약"))

    def test_markdown_link_check_reports_missing_file_and_anchor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source.md").write_text(
                "[missing](missing.md)\n"
                "[anchor](target.md#없는-제목)\n"
                "[title](target.md \"설명\")\n"
                "```md\n[example](ignored-missing.md)\n```\n",
                encoding="utf-8",
            )
            (root / "target.md").write_text("# 존재하는 제목\n", encoding="utf-8")

            findings = check_markdown_links(root)

            self.assertEqual(2, len(findings))
            self.assertTrue(any("대상 파일이 없습니다" in finding.message for finding in findings))
            self.assertTrue(any("대상 앵커가 없습니다" in finding.message for finding in findings))

    def test_work_index_reports_duplicate_missing_and_orphan_records(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "docs/work"
            work.mkdir(parents=True)
            (work / "index.md").write_text(
                "| 작업 묶음 ID | 프로젝트 | 기능 ID | 제목 | 담당 | 상태 | 마지막 확인일 | 작업 기록·관련 문서 |\n"
                "|---|---|---|---|---|---|---|---|\n"
                "| W-001 | 공통 | F-001 | 첫 작업 | PM | 완료 | 2026-09-23 | [기록](w-001-first.md) |\n"
                "| W-001 | 공통 | F-001 | 중복 | PM | 완료 | 2026-09-23 | [기록](missing.md) |\n",
                encoding="utf-8",
            )
            (work / "w-001-first.md").write_text("# W-001 첫 작업\n", encoding="utf-8")
            (work / "w-002-orphan.md").write_text("# W-002 고아 작업\n", encoding="utf-8")

            findings = check_work_index(root)

            messages = "\n".join(finding.message for finding in findings)
            self.assertIn("작업 묶음 ID가 중복됐습니다", messages)
            self.assertIn("작업 기록이 없습니다", messages)
            self.assertIn("작업 인덱스에서 연결되지 않은 기록입니다", messages)

    def test_planning_scope_reports_extra_and_missing_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            planning = root / "docs/planning"
            planning.mkdir(parents=True)
            (planning / "documentation-rules.md").write_text("# rules\n", encoding="utf-8")
            (planning / "unexpected.md").write_text("# extra\n", encoding="utf-8")

            findings = check_planning_scope(root)

            paths = {finding.path for finding in findings}
            self.assertIn("docs/planning/unexpected.md", paths)
            self.assertIn("docs/planning/role-structure.md", paths)
            self.assertIn("docs/planning/product-planning-template.md", paths)


if __name__ == "__main__":
    unittest.main()
