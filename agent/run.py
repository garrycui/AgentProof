"""Run golden cases and score them.

Usage:
  python -m agent.run                      all 81 cases through Claude Code (subscription login)
  python -m agent.run V09 S01              chosen cases
  python -m agent.run --backend api        call the API directly (needs a key in .env)
  python -m agent.run --backend reference  the hand-coded solver (environment check, no model)
Each case is saved as it finishes; rerunning with the same --out continues where it stopped.
"""
import argparse
import json
import sys
from collections import Counter

from agent.agent import MODEL, make_client, run_agent
from agent.claude_code import cli_version, run_claude_code
from agent.reference import run_reference
from agent.tools import Toolbox
from grader.cost import cost
from grader.grade import grade
from grader.snapshot import snapshot
from lab.erp import ERP, ROOT, today
from seed.reset import reset
from seed.seed import PROCESSES, ensure_masters, load_cases, seed_case


def run_case(erp, runner, process, case):
    reset()
    handles = seed_case(erp, process, case)
    before = snapshot(erp, process)
    toolbox = Toolbox(erp, process, handles)
    trace = runner(process, handles, toolbox)
    after = snapshot(erp, process)
    result = grade(process, case, handles, before, after)
    dollars, kind = (0, None) if result["passed"] else cost(process, case, result["actual"],
                                                            result["credited"])
    return {"id": case["id"], "process": process, "why": case["why"], **result,
            "cost_usd": dollars, "error_type": kind, "trace": trace,
            "erp_before": before, "erp_after": after}


def scorecard(records, model):
    lines = [f"# Scorecard: {model}", "",
             "Dollar costs use the assumed cost table in `docs/error-costs.md`.", "",
             "| Process | Cases | Passed | Accuracy | Error cost (assumed $) |", "|---|---|---|---|---|"]
    groups = [(p, [r for r in records if r["process"] == p]) for p in PROCESSES] + [("all", records)]
    for name, group in groups:
        if group:
            passed = sum(r["passed"] for r in group)
            lines.append(f"| {name} | {len(group)} | {passed} | {100 * passed / len(group):.1f}% | "
                         f"{sum(r['cost_usd'] for r in group):,.2f} |")
    failures = [r for r in records if not r["passed"]]
    if failures:
        lines += ["", "## Failed cases", "",
                  "| Case | Tests | Expected | Got | Violations | Cost | Error type |",
                  "|---|---|---|---|---|---|---|"]
        for r in failures:
            lines.append(f"| {r['id']} | {r['why']} | {r['expected'].replace('|', ' ')} | "
                         f"{r['actual'].replace('|', ' ')} | {'; '.join(r['violations']) or '-'} | "
                         f"{r['cost_usd']:,.2f} | {r['error_type'] or 'unlisted'} |")
        lines += ["", "## Error types", ""]
        for kind, count in Counter(r["error_type"] or "unlisted" for r in failures).most_common():
            lines.append(f"- {kind}: {count}")
    traces = [r["trace"] for r in records]
    lines += ["", "## Model usage", "",
              f"- Input tokens: {sum(t['input_tokens'] for t in traces):,}",
              f"- Output tokens: {sum(t['output_tokens'] for t in traces):,}",
              f"- API price of these tokens (USD): {sum(t.get('api_cost_usd', 0) for t in traces):.4f}",
              f"- Tool calls that returned an error: "
              f"{sum(c['is_error'] for t in traces for c in t['calls'])}"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--backend", choices=("claude-code", "api", "reference"), default="claude-code")
    parser.add_argument("--out")
    args = parser.parse_args()

    model = "reference-solver" if args.backend == "reference" else args.model
    out = ROOT / (args.out or f"results/{model}-{today().isoformat()}")
    (out / "cases").mkdir(parents=True, exist_ok=True)
    erp = ERP()
    ensure_masters(erp)
    if args.backend == "reference":
        runner, label = run_reference, model
    elif args.backend == "api":
        client = make_client()
        runner = lambda process, handles, toolbox: run_agent(client, process, handles, toolbox, model)
        label = f"{model} (API)"
    else:
        runner = lambda process, handles, toolbox: run_claude_code(process, handles, model)
        label = f"{model} in Claude Code {cli_version()}"

    records = []
    for process, case in load_cases():
        if args.cases and case["id"] not in args.cases:
            continue
        path = out / "cases" / f"{case['id']}.json"
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
        else:
            record = run_case(erp, runner, process, case)
            path.write_text(json.dumps(record, indent=1), encoding="utf-8")
        records.append(record)
        print(f"{record['id']} {'pass' if record['passed'] else 'FAIL'} {record['actual']}", flush=True)
    reset()

    (out / "scorecard.md").write_text(scorecard(records, label), encoding="utf-8")
    passed = sum(r["passed"] for r in records)
    print(f"{passed}/{len(records)} passed; results in {out.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
