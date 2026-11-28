"""Independent final Confederate Spring action and all actual end-turn phases.

This source-qualified audit accepts exactly one completed 1861 Spring turn,
not an 1861 scenario, Campaign, unattended game or strength sample.
"""
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import asdict
import hashlib, json, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    folder = ROOT/"evidence/pass13/operator_pilot"
    journal = json.loads((folder/"journal.json").read_text())
    records = {r["index"]: r for r in journal["records"]}
    snapshots = {n: WorldState.from_dict(json.loads((folder/f"private_after_{n:03}.json").read_text())) for n in range(7, 15)}
    choice = json.loads((folder/"CSA_004.json").read_text())
    before = snapshots[7].clone()
    prepare_normal_dispatch(before)
    after = snapshots[8]
    view = policy_view(before, "CSA")
    checks = []
    def check(name, value):
        assert value, name
        checks.append(name)
    check("full actual last-card journal hashes", before.canonical_hash() == records[8]["before_state"] and after.canonical_hash() == records[8]["after_state"])
    check("exact own public actor hash", digest(view) == choice["public_view_hash"])
    check("no hidden opposing identity or random future in view", not any(k in view for k in ("opponent_hand", "seed", "deck", "dice_rng_state", "general_rng_state")))
    check("actual last held98 spent as two OC", before.hands["CSA"] == [98] and choice["card_number"] == 98 and choice["use"] == "OC" and records[8]["receipt"]["details"]["ops"] == 2)
    check("actual opponent publicly exhausted", view["opponent_card_count"] == 0 and not before.hands["USA"])
    check("two-play commitment finishes without refresh", before.objectives["CSA"] == {"target": "West Virginia", "plays_remaining": 1} and after.objectives["CSA"] == {"target": None, "plays_remaining": 0})
    targets = ("Lewisburg", "Parkersburg")
    check("actual two sequential neutral Border placements", tuple(choice["payload"]["targets"]) == targets and all(before.spaces[n].state == "West Virginia" and before.spaces[n].control is None and before.spaces[n].fort is None and not any(before.spaces[n].infantry.values()) for n in targets))
    check("ascending eligible active-objective tie", tuple(sorted(n for n, s in before.spaces.items() if s.state == "West Virginia" and s.control is None and not s.infantry["USA"] and s.fort is None)[:2]) == targets and view["face_up_dispatch"]["tie_direction"] == "ascending")
    check("exact only selected two PC fields change", all((asdict(s) | {"pc": "CSA"}) == asdict(after.spaces[n]) if n in targets else asdict(s) == asdict(after.spaces[n]) for n, s in before.spaces.items()))
    check("four-space threshold reached but no state award before checkpoint", sum(s.control == "CSA" for s in after.spaces.values() if s.state == "West Virginia") == 4 and before.state_control == after.state_control and after.state_control["West Virginia"] is None and before.border_first_control == after.border_first_control)
    check("actual occupied Union PC preserved", after.spaces["Charleston, WV"].control == "USA" and after.spaces["Charleston, WV"].infantry["USA"] == 1)
    check("no infantry movement or loss on last OC", before.total_infantry("USA") == after.total_infantry("USA") == 18 and before.total_infantry("CSA") == after.total_infantry("CSA") == 16)
    check("only actual98 discard no replacement removal reshuffle", after.deck.discard == before.deck.discard+[98] and before.deck.draw_pile == after.deck.draw_pile and len(after.deck.draw_pile) == 122 and before.deck.rng_state == after.deck.rng_state and before.deck.removed == after.deck.removed)
    check("all hands exhausted after four real cards per side", after.hands == {"USA": [], "CSA": []} and after.normal_round == {"USA": 4, "CSA": 4} and after.strategy_round == 8)
    check("proper next mandatory capital segment no free normal play", after.phase == "capital_relocation" and after.current_side is None and after.turn == 1)
    check("no dice general reveal or #98 blockade effect", before.dice_rng_state == after.dice_rng_state and before.general_rng_state == after.general_rng_state and before.blockade == after.blockade == 0 and before.event_flags == after.event_flags)
    check("no premature SW", before.sw == after.sw == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 96, "direction": "-"}} and not records[8]["receipt"]["details"]["sw_transactions"])
    check("command fort resource capital physicals unchanged", before.generals == after.generals and before.armies == after.armies and before.cavalry == after.cavalry and before.available_forts == after.available_forts and before.capitals == after.capitals and before.destroyed_resources == after.destroyed_resources)
    check("last-card play is not a completed game", not after.game_over and after.result is None)
    csa_checks = list(checks)
    csa_out = {"schema": 1, "accepted_actual_play": "CSA_004", "checked_utc": datetime.now(timezone.utc).isoformat(), "checks_passed": len(checks), "checks": checks, "public_view_hash": digest(view), "completed_games": 0}
    (ROOT/"evidence/pass13/operator_review_CSA_004_public_before.json").write_text(json.dumps({"public_view_hash": digest(view), "view": view}, indent=2)+"\n")

    phase_rows = []
    phases = ("capital_relocation", "political_pc", "political_state", "political_weariness", "attrition", "turn_end", "reinforcement_A_USA")
    conserved_fields = ("generals", "armies", "cavalry", "capitals", "blockade", "amphibious", "event_flags", "available_forts", "fort_return_track", "army_return_track", "cavalry_sp_return_track", "destroyed_resources", "objectives")
    for index in range(9, 15):
        b, a = snapshots[index-1], snapshots[index]
        r = records[index]
        phase_checks = []
        def pcheck(name, value):
            assert value, f"phase{index}: {name}"
            phase_checks.append(name)
        pcheck("exact journal pre/post hash chain", b.canonical_hash() == r["before_state"] and a.canonical_hash() == r["after_state"] and r["before_state"] == records[index-1]["after_state"])
        pcheck("exact public phase input hash", digest(policy_view(b, r["choice"]["side"])) == r["choice"]["public_view_hash"])
        pcheck("actual ordered official segment", b.phase == phases[index-9] and a.phase == phases[index-8] and r["command"] == "phase")
        pcheck("no invented normal action", b.strategy_round == a.strategy_round == 8 and b.normal_round == a.normal_round == {"USA": 4, "CSA": 4} and b.current_side is a.current_side is None)
        pcheck("no phase card draw payment reshuffle", b.hands == a.hands == {"USA": [], "CSA": []} and asdict(b.deck) == asdict(a.deck))
        pcheck("no random roll or concealed arrival", b.dice_rng_state == a.dice_rng_state and b.general_rng_state == a.general_rng_state and b.blind_arrivals == a.blind_arrivals)
        pcheck("physical command counters resources unchanged", all(getattr(b, name) == getattr(a, name) for name in conserved_fields))
        pcheck("no early game result", not a.game_over and a.result is None and a.scenario == "1861")
        if index in (9, 10, 12, 14):
            pcheck("no board mutation at immaterial segment", all(asdict(s) == asdict(a.spaces[n]) for n, s in b.spaces.items()))
            pcheck("SW unchanged", b.sw == a.sw)
            pcheck("state PC control stable", b.state_control == a.state_control and b.border_first_control == a.border_first_control)
            if index == 9:
                pcheck("no capital flight or replacement required", a.capitals == {"USA": "Washington, DC", "CSA": "Richmond"} and r["receipt"]["details"]["placements"] == [])
            elif index == 10:
                pcheck("all occupied supplied gains already paid no new conversion", r["receipt"]["details"]["conversions"] == [] and r["receipt"]["details"]["cavalry_pc_removals"] == [])
            elif index == 12:
                pcheck("Spring has no Fall weariness or guilt", b.turn == 1 and r["receipt"]["details"]["transactions"] == [])
            else:
                pcheck("actual next turn advances but no Summer reinforcements yet", b.turn == 1 and a.turn == 2 and a.phase == "reinforcement_A_USA" and a.total_infantry("USA") == 17 and a.total_infantry("CSA") == 15)
        elif index == 11:
            pcheck("actual firstCSA WestVirginia control only", a.state_control == b.state_control | {"West Virginia": "CSA"} and a.border_first_control == b.border_first_control | {"West Virginia": "CSA"})
            pcheck("only empty Weston Wheeling gain PCs", all((asdict(s) | {"pc": "CSA"}) == asdict(a.spaces[n]) if n in ("Weston", "Wheeling") else asdict(s) == asdict(a.spaces[n]) for n, s in b.spaces.items()))
            pcheck("enemy occupied Charleston marker retained per12.1.3", a.spaces["Charleston, WV"].control == "USA" and a.spaces["Charleston, WV"].infantry["USA"] == 1 and sum(s.control == "CSA" for s in a.spaces.values() if s.state == "West Virginia") == 6)
            pcheck("actual +5 with fortune givesCSA96minus to103plus", b.sw == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 96, "direction": "-"}} and a.sw == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 103, "direction": "+"}})
            pcheck("Columbus still denies full Mississippi one-time bonus", not a.mississippi_bonus_awarded and r["receipt"]["details"]["mississippi"]["status"] == "denied" and r["receipt"]["details"]["mississippi"]["witness"] == "Columbus, KY")
            pcheck("no SP lost to state control", a.total_infantry("USA") == b.total_infantry("USA") == 18 and a.total_infantry("CSA") == b.total_infantry("CSA") == 16)
        else:
            expected_board = True
            for name, s in b.spaces.items():
                expected = asdict(s)
                if name == "Washington, DC": expected["infantry"]["USA"] -= 1
                if name == "Manassas": expected["infantry"]["CSA"] -= 1
                expected_board &= expected == asdict(a.spaces[name])
            pcheck("only correct9.1 Manassas3to2 Washington5to4 losses", expected_board and a.spaces["Manassas"].infantry["CSA"] == 2 and a.spaces["Washington, DC"].infantry["USA"] == 4)
            pcheck("actual both sides one infantry removed", a.total_infantry("USA") == b.total_infantry("USA")-1 == 17 and a.total_infantry("CSA") == b.total_infantry("CSA")-1 == 15)
            pcheck("all other actual stacks at most2 after normal loss", all(sum(s.infantry.values()) <= 2 for n, s in a.spaces.items() if n != "Washington, DC"))
            supply = SupplyResolver(a, MapGraph.load(), NavalResolver(a, MapGraph.load())).loc("USA", "Washington, DC")
            pcheck("actual positive Washington LOC prevents forage", supply.status == "supplied" and next(x for x in r["receipt"]["details"]["losses"] if x["side"] == "USA")["forage_loss"] == 0)
            pcheck("Valley and coastal-forage ambiguity immaterial here", r["receipt"]["details"]["valley_used"] is False and b.spaces["Winchester, VA"].infantry["CSA"] == 1 and sum(s.infantry["CSA"] > 2 for s in a.spaces.values()) == 0)
            pcheck("no SW or state change from attrition", b.sw == a.sw and b.state_control == a.state_control and b.border_first_control == a.border_first_control)
        a.validate()
        pcheck("actual state card and component invariants validate", True)
        phase_rows.append({"index": index, "phase": b.phase, "checks_passed": len(phase_checks), "checks": phase_checks, "before_state": b.canonical_hash(), "after_state": a.canonical_hash()})

    final = snapshots[14]
    graph = MapGraph.load()
    naval = NavalResolver(final, graph)
    check("eight real cards exactly in order", final.deck.discard == [58, 17, 66, 61, 64, 16, 35, 98] and len(final.deck.draw_pile) == 122 and final.deck.removed == [])
    check("actual final physical infantry17USA15CSA", final.total_infantry("USA") == 17 and final.total_infantry("CSA") == 15)
    check("lower river remains denied Ohio supplied", naval.naval_control("New Orleans") is False and naval.naval_control("Vicksburg") is False and naval.naval_control("Charleston, WV") is True)
    check("one complete Spring turn zero complete1861scenarios", final.turn == 2 and final.phase == "reinforcement_A_USA" and final.scenario == "1861" and not final.game_over)
    csa_out["source_hashes"] = {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/political_action.py", "docs/DESIGN_SPECIFICATION.md", "evidence/pass13/operator_pilot/CSA_004.json", "evidence/pass13/operator_pilot/private_after_007.json", "evidence/pass13/operator_pilot/private_after_008.json")}
    (ROOT/"evidence/pass13/operator_review_CSA_004.json").write_text(json.dumps(csa_out, indent=2)+"\n")
    out = {"schema": 1, "checked_utc": datetime.now(timezone.utc).isoformat(), "status": "actual8normalplays6mandatorysegmentscompleteSpring1861only", "final_state_hash": final.canonical_hash(), "last_CSA_play_checks": len(csa_checks), "endturn_global_checks": checks[len(csa_checks):], "phase_checks_passed": sum(x["checks_passed"] for x in phase_rows), "phases": phase_rows,
           "final_public_position": {"scenario": final.scenario, "turn": final.turn, "phase": final.phase, "infantry": {s: final.total_infantry(s) for s in ("USA", "CSA")}, "sw": final.sw, "WestVirginia": final.state_control["West Virginia"], "WestVirginia_PC": {n: s.control for n, s in final.spaces.items() if s.state == "West Virginia"}, "hands": {s: len(final.hands[s]) for s in ("USA", "CSA")}, "StrategyDrawCount": len(final.deck.draw_pile), "discard": final.deck.discard},
           "unique_actual_normal_plays": 8, "unique_actual_mandatory_segments": 6, "completed_game_turns": 1, "completed_scenarios": 0, "completed_campaigns": 0, "automated_completed_games": 0, "one_sp_guard_adopted": False,
           "source_hashes": {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/phase_actions.py", "src/simulation/phases.py", "src/simulation/state_control.py", "src/simulation/victory.py", "src/simulation/supply.py", "src/simulation/naval.py", "research/rules_2024_layout.txt", "evidence/pass13/operator_pilot/private_after_014.json")},
           "checker_correction": "Initial audit script used nonexistent abbreviated Winchester; corrected to exact map identity Winchester, VA. This was a checker KeyError, not a game-engine rule failure or new play.",
           "limits": ["Operators selected moves from own snapshots; this was not an unattended policy engine game", "Eight actions and one Spring turn do not establish balance win rates or full1861/Campaign rules coverage", "Module2014map with locally source-qualified routes; complete current physical2024parity still unproven", "Original weak one-SP endpoint preserved; separate15-case guard proposal not adopted"]}
    (ROOT/"evidence/pass13/operator_review_spring_phases.json").write_text(json.dumps(out, indent=2)+"\n")
    print(json.dumps({"CSA_004_checks": len(csa_checks), "phase_checks": out["phase_checks_passed"], "endturn_global_checks": len(out["endturn_global_checks"]), "infantry": out["final_public_position"]["infantry"], "completed_turns": 1, "completed_games": 0}))


if __name__ == "__main__":
    main()
