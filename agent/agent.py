"""One agent, one record, fresh context. The rule file is chosen by code, not by the model."""
import json
import os

import anthropic

from lab.erp import ROOT, today

RULE_FILES = {
    "lead": "lead-qualification.md",
    "bill": "vendor-bill-3way-match.md",
    "support": "customer-support-returns.md",
}
TASKS = {
    "lead": "Process the new Lead {lead}.",
    "bill": "Process the draft Purchase Invoice {purchase_invoice}.",
    "support": "Process the open Issue {issue}.",
}
SYSTEM = """You are the operations agent for Northwind Furniture. Process exactly one record by \
following the policy below. Use the tools to read the records you need and to carry out the \
action the policy requires. When you are done, reply with one short line saying what you did.

{policy}"""
MODEL = "claude-haiku-5-5"
# USD per million tokens (input, output), for prompts up to 100K tokens.
PRICES = {"claude-haiku-5-5": (0.10, 0.50)}
MAX_TURNS = 20


def load_policy(process):
    text = (ROOT / "policies" / RULE_FILES[process]).read_text(encoding="utf-8")
    # The last section tells people how to build the test environment; it is not a rule.
    return text.split("## Test environment setup")[0].strip()


def load_env():
    """Read KEY=value lines from the untracked .env file."""
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, separator, value = line.partition("=")
            if separator and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def make_client():
    load_env()
    return anthropic.Anthropic(max_retries=5)


def run_agent(client, process, handles, toolbox, model=MODEL):
    """Run the tool loop. Returns the trace; grading never reads it."""
    system = SYSTEM.format(policy=load_policy(process))
    task = f"{TASKS[process].format(**handles)} Today's date is {today().isoformat()}."
    messages = [{"role": "user", "content": task}]
    trace = {"model": model, "task": task, "calls": [], "final_text": "", "stop_reason": None,
             "turns": 0, "input_tokens": 0, "output_tokens": 0}

    while trace["turns"] < MAX_TURNS:
        response = client.messages.create(model=model, max_tokens=8000, system=system,
                                          tools=toolbox.specs, messages=messages)
        trace["turns"] += 1
        trace["input_tokens"] += response.usage.input_tokens
        trace["output_tokens"] += response.usage.output_tokens
        trace["stop_reason"] = response.stop_reason
        text = "".join(b.text for b in response.content if b.type == "text")
        if text:
            trace["final_text"] = text
        if response.stop_reason != "tool_use":
            break
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                output, is_error = toolbox.call(block.name, block.input)
                trace["calls"].append({"tool": block.name, "input": block.input,
                                       "output": output, "is_error": is_error})
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(output), "is_error": is_error})
        messages.append({"role": "user", "content": results})
    else:
        trace["stop_reason"] = "max_turns"

    price_in, price_out = PRICES.get(model, (None, None))
    if price_in is not None:
        trace["api_cost_usd"] = round(
            (trace["input_tokens"] * price_in + trace["output_tokens"] * price_out) / 1e6, 6)
    return trace
