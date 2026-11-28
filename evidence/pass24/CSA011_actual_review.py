"""Independent own-public/receipt-only audit of accepted actual48.

No private state, journal, opposing hand, random state or action executor is
opened or called. This does not execute the planned Army operation again.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BEFORE = ROOT / "evidence/pass23/public_CSA_before048.json"
AFTER = ROOT / "evidence/pass24/public_CSA_after048.json"
RECEIPT = ROOT / "evidence/pass24/CSA011_actual_receipt.json"
PRECHECK = ROOT / "evidence/pass24/CSA011_legal_precheck.json"
OUT = ROOT / "evidence/pass24/CSA011_actual_review.json"


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    before_wrapper, after_wrapper = json.loads(BEFORE.read_text()), json.loads(AFTER.read_text())
    before, after = before_wrapper["view"], after_wrapper["view"]
    receipt, precheck = json.loads(RECEIPT.read_text()), json.loads(PRECHECK.read_text())
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    confirm("Exact frozen precheck view and both own-public canonical hashes", canonical(before) == before_wrapper["public_view_hash"] == precheck["public_view_hash"] and canonical(after) == after_wrapper["public_view_hash"])
    confirm("Precheck input/source bindings unchanged at actual review", all(sha256((ROOT / name).read_bytes()).hexdigest() == digest for name, digest in precheck["source_bindings"].items()))
    confirm("Actual implemented receipt is one Richmond Army creation", receipt["implemented"] is True and receipt["action_id"] == "create-Army of Northern Virginia" and receipt["rule_sections"] == ["4.1B", "5.21", "5.22"])
    detail = receipt["details"]
    confirm("Actual Army marker, location, commander and strength match precheck", {k: detail[k] for k in ("army", "space", "commander", "sp", "space_excess_sp")} == {"army": "Army of Northern Virginia", "space": "Richmond", "commander": "Smith", "sp": 12, "space_excess_sp": 0})
    expected_spaces = deepcopy(before["spaces"])
    expected_spaces["Richmond"]["army"] = "Army of Northern Virginia"
    confirm("Complete spatial diff is exactly Richmond Army reference; no movement or other physical changes", after["spaces"] == expected_spaces)
    expected_armies = deepcopy(before["armies"])
    expected_armies["Army of Northern Virginia"] = {"side": "CSA", "space": "Richmond", "commander": "Smith", "subordinates": ["Stuart", "Van Dorn", "Pemberton", "Beauregard"], "cavalry": ["Stuart"], "elite": 0}
    confirm("Only actual new Army structure added with all legal existing subordinates and cavalry", "Army of Northern Virginia" not in before["armies"] and after["armies"] == expected_armies)
    confirm("Actual11infantry+Stuart remain12SP with5unchanged generals and existing fort", after["spaces"]["Richmond"]["infantry"] == {"USA": 0, "CSA": 11} and after["spaces"]["Richmond"]["cavalry"] == ["Stuart"] and after["spaces"]["Richmond"]["fort"] == "CSA" and len(after["spaces"]["Richmond"]["generals"]) == 5 and before["generals"] == after["generals"] and before["cavalry"] == after["cavalry"])
    expected_sw = deepcopy(before["sw"])
    expected_sw["CSA"] = {"value": 98, "direction": "-"}
    confirm("Actual CSA103plus→98minus and Union SW unchanged", before["sw"]["CSA"] == {"value": 103, "direction": "+"} and after["sw"] == expected_sw)
    confirm("One base2 political-precedence transaction plus actual3fortune; not2 per higher general", detail["higher_map_generals"] == ["A. Johnston", "Bragg", "J. Johnston"] and detail["sw_transactions"] == [{"side": "CSA", "base": -2, "cause": "Army creation political precedence", "before": {"value": 103, "direction": "+"}, "after": {"value": 98, "direction": "-"}}])
    confirm("Actual positive LOC receipt matches independent own-public precheck witness", detail["supply_checks"] == [{"side": "CSA", "space": "Richmond", "result": precheck["positive_LOC"]}])
    expected_hand = list(before["own_hand"])
    confirm("Exactly one actual held76 available for normal payment", expected_hand.count(76) == 1)
    expected_hand.remove(76)
    confirm("Exactly76 paid from own hand and normally discarded; no event removal/draw/opponent payment", after["own_hand"] == expected_hand and after["strategy_discard"] == before["strategy_discard"] + [76] and after["strategy_removed"] == before["strategy_removed"] and after["strategy_draw_count"] == before["strategy_draw_count"] and after["opponent_card_count"] == before["opponent_card_count"])
    expected_round = deepcopy(before["normal_round"])
    expected_round["CSA"] += 1
    confirm("One CSA normal play, one Strategy-round increment, next side USA", after["normal_round"] == expected_round and after["strategy_round"] == before["strategy_round"] + 1 and before["current_side"] == "CSA" and after["current_side"] == "USA")
    allowed = {"spaces", "armies", "sw", "own_hand", "strategy_discard", "normal_round", "strategy_round", "current_side"}
    confirm("Exactly the expected eight own-public fields changed", {k for k in before if before[k] != after[k]} == allowed and set(before) == set(after))
    unchanged = [k for k in before if k not in allowed]
    confirm("All other own-public fields unchanged, including resources/control/history/phase/Dispatch", all(before[k] == after[k] for k in unchanged))
    confirm("Actual named1861 Strategy position remains nonterminal; no early13.2 adjudication", after["scenario"] == "1861" and after["turn"] == 3 and after["phase"] == "strategy" and after["game_over"] is False and after["result"] is None and after["sw"]["CSA"]["value"] >= 80)
    paths = [BEFORE, AFTER, RECEIPT, PRECHECK, ROOT / "evidence/pass24/CSA011_legal_precheck.py", ROOT / "evidence/pass13/operator_pilot/CSA_011.json"]
    output = {"status": "frozen_actual48_own_public_and_receipt_only", "actual_index": 48,
              "own_public_hash_before": before_wrapper["public_view_hash"], "own_public_hash_after": after_wrapper["public_view_hash"],
              "checks": checks, "bounded_actual_checks_confirmed": len(checks),
              "actual_army": expected_armies["Army of Northern Virginia"],
              "actual_SP": {"CSA_infantry": 11, "CSA_cavalry_SP": 1, "total": 12, "generals": 5},
              "actual_SW": {"USA": after["sw"]["USA"], "CSA": after["sw"]["CSA"], "base_creation_cost": 2, "fortune_cost": 3},
              "payment": {"card": 76, "use": "OC", "own_hand_count_before": len(before["own_hand"]), "own_hand_count_after": len(after["own_hand"]), "normal_play_increment": 1, "event_or_movement_performed": False},
              "unchanged_own_public_field_names": unchanged,
              "artifact_bindings": {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in paths},
              "source_bindings": precheck["source_bindings"],
              "private_journal_opponent_hand_or_RNG_read": False,
              "game_action_phase_or_test_execution": False, "source_test_package_edits": False,
              "material_defense_scope": "Actual Army organization improves ordinary legal command/subordinate contribution; no certain-defense/battle/win claim",
              "evidence_limit": "Own-public and played-receipt audit; no private state/journal/RNG check is claimed",
              "scenario_ending": "Not reached/adjudicated by this review"}
    OUT.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": output["status"], "bounded_actual_checks_confirmed": len(checks), "actual_CSA_SW": after["sw"]["CSA"], "own_hand_counts": [len(before["own_hand"]), len(after["own_hand"])], "operation_executed_by_reviewer": False}, indent=2))


if __name__ == "__main__":
    main()
