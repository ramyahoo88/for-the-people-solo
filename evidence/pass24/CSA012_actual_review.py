"""Read-only actual50 audit from own-CSA public views, choice, face and source."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BEFORE = ROOT / "evidence/pass24/public_CSA_after049.json"
AFTER = ROOT / "evidence/pass24/public_CSA_after050.json"
PLAN = ROOT / "evidence/pass13/operator_pilot/CSA_012.json"
ACTUAL = ROOT / "evidence/pass24/CSA012_actual_receipt.json"
FACE = ROOT / "tmp/simulation_events/090.png"
OUT = ROOT / "evidence/pass24/CSA012_actual_review.json"
FACE_SHA = "678171d8a66da489910a3400979fc4b7c44077d5ff36541456b0cc822ac4d9b5"


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    wrapped_before, wrapped_after = json.loads(BEFORE.read_text()), json.loads(AFTER.read_text())
    before, after = wrapped_before["view"], wrapped_after["view"]
    plan, receipt = json.loads(PLAN.read_text()), json.loads(ACTUAL.read_text())
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    confirm("Both own-public view hashes validate and frozen choice uses exact before view", canonical(before) == wrapped_before["public_view_hash"] == plan["public_view_hash"] == "f61479124ef8fc318f38c502ff1ace64d250057efd8e0446ed8b9581a278f8a8" and canonical(after) == wrapped_after["public_view_hash"])
    confirm("No private hand/deck/random zones in supplied own-public views", all(k not in before and k not in after for k in ("deck", "hands", "seed", "dice_rng_state", "general_rng_state", "dispatch_state")))
    confirm("Frozen choice is one ordinary CSA90EC with empty payload", {k: plan[k] for k in ("kind", "side", "card_number", "use", "purpose", "target", "payload")} == {"kind": "event", "side": "CSA", "card_number": 90, "use": "EC", "purpose": "EVENT", "target": "Union SW", "payload": {}})
    confirm("Actual normal event occurs in CSA Strategy window with no mandatory own Special", before["current_side"] == "CSA" and before["phase"] == "strategy" and before["scenario"] == "1861" and before["turn"] == 3 and not before["game_over"] and before["resolving_cards"] == [] and not any(before["own_special_eligibility"].values()))
    card = next(c for c in json.loads((ROOT / "data/module_cards.json").read_text()) if c["number"] == 90)
    confirm("Visually inspected actual90 face hash matches card metadata and played receipt", sha256(FACE.read_bytes()).hexdigest() == card["image_sha256"] == receipt["details"]["source_face_sha256"] == FACE_SHA)
    confirm("Held90 is a CSA event whose printed disposition is removal", before["own_hand"].count(90) == 1 and card["event_side"] == "CSA" and card["event_disposition_prototype"] == "Card Removed")
    events_tree = ast.parse((ROOT / "src/simulation/events.py").read_text())
    fixed = next(ast.literal_eval(n.value) for n in ast.walk(events_tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FIXED_SW" for t in n.targets))
    confirm("Existing source90 ordinary delta is Union−2, matching visually read face", fixed[90] == ("USA", -2))
    confirm("Played receipt is exactly implemented normal event90 under12.4", receipt["action_id"] == "normal-event-90" and receipt["implemented"] is True and receipt["rule_sections"] == ["4.21", "Strategy card 90", "12.4"])
    event = receipt["details"]["event_plan"]
    expected_effect = {"kind": "set_sw", "side": "USA", "before": {"value": 104, "direction": "+"}, "after": {"value": 99, "direction": "-"}, "ordinary_delta": -2}
    confirm("Actual one effect is base−2 plus3fortunes:104plus→99minus", event["effects"] == [expected_effect] and before["sw"]["USA"] == expected_effect["before"] and after["sw"]["USA"] == expected_effect["after"] and 104 - 2 - 3 == 99)
    expected_sw = deepcopy(before["sw"])
    expected_sw["USA"] = expected_effect["after"]
    confirm("Confederate97minus and all other SW data unchanged", before["sw"]["CSA"] == {"value": 97, "direction": "-"} and after["sw"] == expected_sw)
    confirm("Event preconditions bind actual strategy/CSA/Union104plus", event["requirements"] == [{"path": ["phase"], "equals": "strategy"}, {"path": ["current_side"], "equals": "CSA"}, {"path": ["sw", "USA"], "equals": {"value": 104, "direction": "+"}}])
    confirm("No pending or resolved random effect is part of event90", event["pending_randomness"] is None and event["resolution"] is None and event["card_number"] == 90 and event["side"] == "CSA")
    expected_hand = list(before["own_hand"])
    expected_hand.remove(90)
    confirm("Exactly90 paid from CSA hand4→3 and permanently removed", after["own_hand"] == expected_hand and len(before["own_hand"]) == 4 and len(after["own_hand"]) == 3 and after["strategy_removed"] == before["strategy_removed"] + [90] and event["disposition"] == receipt["details"]["card_disposition"] == "removed")
    confirm("No normal discard, replacement draw, opponent payment or resolving residue", after["strategy_discard"] == before["strategy_discard"] and after["strategy_draw_count"] == before["strategy_draw_count"] and after["opponent_card_count"] == before["opponent_card_count"] and after["resolving_cards"] == [])
    confirm("One CSA normal play2→3, Strategy4→5, nextUSA", before["normal_round"] == {"USA": 2, "CSA": 2} and after["normal_round"] == {"USA": 2, "CSA": 3} and before["strategy_round"] == 4 and after["strategy_round"] == 5 and after["current_side"] == "USA")
    allowed = {"current_side", "normal_round", "strategy_round", "sw", "own_hand", "strategy_removed"}
    unchanged = [k for k in before if k not in allowed]
    confirm("Exactly six expected public fields changed and every other public field is equal", set(before) == set(after) and {k for k in before if before[k] != after[k]} == allowed and all(before[k] == after[k] for k in unchanged))
    confirm("All Army48 structures/SP/generals/cavalry/resources/PC/movement data remain unchanged", all(before[k] == after[k] for k in ("spaces", "armies", "generals", "cavalry", "capitals", "state_control", "border_first_control", "destroyed_resources", "objectives")))
    confirm("No early13.2 ending or material non-SW event effect claimed", receipt["details"]["checkpoint_status"] == "1861_13.2_end_turn_scoring_pending" and receipt["details"]["terminal_result"] is None and after["game_over"] is False and after["result"] is None and after["phase"] == "strategy" and after["sw"]["USA"]["value"] >= 85)
    adapter = (ROOT / "src/simulation/event_adapter.py").read_text()
    confirm("Existing adapter gives zero replacement draws and applies printed removal", "printed_replacement_draws=0" in adapter and 'remove_on_event=plan.disposition == "removed"' in adapter)
    sources = ["evidence/pass24/public_CSA_after049.json", "evidence/pass24/public_CSA_after050.json", "evidence/pass13/operator_pilot/CSA_012.json", "evidence/pass24/CSA012_actual_receipt.json", "tmp/simulation_events/090.png", "research/rules_2024_layout.txt", "data/rules_profile.json", "data/module_cards.json", "src/phase_math.py", "src/simulation/events.py", "src/simulation/event_adapter.py", "src/simulation/turns.py"]
    output = {"status": "frozen_actual50_own_public_face_and_receipt_only", "actual_index": 50,
              "own_public_hash_before": wrapped_before["public_view_hash"], "own_public_hash_after": wrapped_after["public_view_hash"],
              "checks": checks, "bounded_actual_checks_confirmed": len(checks),
              "actual_face": {"path": str(FACE.relative_to(ROOT)), "sha256": FACE_SHA, "visually_reviewed": True, "printed_Union_SW_loss": 2, "printed_event_disposition": "removed"},
              "actual_SW": {"Union_before": before["sw"]["USA"], "Union_after": after["sw"]["USA"], "Confederate_unchanged": after["sw"]["CSA"], "base_loss": 2, "fortune_loss": 3},
              "actual_payment": {"card": 90, "use": "EC", "own_hand_counts": [4, 3], "disposition": "removed", "replacement_draws": 0, "normal_play_increment": 1},
              "unchanged_own_public_field_names": unchanged,
              "source_and_input_bindings": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in sources},
              "rough_amount_correction": "Frozen choice already states printed−2 and acknowledges corrected rough−3 recollection; face, pre-existing source table and actual receipt agree",
              "Army48_precheck_actual_evidence": "Not modified or rerun; original18+16contracts remain separately scoped",
              "private_journal_opponent_hand_or_future_RNG_read": False,
              "game_action_phase_or_test_execution": False, "source_test_package_edits": False,
              "evidence_limit": "Own-public/played-receipt comparison, not an independent private-RNG check or global strategy audit",
              "scenario_ending": "Not reached or adjudicated"}
    OUT.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": output["status"], "bounded_actual_checks_confirmed": len(checks), "Union_SW_after": after["sw"]["USA"], "Confederate_SW_unchanged": after["sw"]["CSA"], "disposition": "removed", "game_execution": False}, indent=2))


if __name__ == "__main__":
    main()
