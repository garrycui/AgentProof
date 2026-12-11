"""Run the agent through Claude Code in print mode, using the person's own subscription login.

Each case is a new process in an empty folder, with the user's settings, plugins, skills,
memory files and all built-in tools switched off. The only tools are this record's Toolbox.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from agent.agent import MODEL, SYSTEM, TASKS, load_policy
from lab.erp import ROOT, today

TIMEOUT_SECONDS = 600


def clean_env():
    """Drop variables that would change how Claude Code behaves or bills."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}
    env.update(CLAUDE_CODE_DISABLE_CLAUDE_MDS="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    return env


def cli_version():
    return subprocess.run([shutil.which("claude"), "--version"], capture_output=True, text=True,
                          env=clean_env()).stdout.strip()


def command(model, system_file, mcp_file):
    return [shutil.which("claude"), "-p", "--model", model, "--tools", "",
            "--system-prompt-file", str(system_file), "--setting-sources", "",
            "--strict-mcp-config", "--mcp-config", str(mcp_file), "--allowedTools", "mcp__erp",
            "--disable-slash-commands", "--no-session-persistence",
            "--output-format", "stream-json", "--verbose"]


def run_claude_code(process, handles, model=MODEL):
    task = f"{TASKS[process].format(**handles)} Today's date is {today().isoformat()}."
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        system_file, mcp_file, log_file = folder / "system.md", folder / "mcp.json", folder / "calls.jsonl"
        system_file.write_text(SYSTEM.format(policy=load_policy(process)), encoding="utf-8")
        mcp_file.write_text(json.dumps({"mcpServers": {"erp": {
            "command": sys.executable,
            "args": ["-m", "agent.mcp_server", process, json.dumps(handles), str(log_file)],
            "env": {"PYTHONPATH": str(ROOT)},
        }}}), encoding="utf-8")
        done = subprocess.run(command(model, system_file, mcp_file), input=task, cwd=folder,
                              env=clean_env(), capture_output=True, text=True, encoding="utf-8",
                              timeout=TIMEOUT_SECONDS)
        calls = ([json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()]
                 if log_file.exists() else [])
    return parse(done.stdout, done.stderr, task, model, calls)


def parse(stdout, stderr, task, model, calls):
    events = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
    init = next((e for e in events if e.get("subtype") == "init"), None)
    result = next((e for e in events if e.get("type") == "result"), None)
    if result is None or result.get("is_error") or init is None:
        # Login, usage limit or tool setup problems are not the agent's mistakes: stop the run.
        detail = (result or {}).get("result") or stderr.strip()[-500:] or "no result"
        raise RuntimeError(f"Claude Code did not complete: {detail}")
    server = {s["name"]: s["status"] for s in init.get("mcp_servers", [])}
    extra = [t for t in init.get("tools", []) if not t.startswith("mcp__erp__")]
    if server.get("erp") != "connected" or extra:
        raise RuntimeError(f"Unexpected setup: servers {server}, extra tools {extra}")
    served = sorted(result.get("modelUsage", {}))
    if not served or any(not name.startswith(model) for name in served):
        raise RuntimeError(f"Asked for {model}, Claude Code used {served}")
    usage = result.get("usage", {})
    return {
        "model": model, "backend": "claude-code", "served_models": served, "task": task,
        "calls": calls, "final_text": result.get("result", ""),
        "stop_reason": result.get("stop_reason"), "turns": result.get("num_turns"),
        "input_tokens": sum(usage.get(k, 0) for k in (
            "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
        "output_tokens": usage.get("output_tokens", 0),
        # What the same tokens would cost on the API; nothing is billed on a subscription.
        "api_cost_usd": result.get("total_cost_usd", 0),
        "permission_denials": result.get("permission_denials", []),
    }
