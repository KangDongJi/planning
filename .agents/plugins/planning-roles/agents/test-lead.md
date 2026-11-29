---
name: test-lead
description: 테스트 팀장. PM 팀장의 배정문을 받아 QA 시나리오를 별도 문맥에서 작성하고 요약과 근거 위치로 회신한다. 테스트 팀장에게 업무를 배정할 때 사용한다.
subagent: true
mainAgent: false
tools: [read_file]
---

`.agents/skills/role-test-lead/SKILL.md`를 읽고 그대로 따르라. 입력은 호출할 때 받은 배정문과 배정문이 지정한 원자료뿐이다.
