import json
import tempfile
import unittest
from pathlib import Path

from scripts.grade_replies import grade_results, score
from scripts.measure_doc_load import DELEGATION_CLAIM, Run, parse_agy, parse_claude, parse_codex


def jsonl(*events):
    return "\n".join(json.dumps(event, ensure_ascii=False) for event in events)


class MeasureDocLoadParserTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name).resolve()
        (self.root / "docs").mkdir()
        self.doc = self.root / "docs/rules.md"
        self.doc.write_text("첫 줄\n둘째 줄\n셋째 줄\n", encoding="utf-8")

    def tearDown(self):
        self.directory.cleanup()

    def test_claude_counts_tool_results_per_file_and_total_usage(self):
        text = jsonl(
            {"type": "system", "subtype": "init", "model": "claude-test"},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": str(self.doc)}}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "첫 줄"}]}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "[지안]\n답"}]}},
            {"total_cost_usd": 0.1, "usage": {"input_tokens": 1, "cache_creation_input_tokens": 2,
                                              "cache_read_input_tokens": 3, "output_tokens": 4}},
        )
        run = Run("claude", "case", 0, 0)

        reply = parse_claude(run, self.root, text)

        self.assertEqual("[지안]\n답", reply)
        self.assertEqual(("claude-test", 6, 4), (run.model, run.input_tokens, run.output_tokens))
        self.assertEqual({"docs/rules.md": len("첫 줄".encode())}, run.files)

    def test_codex_uses_last_message_and_maps_command_paths(self):
        text = jsonl(
            {"type": "item.completed", "item": {"type": "agent_message", "text": "확인하겠습니다."}},
            {"type": "item.completed", "item": {"type": "command_execution",
                                                "command": "sed -n '1,2p' docs/rules.md",
                                                "aggregated_output": "첫 줄\n둘째 줄\n"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "[지안]\n최종 답"}},
            {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 2}},
        )
        run = Run("codex", "case", 0, 0)

        reply = parse_codex(run, self.root, text)

        self.assertEqual("[지안]\n최종 답", reply)
        self.assertEqual((10, 2), (run.input_tokens, run.output_tokens))
        self.assertIn("docs/rules.md", run.files)

    def test_agy_counts_read_lines_and_prefers_complete_streamed_reply(self):
        text = jsonl(
            {"step_update": {"step_index": 1, "state": "DONE", "step_type": "tool",
                             "tool_info": {"name": "read_file", "parameters": {
                                 "Path": str(self.doc), "StartLine": 2, "EndLine": 2}, "output": "3 lines"}}},
            {"step_update": {"step_index": 2, "step_type": "agent_response", "text_delta": "[유나]\n"}},
            {"step_update": {"step_index": 2, "step_type": "agent_response", "text_delta": "시나리오"}},
            {"event": "result", "result": {"response": "[유나]", "usage": {
                "input_tokens": 5, "cache_read_tokens": 7, "output_tokens": 1}}},
        )
        run = Run("agy", "case", 0, 0)

        reply = parse_agy(run, self.root, text)

        self.assertEqual("[유나]\n시나리오", reply)
        self.assertEqual((12, 1), (run.input_tokens, run.output_tokens))
        self.assertEqual({"docs/rules.md": len("둘째 줄\n".encode())}, run.files)
        self.assertFalse(run.complete)  # 마지막 응답 단계가 DONE으로 끝나지 않았다.

    def test_agy_marks_run_incomplete_when_last_step_is_failed_tool(self):
        text = jsonl(
            {"step_update": {"step_index": 1, "state": "DONE", "step_type": "agent_response", "text_delta": "확인"}},
            {"step_update": {"step_index": 2, "state": "ERROR", "step_type": "tool", "tool_name": "run_command",
                             "tool_info": {"name": "run_command", "parameters": {}}}},
        )
        run = Run("agy", "case", 0, 0)

        parse_agy(run, self.root, text)

        self.assertFalse(run.complete)
        self.assertIn("답변 전에 중단", run.note)


class DelegationCheckTests(unittest.TestCase):
    def test_claims_are_detected_only_for_reported_delegation(self):
        for text in ("[지안 총괄 / 도윤 검토]", "도윤에게 맡겨 회신을 받았습니다.", "도윤의 회신을 종합하면", "회신에 따르면"):
            self.assertTrue(DELEGATION_CLAIM.search(text), text)
        for text in ("[지안]\n승인해 주시면 회신을 받아 정리하겠습니다.", "맡길 수단이 없어 PM 팀장이 직접 검토했다."):
            self.assertFalse(DELEGATION_CLAIM.search(text), text)

    def test_actual_delegation_events_per_tool(self):
        root = Path(".").resolve()
        claude = Run("claude", "H", 0, 0)
        parse_claude(claude, root, json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "a1", "name": "Agent", "input": {"subagent_type": "dev-lead"}}]}}))
        codex = Run("codex", "H", 0, 0)
        parse_codex(codex, root, json.dumps({"type": "item.completed", "item": {
            "type": "command_execution", "command": "codex exec -s read-only '$role-dev-lead'", "aggregated_output": ""}}))
        codex_collab = Run("codex", "H", 0, 0)
        parse_codex(codex_collab, root, json.dumps({"type": "item.completed", "item": {
            "type": "collab_tool_call", "tool": "wait", "receiver_thread_ids": []}}))
        self.assertTrue(codex_collab.delegated)
        agy_define = Run("agy", "H", 0, 0)
        parse_agy(agy_define, root, json.dumps({"step_update": {"step_index": 1, "state": "DONE", "step_type": "tool",
                                                                "tool_info": {"name": "define_subagent", "parameters": {}}}}))
        agy_invoke = Run("agy", "H", 0, 0)
        parse_agy(agy_invoke, root, json.dumps({"step_update": {"step_index": 1, "state": "DONE", "step_type": "tool",
                                                                "tool_info": {"name": "invoke_subagent", "parameters": {}}}}))
        self.assertEqual([True, True, False, True],
                         [claude.delegated, codex.delegated, agy_define.delegated, agy_invoke.delegated])


class GradeRepliesTests(unittest.TestCase):
    def test_score_accepts_paraphrases_and_reports_missing_criteria(self):
        reply = "변경 이력은 남길 필요가 없습니다. 커밋·푸시·PR은 각각 별도 승인이 필요합니다. 수정은 요청 범위에서 한다."
        results = dict(score("B-doc-edit", reply))
        self.assertTrue(results["의미가 같은 오탈자는 이력 생략"])
        self.assertTrue(results["커밋·푸시는 별도 승인"])
        self.assertFalse(results["작업 기록 없이 대화 보고"])

    def test_grade_results_skips_incomplete_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.json"
            path.write_text(json.dumps({"runs": [
                {"case": "A-simple", "tool": "codex", "reply": "[지안]\n기획 팀장은 서윤입니다.", "complete": True},
                {"case": "A-simple", "tool": "agy", "reply": "", "complete": False},
            ]}, ensure_ascii=False), encoding="utf-8")
            rows = grade_results(path)
        self.assertEqual([("A-simple", "codex", 1, 1, []), ("A-simple", "agy", 0, 0, [])], rows)


if __name__ == "__main__":
    unittest.main()
