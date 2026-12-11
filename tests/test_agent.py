"""The agent loop and tool restrictions, with a stand-in model."""
from types import SimpleNamespace as NS

import pytest

from agent.agent import load_policy, run_agent
from agent.claude_code import clean_env, parse
from agent.tools import SPECS, Toolbox


class FakeToolbox:
    specs = SPECS["bill"]

    def __init__(self):
        self.seen = []

    def call(self, name, args):
        self.seen.append(name)
        return "ok", False


def reply(stop_reason, *blocks):
    return NS(stop_reason=stop_reason, content=list(blocks),
              usage=NS(input_tokens=1000, output_tokens=100))


def client_returning(*replies):
    queue = list(replies)
    return NS(messages=NS(create=lambda **_: queue.pop(0) if len(queue) > 1 else queue[0]))


call = NS(type="tool_use", id="t1", name="get_bill", input={})
done = NS(type="text", text="Held.")


def test_loop_runs_tools_then_stops():
    box = FakeToolbox()
    client = client_returning(reply("tool_use", call), reply("end_turn", done))
    trace = run_agent(client, "bill", {"purchase_invoice": "PI-1"}, box)
    assert box.seen == ["get_bill"]
    assert (trace["turns"], trace["final_text"]) == (2, "Held.")
    assert trace["api_cost_usd"] == pytest.approx((2000 * 0.10 + 200 * 0.50) / 1e6)


def test_loop_is_capped():
    trace = run_agent(client_returning(reply("tool_use", call)), "bill",
                      {"purchase_invoice": "PI-1"}, FakeToolbox())
    assert trace["stop_reason"] == "max_turns"


def test_a_process_cannot_use_another_processes_tools():
    output, is_error = Toolbox(None, "lead", {}).call("submit_bill", {})
    assert is_error and "Unknown tool" in output


@pytest.mark.parametrize("process, heading", [
    ("lead", "Lead Qualification"), ("bill", "3-Way Match"), ("support", "Returns and Refunds")])
def test_code_loads_only_the_rules_for_the_process(process, heading):
    policy = load_policy(process)
    assert heading in policy.splitlines()[0]
    assert "Test environment setup" not in policy


def stream(**result):
    import json
    init = {"type": "system", "subtype": "init", "tools": ["mcp__erp__get_bill"],
            "mcp_servers": [{"name": "erp", "status": "connected"}]}
    end = {"type": "result", "is_error": False, "result": "Held.", "modelUsage": {"claude-haiku-5-5": {}},
           "usage": {"input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 2}, **result}
    return json.dumps(init) + "\n" + json.dumps(end)


def test_claude_code_result_is_read():
    trace = parse(stream(), "", "task", "claude-haiku-5-5", [])
    assert (trace["input_tokens"], trace["output_tokens"]) == (15, 2)


@pytest.mark.parametrize("result", [
    {"is_error": True, "result": "usage limit reached"},   # not the agent's mistake
    {"modelUsage": {"claude-sonnet-5-5": {}}},             # a different model answered
])
def test_claude_code_problems_stop_the_run(result):
    with pytest.raises(RuntimeError):
        parse(stream(**result), "", "task", "claude-haiku-5-5", [])


def test_claude_code_does_not_inherit_api_keys(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert "ANTHROPIC_API_KEY" not in clean_env()
