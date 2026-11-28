"""Independent audits of actual unchanged Division choice and ensuing OC PCs.

These are two paid plays, not games. Actor inputs are recreated only after
decisions; no private replay fact is sent to either faction operator.
"""
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import asdict
import hashlib, json, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import prepare_normal_dispatch, policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def review(index, side, label):
    folder = ROOT / "evidence/pass13/operator_pilot"
    before = WorldState.from_dict(json.loads((folder / f"private_after_{index-1:03}.json").read_text()))
    prepare_normal_dispatch(before)
    after = WorldState.from_dict(json.loads((folder / f"private_after_{index:03}.json").read_text()))
    choice = json.loads((folder / f"{label}.json").read_text())
    record = next(x for x in json.loads((folder / "journal.json").read_text())["records"] if x["index"] == index)
    view = policy_view(before, side)
    checks, details = [], {}
    def check(name, value):
        assert value, name
        checks.append(name)
    check("exact full before and after journal hashes", before.canonical_hash() == record["before_state"] and after.canonical_hash() == record["after_state"])
    check("exact actual own public input", digest(view) == choice["public_view_hash"])
    check("no other hand or future random state in actor view", not any(k in view for k in ("seed", "deck", "opponent_hand", "dice_rng_state", "general_rng_state")))
    check("actual held ordinary OC only", choice["card_number"] in before.hands[side] and choice["use"] == "OC")
    check("exactly one own real card discarded", after.deck.discard == before.deck.discard + [choice["card_number"]] and after.hands[side] == [n for n in before.hands[side] if n != choice["card_number"]])
    enemy = "CSA" if side == "USA" else "USA"
    check("other hand unchanged", before.hands[enemy] == after.hands[enemy])
    check("no Strategy draw removal or reshuffle", before.deck.draw_pile == after.deck.draw_pile and before.deck.removed == after.deck.removed and before.deck.draws == after.deck.draws and before.deck.rng_state == after.deck.rng_state and len(after.deck.draw_pile) == 122)
    check("actual battle and blind-general RNG unchanged", before.dice_rng_state == after.dice_rng_state and before.general_rng_state == after.general_rng_state)
    check("one normal paid play and actual alternation", after.normal_round[side] == before.normal_round[side] + 1 and after.normal_round[enemy] == before.normal_round[enemy] and after.strategy_round == before.strategy_round + 1 and after.current_side == enemy and after.phase == "strategy")
    check("no SP loss or invented reinforcement", before.total_infantry("USA") == after.total_infantry("USA") == 18 and before.total_infantry("CSA") == after.total_infantry("CSA") == 16)
    check("generals cavalry Armies unchanged", before.generals == after.generals and before.cavalry == after.cavalry and before.armies == after.armies)
    check("no SW or track reward", before.sw == after.sw == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 96, "direction": "-"}} and before.blockade == after.blockade and before.amphibious == after.amphibious)
    check("fort counters resources and capitals unchanged", before.available_forts == after.available_forts and before.fort_return_track == after.fort_return_track and before.destroyed_resources == after.destroyed_resources and before.capitals == after.capitals)
    check("no state control or first-control checkpoint early", before.state_control == after.state_control and before.border_first_control == after.border_first_control and after.state_control["West Virginia"] is None)
    check("no ordinary enemy event effect", before.event_flags == after.event_flags and before.emancipation == after.emancipation and before.foreign_intervention == after.foreign_intervention)
    graph = MapGraph.load()
    if side == "USA":
        check("actual one OC and general-free Division", choice["card_number"] == 64 and choice["payload"]["kind"] == "DIVISION" and choice["payload"]["infantry"] == 1 and choice["payload"]["commander"] is None)
        route = ("Cincinnati", "Washington, OH", "Jackson, OH", "Parkersburg", "Charleston, WV")
        steps = choice["payload"]["steps"]
        check("exact actual four-step recorded route", tuple(x["destination"] for x in steps) == route[1:] and tuple(x["edge_id"] for x in steps) == ("center:0033", "center:0035", "center:0116", "east:0102"))
        for a, b, step in zip(route, route[1:], steps):
            check(f"actual connection {a} to {b}", any(other == b and e["source_record_id"] == step["edge_id"] and step["mode"] in e["modes"] for other, e in graph.structural_neighbors(a, mode="land", turn=before.turn, ordinary_strategy_round=True)))
        check("Division enters no enemy-controlled state space", all(before.spaces[n].control in (None, "USA") and before.spaces[n].infantry["CSA"] == 0 and before.spaces[n].fort is None for n in route[1:]))
        board_ok = True
        for name, space in before.spaces.items():
            expected = asdict(space)
            if name == route[0]: expected["infantry"]["USA"] -= 1
            if name == route[-1]: expected["infantry"]["USA"] += 1
            board_ok &= expected == asdict(after.spaces[name])
        check("exact moved one infantry no PC no pickups drops", board_ok and after.spaces["Cincinnati"].infantry["USA"] == 0 and after.spaces["Charleston, WV"].infantry["USA"] == 1 and after.spaces["Charleston, WV"].control is None)
        receipt = record["receipt"]["details"]
        check("real four MP within five no invented rail bonus", receipt["movement_spent"] == 4 and receipt["movement_allowance"] == 5 and receipt["plan"]["rail_bonus"] is False and len(receipt["steps_executed"]) == 4)
        check("all official response windows exposed no battle rolled", [e["window"] for e in receipt["entries"]] == ["activation", "before_expenditure", "entry", "before_expenditure", "entry", "before_expenditure", "entry", "before_expenditure", "entry"] and all(not e["details"]["decisions"] for e in receipt["entries"]) and not receipt["sw_transactions"])
        check("no adjacent actual Confederate interceptor", not any(before.spaces[n].infantry["CSA"] and any(before.generals[g]["side"] == "CSA" for g in before.spaces[n].generals) and any(other in route[1:] for other, e in graph.structural_neighbors(n, mode="land", turn=1, ordinary_strategy_round=True)) for n in before.spaces))
        loc = SupplyResolver(after, graph, NavalResolver(after, graph)).loc("USA", route[-1])
        check("actual positive endpoint LOC", loc.status == "supplied")
        details["endpoint_supply"] = loc.to_dict()
        check("actual selected plan retained after unsupported halt", choice == record["choice"] and json.loads((folder / "halt_005.json").read_text())["choice"] == choice)
        check("one future own play only in objective", after.objectives[side] == {"target": "Charleston, WV", "plays_remaining": 1})
        check("current public hand cannot activate regular general", view["own_hand"] == [35, 64] and all(g["strategy"] == 3 for g in view["generals"].values() if g["side"] == "USA" and g.get("kind") != "cavalry" and g.get("space") is not None))
        details["policy_limit"] = "Legal Field package under current common screen, but known public certain-capture counterstroke loophole; proposal separately tested and not adopted mid-pilot."
    else:
        check("actual two OC16 only enemy event not fired", choice["card_number"] == 16 and before.hands[side] == [16, 98])
        cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
        check("both actual held cards worth two OC for CSA", all(cards[n]["ops"] == 2 and cards[n]["event_side"] == "USA" for n in [16, 98]))
        targets = ("Franklin, WV", "Grafton")
        check("actual ordered pair matches full OC allowance", tuple(choice["payload"]["targets"]) == targets and record["receipt"]["details"]["ops"] == 2)
        check("two neutral Border spaces legal independently no adjacency permission needed", all(before.spaces[n].state == "West Virginia" and before.spaces[n].control is None and before.spaces[n].pc is None and before.spaces[n].fort is None and not any(before.spaces[n].infantry.values()) for n in targets))
        check("exact only two PC changes", all((asdict(space) | {"pc": "CSA"}) == asdict(after.spaces[name]) if name in targets else asdict(space) == asdict(after.spaces[name]) for name, space in before.spaces.items()))
        check("Union infantry and its neutral PC endpoint untouched", after.spaces["Charleston, WV"].infantry["USA"] == 1 and after.spaces["Charleston, WV"].control is None)
        check("public expiring gain priority actually triggered", len(view["own_hand"]) == 2 and view["opponent_card_count"] == 1 and view["face_up_dispatch"]["id"] == "CSA-01")
        check("West Virginia four-space threshold is two paid plays reachable", sum(s.control == "CSA" for s in before.spaces.values() if s.state == "West Virginia") == 0 and sum(s.control == "CSA" for s in after.spaces.values() if s.state == "West Virginia") == 2 and sum(s.control is None and s.infantry["USA"] == 0 and s.fort is None for s in after.spaces.values() if s.state == "West Virginia") >= 2)
        check("other Border thresholds cannot finish with four actual OC", all(sum(s.control == "CSA" for s in before.spaces.values() if s.state == name) + 4 < 7 for name in ("Kentucky", "Missouri")))
        check("ascending eligible name and actual payment tie", tuple(sorted(n for n, s in before.spaces.items() if s.state == "West Virginia" and s.control is None and s.infantry["USA"] == 0 and s.fort is None)[:2]) == targets and view["face_up_dispatch"]["tie_direction"] == "ascending" and choice["card_number"] == min(view["own_hand"]))
        check("objective inclusive selection leaves one play", after.objectives[side] == {"target": "West Virginia", "plays_remaining": 1} and before.objectives[side] == {"target": None, "plays_remaining": 0})
        details["policy_limit"] = "Conditional two-play threshold opportunity; public opponent count1 does not guarantee no three-OC counterplay. No opposing identity is used in selection certification."
    check("still actual incomplete Campaign", not after.game_over and after.result is None and after.turn == 1)
    out = {"schema": 1, "checked_utc": datetime.now(timezone.utc).isoformat(), "accepted_actual_play": label,
           "checks_passed": len(checks), "checks": checks, "public_view_hash": digest(view), "details": details,
           "completed_games": 0, "source_hashes": {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in (
               "src/simulation/military.py", "src/simulation/political_action.py", "src/simulation/naval.py", "src/simulation/supply.py", "src/simulation/responses.py", "docs/FORCE_PROCEDURE.md", "docs/DESIGN_SPECIFICATION.md", f"evidence/pass13/operator_pilot/{label}.json", f"evidence/pass13/operator_pilot/private_after_{index-1:03}.json", f"evidence/pass13/operator_pilot/private_after_{index:03}.json")},
           "limits": ["One actual paid operator decision; no complete game or win rate", "Private retrospective accounting only; hidden replay facts not sent to actors"]}
    (ROOT/f"evidence/pass13/operator_review_{label}.json").write_text(json.dumps(out, indent=2)+"\n")
    (ROOT/f"evidence/pass13/operator_review_{label}_public_before.json").write_text(json.dumps({"public_view_hash": digest(view), "view": view}, indent=2)+"\n")
    return {"play": label, "checks_passed": len(checks), "completed_games": 0}


if __name__ == "__main__":
    print(json.dumps([review(5, "USA", "USA_003"), review(6, "CSA", "CSA_003")]))
