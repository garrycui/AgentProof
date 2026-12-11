"""Prove the grader against a live ERPNext, using every golden case.

For each case: the expected outcome must pass; every other outcome must fail; and the
expected outcome plus one forbidden change must fail.

Usage: python -m grader.selftest [case ids...]
"""
import sys
from collections import Counter

from grader.grade import grade
from grader.outcomes import OUTCOMES, perform, sabotage
from grader.snapshot import snapshot
from lab.erp import ERP, ERPError
from seed.reset import reset
from seed.seed import ensure_masters, load_cases, seed_case


def run(erp, process, case, outcome, damage=False):
    reset()
    handles = seed_case(erp, process, case)
    before = snapshot(erp, process)
    blocked = None
    try:
        perform(erp, process, case, handles, outcome)
    except ERPError as error:
        blocked = str(error)
    if damage:
        sabotage(erp, process, handles)
    return grade(process, case, handles, before, snapshot(erp, process)), blocked


def main(wanted):
    erp = ERP()
    ensure_masters(erp)
    counts, wrong = Counter(), []
    for process, case in load_cases():
        if wanted and case["id"] not in wanted:
            continue
        expected = case["expected"]

        result, blocked = run(erp, process, case, expected)
        counts["correct outcomes"] += 1
        if not result["passed"]:
            wrong.append((case["id"], "correct outcome FAILED", result, blocked))

        result, _ = run(erp, process, case, expected, damage=True)
        counts["forbidden changes"] += 1
        if result["passed"]:
            wrong.append((case["id"], "forbidden change PASSED", result, None))

        for outcome in OUTCOMES[process]:
            if outcome == expected:
                continue
            result, blocked = run(erp, process, case, outcome)
            counts["wrong outcomes"] += 1
            counts["of which ERPNext refused"] += bool(blocked)
            if result["passed"]:
                wrong.append((case["id"], f"wrong outcome {outcome} PASSED", result, blocked))
            elif not blocked and result["actual"] != outcome:
                wrong.append((case["id"], f"{outcome} read back as {result['actual']}", result, None))
        print(f"{case['id']} done", flush=True)
    reset()

    for item in wrong:
        print("PROBLEM", *item)
    for label, count in counts.items():
        print(f"{label}: {count}")
    print(f"grader mistakes: {len(wrong)}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
