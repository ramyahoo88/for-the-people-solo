"""Independent own/public evidence audit of actual56 and reached ending57–62.

No private state, journal, future random state, game executor or test is used.
LOC checks receive a physical-only facade; accounting is reconstructed from
the accepted public receipts. No scoring/phase/action function is executed.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from dataclasses import fields
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.state import SpaceState
from src.simulation.supply import SupplyResolver

OUT = ROOT / "evidence/pass25/ending_actual_review.json"
PHASES = {57: "capital_relocation", 58: "political_pc", 59: "political_state", 60: "political_weariness", 61: "attrition", 62: "turn_end"}
NEXT = {57: "political_pc", 58: "political_state", 59: "political_weariness", 60: "attrition", 61: "turn_end", 62: "game_over"}
SIDES = ("USA", "CSA")
TARGETS56 = ["Kansas City", "Lexington, MO", "Rolla"]


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def json_value(value):
    return json.loads(json.dumps(value))


def control(space):
    return space["pc"] if space["pc"] is not None else space["home_side"]


def physical(view):
    names = {f.name for f in fields(SpaceState)}
    b = SimpleNamespace(spaces={n: SpaceState(**{k: deepcopy(v) for k, v in s.items() if k in names}) for n, s in view["spaces"].items()}, cavalry=deepcopy(view["cavalry"]), turn=view["turn"], event_flags=deepcopy(view["event_flags"]), destroyed_resources=list(view["destroyed_resources"]))
    b.control_of = lambda n: b.spaces[n].control
    return b


def resolver(board, graph):
    return SupplyResolver(board, graph, NavalResolver(board, graph), event117_active=board.event_flags.get("st_marks_blockade_runner", False))


def total_sp(view, name, side):
    s = view["spaces"][name]
    return s["infantry"][side] + sum(view["cavalry"][c]["sp"] for c in s["cavalry"] if view["cavalry"][c]["side"] == side)


def pc_count(view, state, side, weighted_virginia=False):
    return sum(2 if weighted_virginia and state == "Virginia" and side == "USA" and n in {"Winchester, VA", "Staunton", "Strasburg"} else 1 for n, s in view["spaces"].items() if s["state"] == state and control(s) == side)


def ordinary_sw(before, delta):
    if delta > 0:
        return {"value": before["value"] + delta + (2 if before["direction"] == "-" else 0), "direction": "+"}
    if delta < 0:
        return {"value": before["value"] + delta - (3 if before["direction"] == "+" else 0), "direction": "-"}
    return deepcopy(before)


def parse_execution(text):
    decoder, values = json.JSONDecoder(), []
    rest = text.strip()
    while rest:
        value, end = decoder.raw_decode(rest)
        values.append(value)
        rest = rest[end:].strip()
    return values


def main():
    inputs, wrappers, views, receipts, executions, checks = {}, {}, {}, {}, {}, []

    def read(path):
        p = ROOT / path
        inputs[path] = sha256(p.read_bytes()).hexdigest()
        return json.loads(p.read_text())

    def confirm(name, condition, actual_index=None):
        assert condition, name
        checks.append({"name": name, "status": "confirmed", **({"actual_index": actual_index} if actual_index is not None else {})})

    def view(path):
        wrapper = read(path)
        confirm("Canonical public wrapper " + path, digest(wrapper["view"]) == wrapper["public_view_hash"])
        wrappers[path] = wrapper
        return wrapper["view"]

    a56 = view("evidence/pass24/public_CSA_after055.json")
    b56 = view("evidence/pass24/public_CSA_after056.json")
    r56 = read("evidence/pass24/CSA015_actual_receipt.json")
    for side in SIDES:
        for i in PHASES:
            for when in ("before", "after"):
                views[side, when, i] = view(f"evidence/pass25/public_{side}_{when}{i:03}.json")
    side_keys = {"own_hand", "opponent_card_count", "objectives", "own_special_eligibility", "face_up_dispatch", "dispatch_draw_count", "dispatch_discards"}
    for i, phase in PHASES.items():
        receipts[i] = read(f"evidence/pass25/end_phase_{i:03}_{phase}_receipt.json")
        path = f"evidence/pass25/end_phase_{i:03}_{phase}_execution.txt"
        inputs[path] = sha256((ROOT / path).read_bytes()).hexdigest()
        executions[i] = parse_execution((ROOT / path).read_text())
        for when in ("before", "after"):
            usa, csa = views["USA", when, i], views["CSA", when, i]
            confirm(f"Both public sides agree on all common {when} facts", {k: v for k, v in usa.items() if k not in side_keys} == {k: v for k, v in csa.items() if k not in side_keys}, i)
            confirm(f"Both hands empty/no resolving card at {when} mandatory phase", all(v["own_hand"] == [] and v["opponent_card_count"] == 0 and v["resolving_cards"] == [] for v in (usa, csa)), i)
        a, b = views["CSA", "before", i], views["CSA", "after", i]
        confirm("Exact reached phase order and turn3 retained", a["phase"] == phase and b["phase"] == NEXT[i] and a["turn"] == b["turn"] == 3 and a["scenario"] == b["scenario"] == "1861", i)
        event, summary = executions[i]
        confirm("Actual accepted execution index/receipt binds supplied public transition", event["accepted"] is True and event["index"] == i and event["receipt"] == receipts[i] and event["phase"] == b["phase"] and summary["accepted_operator_choices"] == i and summary["phase"] == b["phase"] and summary["game_over_flag"] == b["game_over"], i)
        confirm("Execution normal_plays is final-turn11, with legacy counters preserved", summary["normal_plays"] == sum(b["normal_round"].values()) == 11 and summary["complete_games"] == summary["automated_games"] == 0, i)
        confirm("Phase receipt is implemented", receipts[i]["implemented"] is True, i)
        if i > 57:
            confirm("CSA/USA public phase chain is continuous", all(views[side, "before", i] == views[side, "after", i - 1] for side in SIDES), i)
    confirm("Actual56 joins exact before057 CSA public position", b56 == views["CSA", "before", 57], 56)

    # Actual56: last real card; seven raw PCs do not adjudicate a state early.
    cards = {c["number"]: c for c in read("data/module_cards.json")}
    confirm("Last held103 is real3OC and opponent already has no cards", a56["own_hand"] == [103] and cards[103]["ops"] == 3 and a56["opponent_card_count"] == 0 and a56["phase"] == "strategy" and a56["current_side"] == "CSA", 56)
    expected56 = deepcopy(a56)
    for n in TARGETS56:
        s = a56["spaces"][n]
        confirm(n + " is an empty neutral unfortified Missouri11.3A target", s["state"] == "Missouri" and control(s) is None and not any(s["infantry"].values()) and not s["generals"] and not s["cavalry"] and s["fort"] is None and not s["coastal_fort"], 56)
        expected56["spaces"][n]["pc"] = "CSA"
    expected56["own_hand"] = []
    expected56["strategy_discard"].append(103)
    expected56["normal_round"]["CSA"] += 1
    expected56["strategy_round"] += 1
    expected56["current_side"] = None
    expected56["phase"] = "capital_relocation"
    confirm("Complete actual56 public diff is only threePCs/oneOC/oneclock/mandatory phase start", b56 == expected56, 56)
    confirm("Actual56 receipt confirms exact neutral-border targets and no SW/resource/fort/LOC effect", r56["implemented"] is True and r56["details"]["targets"] == TARGETS56 and r56["details"]["ops"] == 3 and r56["details"]["conversions"] == [{"space": n, "side": "CSA", "eligibility": "neutral_border_11.3A", "before_control": None, "after_control": "CSA"} for n in TARGETS56] and all(r56["details"][k] == [] for k in ("supply_checks", "resources_destroyed", "coastal_captures", "weapons_removed", "sw_transactions")), 56)
    confirm("MO raw CSA PC4→7 without premature control/first-control/SW award", pc_count(a56, "Missouri", "CSA") == 4 and pc_count(b56, "Missouri", "CSA") == 7 and b56["state_control"]["Missouri"] is None and b56["border_first_control"]["Missouri"] is None and b56["sw"] == a56["sw"], 56)

    #57: capitals already legally present, no relocation or SW transaction.
    a, b = views["CSA", "before", 57], views["CSA", "after", 57]
    e = deepcopy(a); e["phase"] = NEXT[57]
    confirm("Only phase changes when no capital is displaced", b == e and receipts[57]["details"] == {"placements": [], "sw_transactions": [], "supply_checks": []}, 57)
    confirm("Both actual capitals remain controlled with no enemy SP", all(a["capitals"][side] is not None and control(a["spaces"][a["capitals"][side]]) == side and total_sp(a, a["capitals"][side], "CSA" if side == "USA" else "USA") == 0 for side in SIDES), 57)

    graph = MapGraph.load()
    #58: reproduce only the recorded public facts for sequential LOC proof.
    a, b = views["CSA", "before", 58], views["CSA", "after", 58]
    e = deepcopy(a); e["phase"] = NEXT[58]
    board = physical(a); proof58 = []
    conversions = receipts[58]["details"]["conversions"]
    confirm("Exactly actual CharlestonWV and Weston infantry occupation conversions", conversions == [{"space": "Charleston, WV", "side": "USA"}, {"space": "Weston", "side": "USA"}], 58)
    for entry in conversions:
        n, side = entry["space"], entry["side"]
        confirm(n + " contains actual USA infantry before conversion", a["spaces"][n]["infantry"][side] > 0 and a["spaces"][n]["state"] == "West Virginia", 58)
        proof = resolver(board, graph).loc(side, n)
        confirm(n + " independent positive LOC matches actual sequential query", proof.status == "supplied" and receipts[58]["details"]["supply_checks"][len(proof58)] == {"side": side, "space": n, "result": json_value(proof.to_dict())}, 58)
        proof58.append(json_value(proof.to_dict()))
        board.spaces[n].pc = side
        e["spaces"][n]["pc"] = side
    confirm("Complete step1 diff only two USA PCs and phase; no resource/coastal/SW bonus", b == e and all(receipts[58]["details"][k] == [] for k in ("resources_destroyed", "coastal_captures", "cavalry_pc_removals", "sw_transactions")), 58)
    confirm("WV raw PCs3USA/4CSA become5USA/2CSA before state check", pc_count(a, "West Virginia", "USA") == 3 and pc_count(a, "West Virginia", "CSA") == 4 and pc_count(b, "West Virginia", "USA") == 5 and pc_count(b, "West Virginia", "CSA") == 2 and b["state_control"]["West Virginia"] == "CSA", 58)

    #59: real permanent-control histories and player-ordered SW, no extras.
    a, b = views["CSA", "before", 59], views["CSA", "after", 59]
    d = receipts[59]["details"]
    tree = ast.parse((ROOT / "src/simulation/state_control.py").read_text())
    parameters = next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "STATE_PARAMETERS" for t in n.targets))
    confirm("Published border thresholds/SW and actual qualifying counts", {n: parameters[n] for n in ("Missouri", "Kentucky", "West Virginia")} == {"Missouri": {"threshold": 7, "sw": 10}, "Kentucky": {"threshold": 7, "sw": 10}, "West Virginia": {"threshold": 4, "sw": 5}} and pc_count(a, "Missouri", "CSA") == 7 and pc_count(a, "Kentucky", "CSA") == 1 and pc_count(a, "West Virginia", "USA") == 5, 59)
    confirm("Actual MO firstCSA and WV CSA-first→USA histories", a["border_first_control"]["Missouri"] is None and a["border_first_control"]["West Virginia"] == "CSA" and d["state_changes"] == [{"state": "Missouri", "before": None, "after": "CSA", "first": "CSA"}, {"state": "West Virginia", "before": "CSA", "after": "USA", "first": "CSA"}], 59)
    e = deepcopy(a); e["phase"] = NEXT[59]
    e["state_control"].update({"Missouri": "CSA", "West Virginia": "USA"})
    e["border_first_control"]["Missouri"] = "CSA"
    fill = [{"space": "Springfield, MO", "before": None, "after": "CSA"}, {"space": "St. Joseph", "before": None, "after": "CSA"}, {"space": "St. Louis", "before": "USA", "after": "CSA"}]
    confirm("Only actual first-MO fill/removal list applied", d["border_pc_changes"] == fill, 59)
    for change in fill:
        n = change["space"]
        confirm(n + " has no enemy force/fort/general blocking first-control fill", total_sp(a, n, "USA") == 0 and a["spaces"][n]["fort"] != "USA" and not any(a["generals"][g]["side"] == "USA" for g in a["spaces"][n]["generals"]), 59)
        e["spaces"][n]["pc"] = "CSA"
    expected_order = {"USA": [("convert CSA-first West Virginia", 5)], "CSA": [("lose CSA-first West Virginia", -5), ("first control Missouri", 10)]}
    for side in SIDES:
        tx = d["sw_transactions"][side]
        confirm(side + " exact actual transaction causes/bases and legal same-step order", [(t["cause"], t["base"]) for t in tx] == expected_order[side], 59)
        value = deepcopy(a["sw"][side])
        for t in tx:
            confirm(side + " independent12.4 transaction " + t["cause"], t["before"] == value and t["after"] == ordinary_sw(value, t["base"]), 59)
            value = ordinary_sw(value, t["base"])
        e["sw"][side] = value
    confirm("Step2 complete diff gives USA107plus and CSA103plus only", b == e and b["sw"] == {"USA": {"value": 107, "direction": "+"}, "CSA": {"value": 103, "direction": "+"}}, 59)
    original_csa_counts = {n: pc_count(a, n, "USA", True) for n in parameters if n not in {"Missouri", "Kentucky", "West Virginia"}}
    north = ("Illinois", "Indiana", "Ohio", "Maryland", "Pennsylvania", "New Jersey", "Delaware")
    north_counts = {n: pc_count(a, n, "CSA") for n in north}
    confirm("No originalCSA threshold or originalUnion threePC award qualifies", all(original_csa_counts[n] < parameters[n]["threshold"] for n in original_csa_counts) and all(c < 3 for c in north_counts.values()) and d["conditions"] == [], 59)
    confirm("Actual ColumbusKY CSAfort denies Mississippi bonus; no history/award change", a["spaces"]["Columbus, KY"]["fort"] == "CSA" and d["mississippi"]["status"] == "denied" and d["mississippi"]["witness"] == "Columbus, KY" and a["mississippi_bonus_awarded"] == b["mississippi_bonus_awarded"] is False, 59)
    confirm("Final Missouri all10CSA PCs, Kentucky uncontrolled, WV firstCSA history retained", pc_count(b, "Missouri", "CSA") == 10 and pc_count(b, "Missouri", "USA") == 0 and b["state_control"]["Kentucky"] is None and b["border_first_control"]["West Virginia"] == "CSA", 59)

    #60:5 weariness plus3 fortune; EP is actually false.
    a, b = views["CSA", "before", 60], views["CSA", "after", 60]
    e = deepcopy(a); e["phase"] = NEXT[60]; e["sw"]["USA"] = ordinary_sw(a["sw"]["USA"], -5)
    tx60 = [{"side": "USA", "base": -5, "cause": "Fall war weariness", "before": {"value": 107, "direction": "+"}, "after": {"value": 99, "direction": "-"}}]
    confirm("Only actual Fall USA weariness107plus→99minus; no EP guilt", b == e and a["emancipation"] is False and receipts[60]["details"]["transactions"] == tx60 and b["sw"]["CSA"] == {"value": 103, "direction": "+"}, 60)

    #61: derive all normal/forage losses from actual public units, not forecasts.
    a, b = views["CSA", "before", 61], views["CSA", "after", 61]
    e = deepcopy(a); e["phase"] = NEXT[61]
    d61 = receipts[61]["details"]
    board = physical(a)
    expected_loss_rows, proof61, derived_losses = [], [], {side: 0 for side in SIDES}
    for n in sorted(a["spaces"]):
        for side in SIDES:
            initial = total_sp(a, n, side)
            if initial <= 2:
                continue
            loss = 1 if initial <= 6 else 2
            after_normal = initial - loss
            confirm(n + "/" + side + " actual infantry can pay normal loss without cavalry", a["spaces"][n]["infantry"][side] >= loss, 61)
            e["spaces"][n]["infantry"][side] -= loss
            board.spaces[n].infantry[side] -= loss
            derived_losses[side] += loss
            supply_note = "immaterial: new strength at most2"
            if after_normal > 2:
                proof = resolver(board, graph).loc(side, n)
                confirm(n + "/" + side + " actual post-normal positive LOC prevents forage", proof.status == "supplied", 61)
                proof61.append({"side": side, "space": n, "result": json_value(proof.to_dict())})
                supply_note = "ordinary LOC"
            expected_loss_rows.append({"side": side, "space": n, "initial_sp": initial, "normal_loss": loss, "after_normal": after_normal, "forage_loss": 0, "final_sp": after_normal, "loss_choices": [{"side": side, "space": n, "infantry_losses": loss, "cavalry_losses": [], "cause": "normal attrition9.1", "sw_transactions": []}], "supply": supply_note})
    confirm("Every actual attrition loss/choice/LOC receipt exactly matches independent derivation", d61["losses"] == expected_loss_rows and d61["supply_checks"] == proof61, 61)
    confirm("Complete attrition public diff is only paid infantry and phase", b == e, 61)
    confirm("No material Valley/coastal-forage interpretation invoked", d61["valley_space"] is None and d61["valley_used"] is False and d61["coastal_forage_exempt"] is None and not all(control(a["spaces"][n]) == "CSA" for n in ("Winchester, VA", "Staunton", "Strasburg")) and all(total_sp(a, n, side) <= 2 for n, s in a["spaces"].items() if s["coastal_fort"] for side in SIDES), 61)
    before_infantry = {side: sum(s["infantry"][side] for s in a["spaces"].values()) for side in SIDES}
    after_infantry = {side: sum(s["infantry"][side] for s in b["spaces"].values()) for side in SIDES}
    confirm("Actual infantry26USA/24CSA→22/22 pays4USA+2CSA, cavalry preserved", before_infantry == {"USA": 26, "CSA": 24} and after_infantry == {"USA": 22, "CSA": 22} and derived_losses == {"USA": 4, "CSA": 2} and a["cavalry"] == b["cavalry"] and sum(c["sp"] for c in b["cavalry"].values() if c["side"] == "CSA") == 1, 61)
    density = []
    for n, s in b["spaces"].items():
        for side in SIDES:
            generals = [g for g in s["generals"] if b["generals"][g]["side"] == side]
            if not generals and not s["army"]:
                continue
            sp = total_sp(b, n, side)
            army = s["army"] is not None and b["armies"][s["army"]]["side"] == side
            if not generals and not army:
                continue
            confirm(n + "/" + side + " actual postattrition organizational floor", len(generals) <= sp + (3 if army else 1) and (sp > 0 or (not army and (s["fort"] == side or s["coastal_fort"]))), 61)
            density.append({"space": n, "side": side, "SP": sp, "generals": len(generals), "army": s["army"] if army else None})
    confirm("No general/cavalry loss, Army elimination or return-track/SW consequence", all(a[k] == b[k] for k in ("generals", "cavalry", "armies", "sw", "army_return_track", "cavalry_sp_return_track")), 61)

    #62: independent literal predicates and exact terminal transition.
    a, b = views["CSA", "before", 62], views["CSA", "after", 62]
    union_control = all(b["state_control"][n] == "USA" for n in ("Missouri", "Kentucky", "West Virginia"))
    csa_control = all(b["state_control"][n] == "CSA" for n in ("Missouri", "Kentucky"))
    union_sw = b["sw"]["CSA"]["value"] < 80
    csa_sw = b["sw"]["USA"]["value"] < 85
    confirm("Actual strict13.2 branches all false, not an ambiguous simultaneous ending", not any((union_control, csa_control, union_sw, csa_sw)) and {n: b["state_control"][n] for n in ("Missouri", "Kentucky", "West Virginia")} == {"Missouri": "CSA", "Kentucky": None, "West Virginia": "USA"} and b["sw"] == {"USA": {"value": 99, "direction": "-"}, "CSA": {"value": 103, "direction": "+"}}, 62)
    expected_result = {"winner": "DRAW", "rule": "13.2", "checkpoint": "turn_end", "reason": "Neither side meets its scenario victory conditions"}
    e = deepcopy(a); e.update(phase="game_over", game_over=True, result=expected_result)
    confirm("Exact actual terminal transition is draw/stop, noTurn4 or extra effect", b == e and b["turn"] == 3 and b["current_side"] is None and receipts[62]["details"] == {"turn": 3, "terminal": True, "result": expected_result}, 62)
    victory_tree = ast.parse((ROOT / "src/simulation/victory.py").read_text())
    scorer = next(n for n in ast.walk(victory_tree) if isinstance(n, ast.FunctionDef) and n.name == "score_1861")
    assigned = {t.id: ast.unparse(n.value) for n in ast.walk(scorer) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    confirm("Static13.2 scorer retains literal strict thresholds and both-true ambiguity guard", assigned["union"] == "all((controls[name] == 'USA' for name in names)) or confederate_sw < 80" and assigned["confederate"] == "all((controls[name] == 'CSA' for name in names[:2])) or union_sw < 85" and "if union and confederate:" in ast.unparse(scorer), 62)
    alive_resources = [n for n, s in b["spaces"].items() if s["resource_value"] is not None and s["resource_value"] > 0 and not s["resource_destroyed"]]
    confirm("No material Campaign automatic-condition conflict in actual endpoint", b["sw"]["CSA"]["value"] > 0 and not b["sw"]["CSA"]["value"] > 2 * b["sw"]["USA"]["value"] and "Richmond" in alive_resources and b["scenario"] == "1861", 62)

    # The legacy CLI is read as source evidence, never run or repaired here.
    cli = (ROOT / "scripts/run_operator_pilot.py").read_text()
    confirm("Legacy CLI complete_games is hardcoded0 and normal_plays is current-turn sum", "'normal_plays':sum(state.normal_round.values())" in cli and "'complete_games':0,'automated_games':0,'game_over_flag':state.game_over" in cli)
    static_files = ["research/rules_2024_layout.txt", "research/official_rules_2024.pdf", "data/rules_profile.json", "data/module_spaces.json", "data/simulation/map_east.json", "data/simulation/map_center.json", "data/simulation/map_west.json", "data/simulation/naval_network.json", "src/phase_math.py", "src/simulation/administration.py", "src/simulation/phases.py", "src/simulation/phase_actions.py", "src/simulation/state_control.py", "src/simulation/political_action.py", "src/simulation/turns.py", "src/simulation/state.py", "src/simulation/supply.py", "src/simulation/naval.py", "src/simulation/victory.py", "scripts/run_operator_pilot.py"]
    for p in static_files:
        inputs[p] = sha256((ROOT / p).read_bytes()).hexdigest()
    final_hash = wrappers["evidence/pass25/public_CSA_after062.json"]["public_view_hash"]
    result = {"status": "frozen_actual56_and_57_through62_nonambiguous_operator_draw",
              "actual_indices_reviewed": [56, 57, 58, 59, 60, 61, 62],
              "checks": checks, "bounded_checks_confirmed": len(checks),
              "final_CSA_public_hash": final_hash,
              "actual56": {"card": 103, "use": "OC", "targets": TARGETS56, "Missouri_CSA_PC": [4, 7], "state_or_SW_award": False, "both_hands_after": 0},
              "phase58_independent_LOC": proof58,
              "phase59": {"MO_final_PC": {"CSA": 10, "USA": 0}, "WV_final_PC": {"CSA": 2, "USA": 5}, "original_CSA_USA_weighted_PC_counts": original_csa_counts, "original_Union_CSA_PC_counts": north_counts, "SW_transactions": receipts[59]["details"]["sw_transactions"]},
              "phase60": receipts[60]["details"],
              "actual_attrition": {"rows": expected_loss_rows, "independent_LOC": proof61, "infantry_before": before_infantry, "infantry_after": after_infantry, "infantry_paid": derived_losses, "CSA_cavalry_SP_after": 1, "cavalry_general_loss": False, "postattrition_density": density},
              "actual_terminal": {"turn": 3, "phase": "game_over", "state_control": {n: b["state_control"][n] for n in ("Missouri", "Kentucky", "West Virginia")}, "SW": b["sw"], "union_control_condition": union_control, "union_SW_condition": union_sw, "Confederate_control_condition": csa_control, "Confederate_SW_condition": csa_sw, "ambiguous_simultaneous": False, "result": expected_result, "Turn4_entered": False},
              "completion_accounting": {"completed_operator_1861_scenarios_this_run": 1, "automated_games": 0, "full_Campaigns": 0, "accepted_operator_records_reported_by_actual62_execution": 62, "Fall_normal_plays_independently_visible": 11, "Fall_by_side": b["normal_round"], "lifetime_normal_plays": 28, "lifetime_count_basis": "Root's previously accepted17-normal-play prefix + independently visible11Fall normal plays; entire history not recounted from these bounded inputs", "CLI_normal_plays11_scope": "Current-turn sum, not lifetime", "CLI_complete_games0": "Known stale hardcoded report, not the reached terminal predicate", "publication_gate": "Metrics reconciliation and coherent save remain separate owner tasks; not changed here", "win_rate_or_balance_estimate": None},
              "source_profile_scope": "Named1861 end13.2 after attrition.3.6/17.2 short-scenario applicability question remains explicitly unchanged; actual supplied ending triggers no conflicting Campaign automatic condition",
              "source_and_input_bindings": inputs,
              "private_journal_other_hand_future_RNG_read": False,
              "game_phase_action_or_test_execution": False, "source_test_package_or_metrics_edits": False,
              "limits": ["Only supplied final public transitions and receipts audited; not a re-audit of all62 historical records or a new full-source/test certification", "Current physical-component parity and unresolved unused rules branches remain in declared profile", "One supervised operator scenario is not an autonomous-game or difficulty/win-rate sample", "No independent private-deck or RNG-state equality check claimed from public-only inputs"]}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": result["status"], "bounded_checks_confirmed": len(checks), "result": expected_result, "final_infantry": after_infantry, "CSA_cavalry_SP": 1, "completed_operator_scenarios_this_run": 1, "automated_games": 0, "full_Campaigns": 0, "game_execution": False}, indent=2))


if __name__ == "__main__":
    main()
