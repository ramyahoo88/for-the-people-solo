"""Actual52 Memphis fort audit from own-public snapshots and played receipt."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BEFORE = ROOT / "evidence/pass24/public_CSA_after051.json"
AFTER = ROOT / "evidence/pass24/public_CSA_after052.json"
ACTUAL = ROOT / "evidence/pass24/CSA013_actual_receipt.json"
PRECHECK = ROOT / "evidence/pass24/CSA013_Memphis_precheck.json"
OUT = ROOT / "evidence/pass24/CSA013_actual_review.json"


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    wa, wb = json.loads(BEFORE.read_text()), json.loads(AFTER.read_text())
    a, b = wa["view"], wb["view"]
    receipt, precheck = json.loads(ACTUAL.read_text()), json.loads(PRECHECK.read_text())
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    confirm("Both own-public hashes validate and exact precheck051 view used", canonical(a) == wa["public_view_hash"] == precheck["view_hash"] and canonical(b) == wb["public_view_hash"])
    confirm("Frozen choice and every prechecked source/input binding remain unchanged", all(sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in precheck["source_and_input_bindings"].items()))
    confirm("Actual52 implemented receipt names only CSA Memphis fort6.86", receipt["implemented"] is True and receipt["action_id"] == "build-fort-Memphis" and receipt["rule_sections"] == ["4.1E", "6.86"] and receipt["details"]["side"] == "CSA" and receipt["details"]["space"] == "Memphis")
    expected = deepcopy(a["spaces"])
    expected["Memphis"]["fort"] = "CSA"
    confirm("Complete spatial diff is exactly Memphis fort; all infantry/generals/PC/resources stationary", a["spaces"]["Memphis"]["fort"] is None and b["spaces"] == expected)
    expected_forts = deepcopy(a["available_forts"])
    expected_forts["CSA"] -= 1
    confirm("Exactly one available CSA counter consumed1→0; no Union/return-counter mutation", a["available_forts"]["CSA"] == 1 and b["available_forts"] == expected_forts and b["available_forts"]["CSA"] == receipt["details"]["forts_remaining"] == 0 and a["fort_return_track"] == b["fort_return_track"])
    confirm("Actual CSA counterfort count5→6 conserves six current counters", sum(s["fort"] == "CSA" for s in a["spaces"].values()) == 5 and sum(s["fort"] == "CSA" for s in b["spaces"].values()) == 6)
    confirm("Actual positive supply receipt equals independent precheck Memphis source witness", receipt["details"]["supply_checks"] == [{"side": "CSA", "space": "Memphis", "result": precheck["Memphis_positive_LOC"]}])
    hand = list(a["own_hand"])
    confirm("Actual held130 exists exactly once for ordinary OC payment", hand.count(130) == 1)
    hand.remove(130)
    confirm("Exactly130 normal-discarded from own hand3→2, no event removal or replacement", b["own_hand"] == hand and len(a["own_hand"]) == 3 and len(b["own_hand"]) == 2 and b["strategy_discard"] == a["strategy_discard"] + [130] and b["strategy_removed"] == a["strategy_removed"] and b["strategy_draw_count"] == a["strategy_draw_count"] and b["opponent_card_count"] == a["opponent_card_count"])
    confirm("One normal CSA play3→4, Strategy6→7, USA next", a["normal_round"] == {"USA": 3, "CSA": 3} and b["normal_round"] == {"USA": 3, "CSA": 4} and a["strategy_round"] == 6 and b["strategy_round"] == 7 and a["current_side"] == "CSA" and b["current_side"] == "USA")
    allowed = {"spaces", "available_forts", "own_hand", "strategy_discard", "normal_round", "strategy_round", "current_side"}
    unchanged = [k for k in a if k not in allowed]
    confirm("Exactly seven expected public fields changed; every other field identical", set(a) == set(b) and {k for k in a if a[k] != b[k]} == allowed and all(a[k] == b[k] for k in unchanged))
    confirm("No SW, Army, general, cavalry, movement, event, objective or result effect", all(a[k] == b[k] for k in ("sw", "armies", "generals", "cavalry", "capitals", "event_flags", "objectives", "state_control", "border_first_control", "destroyed_resources", "game_over", "result")) and b["sw"] == {"USA": {"value": 99, "direction": "-"}, "CSA": {"value": 97, "direction": "-"}})
    confirm("Actual52 remains normal named1861 Strategy; no retired concept/early ending executed", b["scenario"] == "1861" and b["turn"] == 3 and b["phase"] == "strategy" and b["game_over"] is False and b["result"] is None and b["resolving_cards"] == [])
    files = [BEFORE, AFTER, ACTUAL, PRECHECK, ROOT / "evidence/pass24/CSA013_precheck.py", ROOT / "evidence/pass13/operator_pilot/CSA_013.json"]
    result = {"status": "frozen_actual52_Memphis_fort_own_public_receipt_only", "actual_index": 52,
              "own_public_hash_before": wa["public_view_hash"], "own_public_hash_after": wb["public_view_hash"],
              "checks": checks, "bounded_actual_checks_confirmed": len(checks),
              "actual_effect": {"space": "Memphis", "fort": "CSA", "available_CSA_counters": [1, 0], "existing_infantry": 1, "existing_general": "Polk", "SW_unchanged": b["sw"], "payment": "130OC3 normal discard", "own_hand_counts": [3, 2], "next_side": "USA"},
              "unchanged_own_public_field_names": unchanged,
              "source_and_precheck_bindings": precheck["source_and_input_bindings"],
              "actual_input_bindings": {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in files},
              "Monroe_Nashville_or_companion_omission_executed": False,
              "D_policy_changed_or_omission_adopted": False,
              "private_journal_opponent_hand_or_future_RNG_read": False,
              "game_phase_action_or_test_execution": False, "source_test_package_edits": False,
              "future_reinforcement_credit_or_scenario_result": False,
              "evidence_scope": "Own-public and actual played receipt only; no independent private-state/RNG check"}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": result["status"], "bounded_actual_checks_confirmed": len(checks), "actual_counter_change": [1, 0], "actual52_reexecuted": False}, indent=2))


if __name__ == "__main__":
    main()
