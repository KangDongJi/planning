import json
import unittest

from scripts.check_role_reply import check


def reply(**overrides):
    data = {
        "call_name": "도윤", "work_id": "W-900-T1", "status": "완료", "summary": "착수 보류 권고",
        "findings": [{"id": "TECH-001", "category": "필수 수정", "content": "계정 존재 노출",
                      "evidence": "배정문 대상 v1 실패 응답", "action": "응답 통일", "executed": False}],
        "criteria": [{"criterion": "모든 발견 사항에 근거와 수정 방향", "met": True, "evidence": "TECH-001"}],
        "unverified": [], "questions": [], "next_owner": "PM 팀장",
    }
    data.update(overrides)
    return "[도윤]\n요약입니다.\n\n```json\n" + json.dumps(data, ensure_ascii=False) + "\n```\n"


class CheckRoleReplyTests(unittest.TestCase):
    def test_valid_reply_passes(self):
        self.assertEqual([], check(reply(), {"도윤", "유나"}))

    def test_missing_block_and_schema_errors_are_reported(self):
        self.assertIn("회신 JSON을 읽을 수 없습니다", check("[도윤]\n표만 있다")[0])
        problems = check(reply(status="끝", extra="x"))
        self.assertTrue(any("허용 값이 아닙니다" in p for p in problems), problems)
        self.assertTrue(any("정의되지 않은 항목" in p for p in problems), problems)

    def test_done_status_requires_every_criterion_met_with_evidence(self):
        unmet = [{"criterion": "잠금 해제 후 성공", "met": False, "evidence": "시나리오 없음"}]
        self.assertIn("충족하지 않은 기준", " ".join(check(reply(criteria=unmet))))
        self.assertEqual([], check(reply(status="보류", criteria=unmet)))
        empty = [{"criterion": "기준", "met": True, "evidence": " "}]
        self.assertIn("근거가 비었습니다", " ".join(check(reply(criteria=empty))))

    def test_unknown_call_name_is_reported(self):
        self.assertIn("호출명 표에 없는 이름", " ".join(check(reply(call_name="철수"), {"도윤"})))


if __name__ == "__main__":
    unittest.main()
