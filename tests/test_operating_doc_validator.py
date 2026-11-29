import tempfile
import unittest
from pathlib import Path

from scripts.validate_operating_docs import (
    check_markdown_links,
    check_planning_scope,
    check_test_records,
    check_work_index,
    heading_slug,
)


def write_index(root: Path, rows: str) -> None:
    work = root / "docs/work"
    work.mkdir(parents=True, exist_ok=True)
    (work / "index.md").write_text(
        "| 작업 묶음 ID | 프로젝트 | 기능 ID | 제목 | 담당 | 상태 | 마지막 확인일 | 작업 기록·관련 문서 |\n"
        "|---|---|---|---|---|---|---|---|\n" + rows, encoding="utf-8")


class OperatingDocValidatorUnitTests(unittest.TestCase):
    def test_work_record_status_must_match_index_and_new_records_need_standard_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_index(root,
                "| W-021 | 공통 | 적용 제외 | 이전 형식 | PM | 완료 | 2026-11-29 | [기록](w-021-old.md) |\n"
                "| W-027 | 공통 | 적용 제외 | 새 형식 | PM | 진행 중 | 2026-11-29 | [기록](w-027-new.md) |\n")
            (root / "docs/work/w-021-old.md").write_text("# W-021 이전\n\n- 작업 상태: 완료(커밋 대기)\n", encoding="utf-8")
            (root / "docs/work/w-027-new.md").write_text("# W-027 새\n\n## 범위와 승인\n\n- 작업 상태: 완료\n", encoding="utf-8")

            messages = [finding.message for finding in check_work_index(root)]

            self.assertEqual(2, len(messages), messages)
            self.assertIn("작업 상태 '완료'가 작업 목록의 '진행 중'와 다릅니다", messages)
            self.assertIn("표준 형식의 절이 없습니다: ## 작업 장부, ## 진행, ## 상태와 확인", messages)

    def test_test_records_report_duplicate_and_unknown_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs/test").mkdir(parents=True)
            (root / "docs/test/test-scenarios.md").write_text(
                "| 테스트 ID | 유형 |\n|---|---|\n| TEST-001 | 단위 |\n| TEST-001 | 단위 |\n", encoding="utf-8")
            (root / "docs/test/test-results.md").write_text(
                "| 테스트 결과 ID | 테스트 ID | 결과 |\n|---|---|---|\n"
                "| TR-001 | TEST-001 | 통과 |\n| TR-001 | TEST-009 | 통과 |\n\n"
                "| 사례 | 내용 |\n|---|---|\n| TR-002 · A | TEST-777은 참조 열이 아니다 |\n", encoding="utf-8")

            messages = [finding.message for finding in check_test_records(root)]

            self.assertEqual(3, len(messages), messages)
            self.assertIn("테스트 ID가 중복됐습니다: TEST-001", messages)
            self.assertIn("테스트 결과 ID가 중복됐습니다: TR-001", messages)
            self.assertIn("없는 테스트 ID를 참조합니다: TEST-009", messages)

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
