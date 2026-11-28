"""Retrospective source/accounting audit of the actual final Union Spring OC."""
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
    before = WorldState.from_dict(json.loads((folder/"private_after_006.json").read_text()))
    prepare_normal_dispatch(before)
    after = WorldState.from_dict(json.loads((folder/"private_after_007.json").read_text()))
    choice = json.loads((folder/"USA_004.json").read_text())
    row = next(x for x in json.loads((folder/"journal.json").read_text())["records"] if x["index"] == 7)
    view = policy_view(before, "USA")
    checks = []
    def check(name, value):
        assert value, name
        checks.append(name)
    check("full actual before and after journal hashes", before.canonical_hash() == row["before_state"] and after.canonical_hash() == row["after_state"])
    check("exact own public input hash", digest(view) == choice["public_view_hash"])
    check("no opponent identity or future RNG exposed", not any(k in view for k in ("opponent_hand", "seed", "deck", "dice_rng_state", "general_rng_state")))
    check("actual last held card35 only", before.hands["USA"] == [35] and choice["card_number"] == 35 and choice["use"] == "OC" and not after.hands["USA"])
    check("only one real OC discarded no extra draw", after.deck.discard == before.deck.discard + [35] and before.deck.draw_pile == after.deck.draw_pile and len(after.deck.draw_pile) == 122 and before.deck.draws == after.deck.draws and before.deck.removed == after.deck.removed and before.deck.rng_state == after.deck.rng_state)
    check("unseen opposing hand unchanged", after.hands["CSA"] == before.hands["CSA"] and len(after.hands["CSA"]) == 1)
    check("battle and general RNG unchanged", after.dice_rng_state == before.dice_rng_state and after.general_rng_state == before.general_rng_state)
    check("one paid round proper alternation", after.strategy_round == 7 and after.normal_round == {"USA": 4, "CSA": 3} and after.current_side == "CSA" and after.phase == "strategy")
    target = "Charleston, WV"
    space = before.spaces[target]
    check("actual one PC target only", choice["payload"]["targets"] == [target] and row["receipt"]["details"]["ops"] == 1)
    check("neutral Border eligibility independently sufficient", space.state == "West Virginia" and space.pc is None and space.control is None and not space.infantry["CSA"] and space.fort is None)
    check("no displaced-capital political prohibition", before.capitals["USA"] == "Washington, DC" and before.spaces[before.capitals["USA"]].control == "USA")
    check("one actual infantry remains but no movement", space.infantry["USA"] == after.spaces[target].infantry["USA"] == 1)
    check("exact only CharlestonPC board change", all((asdict(s) | {"pc": "USA"}) == asdict(after.spaces[n]) if n == target else asdict(s) == asdict(after.spaces[n]) for n, s in before.spaces.items()))
    graph = MapGraph.load()
    supply = SupplyResolver(before, graph, NavalResolver(before, graph)).loc("USA", target)
    check("positive actual LOC although neutral permission does not require it", supply.status == "supplied")
    check("receipt correctly uses neutral Border permission not inventedLOC", row["receipt"]["details"]["conversions"] == [{"space": target, "side": "USA", "eligibility": "neutral_border_11.3A", "before_control": None, "after_control": "USA"}] and row["receipt"]["details"]["supply_checks"] == [])
    check("live inclusive second objective play then clears", before.objectives["USA"] == {"target": target, "plays_remaining": 1} and after.objectives["USA"] == {"target": None, "plays_remaining": 0})
    check("new Dispatch does not outrank useful live objective", view["face_up_dispatch"]["id"] == "USA-14" and view["face_up_dispatch"]["purposes"][0] == "EVENT")
    check("public WestVirginia threat has no assumed opponent identity", view["opponent_card_count"] == 1 and sum(s.control == "CSA" for s in before.spaces.values() if s.state == "West Virginia") == 2)
    check("one OC cannot remove empty hostile markers under11.3", all(before.spaces[n].control == "CSA" and before.spaces[n].infantry["USA"] == 0 for n in ("Franklin, WV", "Grafton")))
    check("no state control or early border reward", before.state_control == after.state_control and before.border_first_control == after.border_first_control and after.state_control["West Virginia"] is None)
    check("infantry and actual generalArmycavalry identities conserved", before.total_infantry("USA") == after.total_infantry("USA") == 18 and before.total_infantry("CSA") == after.total_infantry("CSA") == 16 and before.generals == after.generals and before.armies == after.armies and before.cavalry == after.cavalry)
    check("no EliteUnits event effect", all(before.armies[k].get("elite", 0) == after.armies[k].get("elite", 0) for k in before.armies) and row["receipt"]["action_id"] == "normal-oc-political-placement")
    check("no resource capital fort or naval bonus", before.destroyed_resources == after.destroyed_resources and before.capitals == after.capitals and before.available_forts == after.available_forts and before.blockade == after.blockade and before.amphibious == after.amphibious and before.event_flags == after.event_flags)
    check("no SW reward for ordinary neutral PC", before.sw == after.sw == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 96, "direction": "-"}} and not row["receipt"]["details"]["sw_transactions"])
    check("no complete turn or game claim", after.turn == 1 and not after.game_over and after.result is None)
    out = {"schema": 1, "checked_utc": datetime.now(timezone.utc).isoformat(), "accepted_actual_play": "USA_004", "checks_passed": len(checks), "checks": checks,
           "public_view_hash": digest(view), "actual_positive_supply": supply.to_dict(), "permission_used": "11.3A neutral Border space: positiveLOC not required by this branch", "completed_games": 0,
           "source_hashes": {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/political_action.py", "src/simulation/supply.py", "src/simulation/naval.py", "docs/DESIGN_SPECIFICATION.md", "evidence/pass13/operator_pilot/USA_004.json", "evidence/pass13/operator_pilot/private_after_006.json", "evidence/pass13/operator_pilot/private_after_007.json")},
           "limits": ["One actual final Union Spring play; remaining CSA play and all mandatory phases still pending at this audited checkpoint", "Baseline exposed one-SP choice remains unchanged; no policy improvement adopted"]}
    (ROOT/"evidence/pass13/operator_review_USA_004.json").write_text(json.dumps(out, indent=2)+"\n")
    (ROOT/"evidence/pass13/operator_review_USA_004_public_before.json").write_text(json.dumps({"public_view_hash": digest(view), "view": view}, indent=2)+"\n")
    print(json.dumps({"play": "USA_004", "checks_passed": len(checks), "completed_games": 0}))


if __name__ == "__main__":
    main()
