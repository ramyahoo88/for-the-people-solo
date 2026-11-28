"""Own-public precheck of final Memphis fort; retired concepts are not plays.

Only physical LOC/navigation queries and all36 counterfactual CRT pairs are
evaluated. No game/phase/action, random draw, private state or journal is used.
"""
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
from src.combat import Battle, forecast
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.state import SpaceState
from src.simulation.supply import SupplyResolver

VIEW = ROOT / "evidence/pass24/public_CSA_after051.json"
PLAN = ROOT / "evidence/pass13/operator_pilot/CSA_013.json"
OUT = ROOT / "evidence/pass24/CSA013_Memphis_precheck.json"
VIEW_HASH = "587cfd00225b0abc2c53a67e974fd97d6d47ac789159341c832eaca0805445d8"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def physical(view):
    names = {f.name for f in fields(SpaceState)}
    b = SimpleNamespace(spaces={n: SpaceState(**{k: deepcopy(v) for k, v in s.items() if k in names}) for n, s in view["spaces"].items()}, cavalry=deepcopy(view["cavalry"]), turn=view["turn"], event_flags=deepcopy(view["event_flags"]), destroyed_resources=list(view["destroyed_resources"]))
    b.control_of = lambda n: b.spaces[n].control
    return b


def main():
    wrapper, plan = json.loads(VIEW.read_text()), json.loads(PLAN.read_text())
    v = wrapper["view"]
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    confirm("Final frozen Memphis choice binds exact own-public051 view", wrapper["public_view_hash"] == plan["public_view_hash"] == digest(v) == VIEW_HASH)
    confirm("Final payload is one130OC3Memphis fort, not Monroe or Nashville", {k: plan[k] for k in ("kind", "side", "card_number", "use", "purpose", "target", "payload")} == {"kind": "fort", "side": "CSA", "card_number": 130, "use": "OC", "purpose": "FORT", "target": "Memphis", "payload": {"space": "Memphis"}})
    confirm("Actual CSA normal Strategy round with no own mandatory Special", v["scenario"] == "1861" and v["turn"] == 3 and v["phase"] == "strategy" and v["current_side"] == "CSA" and not v["game_over"] and not v["resolving_cards"] and not any(v["own_special_eligibility"].values()))
    card = next(c for c in json.loads((ROOT / "data/module_cards.json").read_text()) if c["number"] == 130)
    confirm("Actual held enemy130 supplies required3OC; Union event is not used", 130 in v["own_hand"] and card["ops"] == 3 and card["event_side"] == "USA")
    m = v["spaces"]["Memphis"]
    confirm("Memphis friendly intact5resource with existing1inf/Polk and no fort/enemy", (m["pc"] or m["home_side"]) == "CSA" and m["resource_value"] == 5 and not m["resource_destroyed"] and m["infantry"] == {"USA": 0, "CSA": 1} and m["generals"] == ["Polk"] and m["fort"] is None and not m["coastal_fort"] and m["army"] is None)
    confirm("One actual CSA fort counter available, no return-track substitution", v["available_forts"]["CSA"] == 1)
    b, g = physical(v), MapGraph.load()
    initial_physical = digest({"spaces": {n: asdict(s) for n, s in b.spaces.items()}, "cavalry": b.cavalry})
    naval = NavalResolver(b, g)
    supply = SupplyResolver(b, g, naval, event117_active=b.event_flags.get("st_marks_blockade_runner", False))
    loc = supply.loc("CSA", "Memphis")
    confirm("Actual Memphis positive LOC with paired intact Confederate source", loc.status == "supplied" and loc.evidence["source_evidence"]["type"] == "paired_confederate_resource")
    route = naval.assess_route("USA", "Forts St. Philip/Jackson", "Memphis", purpose="naval", allow_run_guns=True)
    confirm("Current FSP1inf/Fremont package can originate ordinary Union naval movement", v["spaces"]["Forts St. Philip/Jackson"]["pc"] == "USA" and v["spaces"]["Forts St. Philip/Jackson"]["infantry"]["USA"] == 1 and v["spaces"]["Forts St. Philip/Jackson"]["generals"] == ["Fremont"] and v["generals"]["Fremont"]["offense"] == 0 and v["generals"]["Polk"]["defense"] == 0)
    confirm("Current legal route uses only one NewOrleans guns procedure", route.status == "allowed" and route.path == ("Forts St. Philip/Jackson", "New Orleans", "Baton Rouge", "Port Hudson", "Grand Gulf", "Vicksburg", "Memphis") and route.running_guns == ("New Orleans",) and not v["spaces"]["New Orleans"]["naval_weapons"])
    without = forecast(Battle(1, 1, 0, 0, resource_or_capital=True, defender_general=True, naval=True, attacker_force="corps"))
    with_fort = forecast(Battle(1, 1, 0, 2, resource_or_capital=True, defender_fort=True, defender_general=True, naval=True, attacker_force="corps"))
    confirm("Protected-resource amphibious1v1 forecast3/36 captures becomes0/36 with fort", without["battle_win_pairs"] == without["capture_pairs"] == 3 and with_fort["battle_win_pairs"] == with_fort["capture_pairs"] == 0 and v["amphibious"] == 0)
    confirm("Every modeled capture has an actual surviving attacker; no eliminated-winner credit", all(r["attacker_sp_before_retreat"] > 0 for r in without["rolls"] if r["occupation"] == "attacker"))
    tree = ast.parse((ROOT / "src/simulation/military.py").read_text())
    source = ast.unparse(next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "play_build_fort"))
    confirm("Existing fort builder pays minimum3CSA OC and requires actual counter/supply", "minimum = 1 if side == 'USA' else 3" in source and "state.available_forts[side] < 1" in source and "_query_loc(loc, work, side, space, checks)" in source)
    confirm("Existing fort builder places one counter without movement/SW/event benefit", "work.spaces[space].fort = side" in source and "work.available_forts[side] -= 1" in source and source.count("driver.play_normal(") == 1 and "_sw(" not in source and "play_normal_event(" not in source)

    # Retired Monroe concept: root-notified parameters, never an accepted plan.
    monroe = forecast(Battle(6, 1, 5, 2, defender_fort=True, defender_general=True, attacker_force="corps", land_fort_mutual_elimination_profile="fort_survives"))
    alternate = forecast(Battle(6, 1, 5, 2, defender_fort=True, defender_general=True, attacker_force="corps", land_fort_mutual_elimination_profile="mutual_rescue"))
    confirm("Retired Monroe concept was31/36 surviving occupations, not a seeded result", monroe["battle_win_pairs"] == monroe["capture_pairs"] == 31 and monroe["attacker_alive_pairs"] == 36 and monroe["defender_alive_pairs"] == 0)
    confirm("Fort mutual-elimination profile immaterial to these6v1 pairs", monroe["rolls"] == alternate["rolls"])
    monroe_edges = []
    for a, z, eid, mode in (("Richmond", "Hanover", "east:0036", "rail"), ("Hanover", "Williamsburg", "east:0113", "road"), ("Williamsburg", "Fort Monroe", "east:0115", "road")):
        edge = next(e for e in g.edges if e["source_record_id"] == eid)
        assert {edge["a"], edge["b"]} == {a, z} and edge["reviewed"] and edge["ordinary_strategy_movement"] and g.available(edge, mode, 3) and not any(edge["blue_bar_at_endpoints"].values())
        monroe_edges.append({"from": a, "to": z, "edge": eid, "mode": mode, "blue_bar": False})
    confirm("Retired Monroe ordinary three-space path is current/no-blue-bar", len(monroe_edges) == 3)
    retired_m = {"status": "retired_unexecuted_concept_not_final52", "view_hash": VIEW_HASH,
                 "source_of_parameters": "Root's unexecuted proposal; no frozen Monroe choice was read or created",
                 "route": monroe_edges, "conditional_forecast": monroe,
                 "alternate_profile_same_rolls": True,
                 "fort_exception": "Printed6.82 permits CSA land attack;6.83 permits more than1CSA SP at Monroe",
                 "command": "Beauregard and VanDorn tieP5; explicitly protecting Beauregard permits VanDorn detachment; Smith/Stuart/Beauregard remain at6SPArmy",
                 "optional_Pemberton": "No necessary floor relief or Corps DRM; at6:1,7.72 suppresses attacker casualty roll. Official legality does not amend paperD: its more-specific eligible-extra-general field default remains unchanged; F fewer-generals tie does not clearly authorize omission. Root omission suggestion was an unadopted hypothesis, not a policy fix",
                 "occupation_control": "Printed p7 and6.82 distinguish occupied coastal fort from later PC control. No immediate CSA control/port denial or SW credited",
                 "ordinary_reactions": "Hanover no adjacent USAforce; Williamsburg's only adjacent USAforce is Butler1/D0 without cavalry; no ordinary positive interception/retreat die face. Unknown hand responses not excluded",
                 "future_integration_limit": "CSA empty-coastal entry and later coastal-PC conversion adapters explicitly block; not a garrisoned ordinary-battle legality defect",
                 "selection_chronology": "Per root, actor found preceding usefulFORT purpose before reviewer coastal-limit message; no coverage-driven action substitution",
                 "executed": False, "actual_result": None}
    (ROOT / "evidence/pass24/CSA013_Monroe_unexecuted_concept.json").write_text(json.dumps(retired_m, indent=2) + "\n")

    # Retired Nashville concept: land7.33 occupation must not be used after an
    # amphibious formal loss. The proposed Washington route exceeds one gun.
    nash_without = forecast(Battle(3, 1, 3, 1, resource_or_capital=True, defender_general=True, naval=True, attacker_force="corps"))
    nash_with = forecast(Battle(3, 1, 3, 3, resource_or_capital=True, defender_fort=True, defender_general=True, naval=True, attacker_force="corps"))
    washington_route = naval.assess_route("USA", "Washington, DC", "Nashville", purpose="naval", allow_run_guns=True)
    confirm("Retired Nashville amphibious package has zero capture both without/withfort", nash_without["battle_win_pairs"] == nash_without["capture_pairs"] == nash_with["capture_pairs"] == 0)
    confirm("Retired Washington→Nashville route is blocked by actual max-one-guns rule", washington_route.status == "blocked" and all(v["spaces"][n]["fort"] == "CSA" for n in ("New Orleans", "Columbus, KY", "Dover, TN")))
    retired_n = {"status": "retired_unexecuted_unfrozen_Nashville_concept", "view_hash": VIEW_HASH,
                 "reason": "AJohnstonD1 plus protected-resource tie blocks this ordinary amphibious package before any new fort;6.42 requires retreat on formal loss even if defender dies",
                 "without_fort_forecast": nash_without, "with_fort_forecast": nash_with,
                 "Washington_route": washington_route.to_dict(),
                 "three_actual_forts_on_proposed_route": ["New Orleans", "Columbus, KY", "Dover, TN"],
                 "primary_limit": "6.22 permits denied-control river movement but6.31 allows only one guns procedure in a move",
                 "executed": False, "actual_result": None}
    (ROOT / "evidence/pass24/CSA013_Nashville_unexecuted_concept.json").write_text(json.dumps(retired_n, indent=2) + "\n")
    confirm("Physical navigation/supply queries changed no own-public board", initial_physical == digest({"spaces": {n: asdict(s) for n, s in b.spaces.items()}, "cavalry": b.cavalry}))
    files = ["evidence/pass24/public_CSA_after051.json", "evidence/pass13/operator_pilot/CSA_013.json", "research/rules_2024_layout.txt", "research/official_rules_2024.pdf", "data/rules_profile.json", "data/module_cards.json", "data/module_spaces.json", "data/simulation/map_east.json", "data/simulation/map_center.json", "data/simulation/map_west.json", "data/simulation/naval_network.json", "docs/FORCE_PROCEDURE.md", "src/combat.py", "src/simulation/military.py", "src/simulation/turns.py", "src/simulation/naval.py", "src/simulation/naval_actions.py", "src/simulation/supply.py", "src/simulation/battle.py", "src/simulation/state.py"]
    result = {"status": "frozen_final_Memphis_precheck_no_actual52_review", "view_hash": VIEW_HASH,
              "bounded_checks": checks, "checks_confirmed": len(checks),
              "final_choice": {k: plan[k] for k in ("kind", "side", "card_number", "use", "purpose", "target", "payload")},
              "Memphis_positive_LOC": loc.to_dict(), "current_conditional_threat_route": route.to_dict(),
              "battle_without_fort": without, "battle_with_fort": with_fort,
              "guns_scope": "One NewOrleans procedure with ordinary success faces4–6; not rolled or guaranteed. Actual held Union3OC remains unknown",
              "effect_expected_if_executed": "One Memphis CSAfort, availableCSA counter1→0,130normalOC discard; no SW/SP/general/movement/event/replacement effect",
              "counterfactual_model_scope": "All36 independent pairs, not actual or seeded outcomes; conditional on legal force reaching battle with unchanged ordinary inputs and responses",
              "source_and_input_bindings": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in files},
              "private_journal_other_hand_future_RNG_read": False,
              "game_phase_action_or_test_execution": False, "source_test_package_edits": False,
              "future_reinforcement_credit": False, "actual52_reviewed": False,
              "narrow_legal_blocker": None}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": result["status"], "checks_confirmed": len(checks), "Memphis_LOC": loc.status, "conditional_guns": list(route.running_guns), "conditional_capture_pairs_before_after": [without["capture_pairs"], with_fort["capture_pairs"]], "actual52_reviewed_or_executed": False}, indent=2))


if __name__ == "__main__":
    main()
