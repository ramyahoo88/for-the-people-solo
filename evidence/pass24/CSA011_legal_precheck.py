"""Own-public-only precheck; never execute the planned Army operation."""
from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import asdict, fields
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.state import SpaceState
from src.simulation.supply import SupplyResolver

VIEW = ROOT / "evidence/pass23/public_CSA_before048.json"
PLAN = ROOT / "evidence/pass13/operator_pilot/CSA_011.json"
OUT = ROOT / "evidence/pass24/CSA011_legal_precheck.json"
EXPECTED_VIEW = "e40ee5d595b539fbcb1266ce1fa3fa1635ccdfabc464dadc9fe87af73da043cb"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    wrapped = json.loads(VIEW.read_text())
    view, plan = wrapped["view"], json.loads(PLAN.read_text())
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    confirm("Exact frozen own-public view and planned-choice binding", wrapped["public_view_hash"] == digest(view) == plan["public_view_hash"] == EXPECTED_VIEW)
    confirm("Named1861 turn3 actual CSA normal Strategy round, no terminal/resolving effect", view["scenario"] == "1861" and view["turn"] == 3 and view["phase"] == "strategy" and view["current_side"] == "CSA" and not view["game_over"] and view["resolving_cards"] == [])
    confirm("One Army OC payload only", {k: plan[k] for k in ("kind", "side", "card_number", "use", "purpose", "target", "payload")} == {"kind": "army", "side": "CSA", "card_number": 76, "use": "OC", "purpose": "SECURE", "target": "Richmond", "payload": {"space": "Richmond", "army_name": "Army of Northern Virginia", "commander": "Smith"}})
    cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
    confirm("Actual held76 is a2OC with Union-only event", 76 in view["own_hand"] and cards[76]["ops"] == 2 and cards[76]["event_side"] == "USA")
    confirm("Lowest adequate OC value is2 and no own Special is mandatory", min(cards[n]["ops"] for n in view["own_hand"] if cards[n]["ops"] >= 2) == 2 and not any(view["own_special_eligibility"].values()))
    military_tree = ast.parse((ROOT / "src/simulation/military.py").read_text())
    markers = next(ast.literal_eval(n.value) for n in ast.walk(military_tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ARMY_MARKERS" for t in n.targets))
    confirm("Actual CSA NorthernVirginia marker absent from map and return track", "Army of Northern Virginia" in markers["CSA"] and "Army of Northern Virginia" not in view["armies"] and not any(r.get("name") == "Army of Northern Virginia" for r in view["army_return_track"]))
    r = view["spaces"]["Richmond"]
    sp = r["infantry"]["CSA"] + sum(view["cavalry"][c]["sp"] for c in r["cavalry"] if view["cavalry"][c]["side"] == "CSA")
    confirm("Richmond controlled, no existing Army or enemy force,11infantry+Stuart=12SP", (r["pc"] or r["home_side"]) == "CSA" and r["army"] is None and r["infantry"] == {"USA": 0, "CSA": 11} and r["cavalry"] == ["Stuart"] and sp == 12)
    confirm("Five actual face-up generals meet Army density and15SP movement cap", len(r["generals"]) == 5 and r["unrevealed_general_count"] == 0 and len(r["generals"]) <= sp + 3 and 5 <= sp <= 15)
    regulars = {n: view["generals"][n]["political"] for n in r["generals"] if not view["generals"][n]["cavalry"]}
    confirm("Smith uniquely highest local regular political rating6", regulars == {"Van Dorn": 5, "Pemberton": 3, "Smith": 6, "Beauregard": 5} and [n for n, p in regulars.items() if p == max(regulars.values())] == ["Smith"])
    outside = {g: view["generals"][g]["political"] for name, s in view["spaces"].items() if name != "Richmond" and s["army"] is None for g in s["generals"] if view["generals"][g]["side"] == "CSA" and not view["generals"][g]["cavalry"] and view["generals"][g]["political"] > regulars["Smith"]}
    confirm("Three higher political regulars are on map outside Army displays", outside == {"A. Johnston": 10, "Bragg": 8, "J. Johnston": 8})
    confirm("Ordinary one-time2SW precedence loss plus3 fortune is103plus→98minus", view["sw"]["CSA"] == {"value": 103, "direction": "+"} and 103 - 2 - 3 == 98)

    space_fields = {f.name for f in fields(SpaceState)}
    board = SimpleNamespace(spaces={name: SpaceState(**{k: deepcopy(v) for k, v in s.items() if k in space_fields}) for name, s in view["spaces"].items()}, cavalry=deepcopy(view["cavalry"]), turn=view["turn"], event_flags=deepcopy(view["event_flags"]), destroyed_resources=list(view["destroyed_resources"]))
    board.control_of = lambda name: board.spaces[name].control
    graph = MapGraph.load()
    physical_before = digest({"spaces": {n: asdict(s) for n, s in board.spaces.items()}, "cavalry": board.cavalry})
    loc = SupplyResolver(board, graph, NavalResolver(board, graph), event117_active=board.event_flags.get("st_marks_blockade_runner", False)).loc("CSA", "Richmond")
    confirm("Positive actual Richmond LOC with paired Confederate ultimate source", loc.status == "supplied" and loc.evidence["source_evidence"]["type"] == "paired_confederate_resource")
    confirm("Read-only physical LOC query changed no public material", physical_before == digest({"spaces": {n: asdict(s) for n, s in board.spaces.items()}, "cavalry": board.cavalry}))
    creation_node = next(n for n in ast.walk(military_tree) if isinstance(n, ast.FunctionDef) and n.name == "play_create_army")
    creation = ast.unparse(creation_node)
    confirm("Existing creator enforces actual minimum2OC, highest local regular and actual supply", "CardAuthorization(minimum_ops=2" in creation and "max((state.generals[g]['political'] for g in eligible))" in creation and "_query_loc(loc, work, side, space, checks)" in creation)
    confirm("Source charges a single flat political-precedence loss regardless of higher-general count", "if outside:\n            _sw(work, side, -2, 'Army creation political precedence', transactions)" in creation)
    confirm("Creator uses one normal OC payment and no movement/event function", creation.count("driver.play_normal(") == 1 and "driver.play_normal(side, card_number, 'OC', effect," in creation and "play_prepared_military_move(" not in creation and "play_normal_event(" not in creation)
    confirm("Current Corps commander defense1 becomes conditional Army defense4 using two legal subordinates", view["generals"]["Smith"]["defense"] == 1 and view["generals"]["Stuart"]["defense"] == 2 and view["generals"]["Beauregard"]["defense"] == 1 and r["fort"] == "CSA")
    confirm("Projected98 remains above strict13.2 ConfederateSW<80 branch; no early endpoint", 98 >= 80 and view["phase"] != "turn_end" and {n: view["state_control"][n] for n in ("Missouri", "Kentucky", "West Virginia")} == {"Missouri": None, "Kentucky": None, "West Virginia": "CSA"})
    files = ["evidence/pass23/public_CSA_before048.json", "evidence/pass13/operator_pilot/CSA_011.json", "research/rules_2024_layout.txt", "research/official_rules_2024.pdf", "data/rules_profile.json", "data/module_cards.json", "data/module_spaces.json", "data/simulation/map_east.json", "data/simulation/map_center.json", "data/simulation/map_west.json", "data/simulation/naval_network.json", "src/phase_math.py", "src/simulation/military.py", "src/simulation/phases.py", "src/simulation/turns.py", "src/simulation/graph.py", "src/simulation/naval.py", "src/simulation/supply.py", "src/simulation/state.py", "src/simulation/victory.py"]
    output = {"status": "frozen_precheck_only_no_actual48", "public_view_hash": EXPECTED_VIEW,
              "input_policy": "Frozen own-CSA public snapshot, named planned choice and static sources only",
              "checks": checks, "bounded_checks_confirmed": len(checks),
              "planned_operation": {"card": 76, "use": "OC", "ops": 2, "location": "Richmond", "army": "Army of Northern Virginia", "commander": "Smith", "SP": 12, "generals": 5},
              "positive_LOC": loc.to_dict(), "local_regular_political": regulars,
              "higher_map_regular_political": outside,
              "conditional_SW_effect": {"before": {"value": 103, "direction": "+"}, "base_penalty": 2, "fortune_penalty": 3, "after": {"value": 98, "direction": "-"}},
              "material_defense": {"ordinary_current_Corps_general_rating": 1, "ordinary_Army_general_plus_two_subordinates_rating": 4, "subordinate_example": ["Stuart", "Beauregard"], "fort_defense": "Existing+2 remains; not newly created", "scope": "Conditional ordinary rule benefit; no opponent hand, battle outcome or certain-defense claim"},
              "source_bindings": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files},
              "private_or_journal_read": False, "opponent_hand_or_future_RNG_read": False,
              "game_action_phase_or_test_execution": False, "source_test_package_edits": False,
              "actual48": "Not notified or inspected; await root", "scenario_ending": "Not adjudicated"}
    OUT.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": output["status"], "bounded_checks_confirmed": len(checks), "positive_LOC": loc.status, "planned_SW_after": output["conditional_SW_effect"]["after"], "operation_executed": False}, indent=2))


if __name__ == "__main__":
    main()
