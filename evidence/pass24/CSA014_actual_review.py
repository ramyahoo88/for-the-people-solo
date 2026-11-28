"""Read-only actual54 politics audit using own-public views and played receipt."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BEFORE = ROOT / "evidence/pass24/public_CSA_after053.json"
AFTER = ROOT / "evidence/pass24/public_CSA_after054.json"
PLAN = ROOT / "evidence/pass13/operator_pilot/CSA_014.json"
ACTUAL = ROOT / "evidence/pass24/CSA014_actual_receipt.json"
OUT = ROOT / "evidence/pass24/CSA014_actual_review.json"
TARGETS = ["Greenville, MO", "Ironton", "Jefferson City"]


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def control(s):
    return s["pc"] if s["pc"] is not None else s["home_side"]


def main():
    wa, wb = json.loads(BEFORE.read_text()), json.loads(AFTER.read_text())
    a, b = wa["view"], wb["view"]
    plan, receipt = json.loads(PLAN.read_text()), json.loads(ACTUAL.read_text())
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    confirm("Exact frozen own-public plan binding and both wrapper hashes", digest(a) == wa["public_view_hash"] == plan["public_view_hash"] == "86f25f18e02befd5fbf22dbf65330a7d750f8145dfb82b0588e0bdbfedb747d6" and digest(b) == wb["public_view_hash"])
    confirm("One exact ordered Missouri politics78OC payload", {k: plan[k] for k in ("kind", "side", "card_number", "use", "purpose", "target", "payload")} == {"kind": "politics", "side": "CSA", "card_number": 78, "use": "OC", "purpose": "BORDER", "target": "Missouri", "payload": {"targets": TARGETS}})
    card = next(c for c in json.loads((ROOT / "data/module_cards.json").read_text()) if c["number"] == 78)
    confirm("Held78 supplies exactly3OC placements without its event", a["own_hand"].count(78) == 1 and card["ops"] == len(TARGETS) == len(set(TARGETS)) == 3)
    confirm("Actual normal CSA Strategy turn with no own mandatory Special", a["scenario"] == "1861" and a["turn"] == 3 and a["phase"] == "strategy" and a["current_side"] == "CSA" and not a["game_over"] and a["resolving_cards"] == [] and not any(a["own_special_eligibility"].values()))
    capital = a["capitals"]["CSA"]
    confirm("11.3B public capital gate: Richmond present, controlled and no enemy force", capital == "Richmond" and control(a["spaces"][capital]) == "CSA" and a["spaces"][capital]["infantry"]["USA"] == 0 and not any(a["cavalry"][c]["side"] == "USA" for c in a["spaces"][capital]["cavalry"]))
    for n in TARGETS:
        s = a["spaces"][n]
        confirm(n + ": empty unfortified neutral Missouri target qualifies11.3A", s["state"] == "Missouri" and s["pc"] is None and control(s) is None and s["infantry"] == {"USA": 0, "CSA": 0} and s["cavalry"] == [] and s["generals"] == [] and s["army"] is None and s["fort"] is None and not s["coastal_fort"])
    eligible = sorted(n for n, s in a["spaces"].items() if s["state"] == "Missouri" and control(s) is None and not any(s["infantry"].values()) and not s["cavalry"] and s["fort"] is None and not s["coastal_fort"])
    confirm("Exact first three eligible Missouri names in ascending order", eligible[:3] == TARGETS)
    expected = deepcopy(a["spaces"])
    for n in TARGETS:
        expected[n]["pc"] = "CSA"
    confirm("Complete spatial diff is exactly three targetPC None→CSA", b["spaces"] == expected)
    detail = receipt["details"]
    confirm("Actual implemented political receipt has exact ordered neutral-border conversions", receipt["implemented"] is True and receipt["action_id"] == "normal-oc-political-placement" and detail["targets"] == TARGETS and detail["ops"] == 3 and detail["conversions"] == [{"space": n, "side": "CSA", "eligibility": "neutral_border_11.3A", "before_control": None, "after_control": "CSA"} for n in TARGETS])
    confirm("No LOC requirement or resource/fort/weapon/SW side effect used", all(detail[k] == [] for k in ("supply_checks", "resources_destroyed", "coastal_captures", "weapons_removed", "sw_transactions")) and detail["terminal_result"] is None)
    before_csa = sum(control(s) == "CSA" for s in a["spaces"].values() if s["state"] == "Missouri")
    after_csa = sum(control(s) == "CSA" for s in b["spaces"].values() if s["state"] == "Missouri")
    confirm("Missouri CSA PCs1→4 remain below7; no state/first-control or SW award", before_csa == 1 and after_csa == 4 and after_csa < 7 and a["state_control"] == b["state_control"] and a["state_control"]["Missouri"] is None and a["border_first_control"] == b["border_first_control"] and a["border_first_control"]["Missouri"] is None and a["sw"] == b["sw"])
    expected_hand = list(a["own_hand"])
    expected_hand.remove(78)
    confirm("One held78 normal payment: own hand2→1/discard+78; no removal/replacement/opponent payment", b["own_hand"] == expected_hand and len(a["own_hand"]) == 2 and len(b["own_hand"]) == 1 and b["strategy_discard"] == a["strategy_discard"] + [78] and b["strategy_removed"] == a["strategy_removed"] and b["strategy_draw_count"] == a["strategy_draw_count"] and b["opponent_card_count"] == a["opponent_card_count"])
    confirm("One CSA normal play4→5/Strategy8→9/nextUSA", a["normal_round"] == {"USA": 4, "CSA": 4} and b["normal_round"] == {"USA": 4, "CSA": 5} and a["strategy_round"] == 8 and b["strategy_round"] == 9 and b["current_side"] == "USA")
    allowed = {"spaces", "own_hand", "strategy_discard", "normal_round", "strategy_round", "current_side"}
    unchanged = [k for k in a if k not in allowed]
    confirm("Exactly six expected public fields change; all others equal", set(a) == set(b) and {k for k in a if a[k] != b[k]} == allowed and all(a[k] == b[k] for k in unchanged))
    confirm("No General78event, movement, Army/cavalry or geographic objective-clock mutation", all(a[k] == b[k] for k in ("generals", "armies", "cavalry", "capitals", "event_flags", "objectives")) and b["objectives"]["CSA"] == {"target": None, "plays_remaining": 0})
    confirm("Still nonterminal named1861 Strategy; no early13.2/state scoring", b["scenario"] == "1861" and b["turn"] == 3 and b["phase"] == "strategy" and b["game_over"] is False and b["result"] is None and b["resolving_cards"] == [])
    source = (ROOT / "src/simulation/political_action.py").read_text()
    confirm("Existing adapter has11.3B gate and neutral-border branch before supplied-infantry branch", "11.3B forbids OC political placement after capital capture this turn" in source and source.index("if neutral_border:") < source.index("elif space.infantry[side] > 0:"))
    paths = ["evidence/pass24/public_CSA_after053.json", "evidence/pass24/public_CSA_after054.json", "evidence/pass13/operator_pilot/CSA_014.json", "evidence/pass24/CSA014_actual_receipt.json", "research/rules_2024_layout.txt", "data/rules_profile.json", "data/module_cards.json", "src/simulation/political_action.py", "src/simulation/turns.py", "src/simulation/state_control.py", "src/simulation/victory.py"]
    result = {"status": "frozen_actual54_own_public_political_review", "actual_index": 54,
              "own_public_hash_before": wa["public_view_hash"], "own_public_hash_after": wb["public_view_hash"],
              "checks": checks, "bounded_actual_checks_confirmed": len(checks),
              "actual_targets": TARGETS, "Missouri_CSA_PC_count": [before_csa, after_csa], "Missouri_threshold": 7,
              "Missouri_state_control": None, "actual_SW_unchanged": b["sw"],
              "payment": {"card": 78, "use": "OC", "own_hand_counts": [2, 1], "normal_play_increment": 1, "disposition": "normal_discard"},
              "unchanged_own_public_field_names": unchanged,
              "follow_up_scope": "One own card remains; written two-play Missouri intent is conditional. Actual public objective remainsNone/0; no extra play or stored clock claimed",
              "source_and_input_bindings": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
              "private_journal_other_hand_or_future_RNG_read": False,
              "game_phase_action_or_test_execution": False, "source_test_package_edits": False,
              "record53_reviewed": False,
              "evidence_limit": "Public/played-receipt audit, no independent private-deck/RNG-state assertion",
              "scenario_ending": "Not reached or adjudicated"}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": result["status"], "bounded_actual_checks_confirmed": len(checks), "Missouri_CSA_PC_count": [before_csa, after_csa], "state_or_SW_award": False, "game_execution": False}, indent=2))


if __name__ == "__main__":
    main()
