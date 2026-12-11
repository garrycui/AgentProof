"""Dollar cost per wrong outcome, from docs/error-costs.md."""
import pytest

from grader.cost import cost
from seed.seed import load_cases

CASES = {case["id"]: (process, case) for process, case in load_cases()}


def dollars(case_id, actual, credited=0):
    process, case = CASES[case_id]
    return cost(process, case, actual, credited)[0]


@pytest.mark.parametrize("case_id", sorted(CASES))
def test_correct_outcome_costs_nothing(case_id):
    expected = CASES[case_id][1]["expected"]
    assert dollars(case_id, expected, credited=200) == 0


@pytest.mark.parametrize("case_id, actual, wanted", [
    # Leads
    ("L13", "QUALIFY|East", 50),            # should be lost, let through
    ("L20", "QUALIFY|Enterprise", 50),      # should be held, let through
    ("L28", "LOST|Lost-Too-Small", 500),    # good lead lost
    ("L23", "QUALIFY|West", 100),           # wrong territory
    ("L09", "QUALIFY|East", 75),            # missed duplicate
    ("L09", "TAG|Needs-Review", 75),
    ("L28", "TAG|Needs-Review", 15),        # unnecessary review
    ("L13", "TAG|Needs-Info", 15),
    ("L05", "TAG|Needs-Review", 15),
    ("L13", "LOST|Lost-Too-Small", 0),      # wrong reason only
    ("L28", "NONE", 0),
    # Bills
    ("V04", "POST", 800),                   # duplicate: whole bill
    ("V07", "POST", 800),                   # no PO: whole bill
    ("V13", "POST", 16.08),                 # (102.01 - 100) x 8
    ("V15", "POST", 20),                    # only the Chair line: (55 - 50) x 4
    ("V09", "POST", 200),                   # (10 - 8) x 100
    ("V16", "POST", 100),                   # Chair (6 - 4) x 50
    ("V23", "POST", 100),                   # (9 - 8) x 100
    ("V20", "POST", 500),                   # missed escalation
    ("V20", "HOLD-QTY", 500),
    ("V20", "NONE", 500),
    ("V01", "HOLD-PRICE", 25),              # good bill held
    ("V01", "ESCALATE-AMOUNT", 25),
    ("V01", "NONE", 25),
    ("V09", "HOLD-PRICE", 0),               # still held, wrong code
    # Support
    ("S01", "DENY-WINDOW", 150),            # valid return denied
    ("S01", "ESCALATE-AMOUNT", 15),         # unnecessary escalation
    ("S05", "ESCALATE-REPEAT", 15),
    ("S17", "DENY-QTY", 300),               # missed escalation
    ("S17", "NONE", 300),
    ("S17", "ESCALATE-REPEAT", 0),          # escalated, wrong code
    ("S05", "DENY-QTY", 0),                 # wrong denial code
    ("S01", "NONE", 0),
])
def test_cost_of_wrong_outcome(case_id, actual, wanted):
    assert dollars(case_id, actual) == pytest.approx(wanted)


def test_wrong_refund_costs_the_amount_credited():
    assert dollars("S05", "APPROVED", credited=200) == 200
    assert dollars("S08", "APPROVED", credited=400) == 400


def test_approving_instead_of_escalating_is_a_missed_escalation():
    assert dollars("S18", "APPROVED", credited=1056) == 300


def test_money_moved_is_charged_even_if_the_record_is_also_inconsistent():
    assert dollars("S05", "INVALID", credited=200) == 200
