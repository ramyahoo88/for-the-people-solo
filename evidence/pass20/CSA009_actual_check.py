"""Independent actual32 fort audit, one same-card clone replay only.

Immutable031/032, requested row32 and the two frozen CSA009 choices only.
No live phase/current-view file is read or mutated. Private accounting is
compared without printing raw hands, deck orders or RNG values.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.run_operator_pilot import apply_choice
from src.simulation.controller import policy_view, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.services import RulesServices, public_hash
from src.simulation.state import WorldState

PILOT = ROOT / "evidence/pass13/operator_pilot"
OUT = ROOT / "evidence/pass20/CSA009_actual_review.json"
PATHS = [
    "src/simulation/military.py", "src/simulation/services.py",
    "src/simulation/state.py", "src/simulation/turns.py",
    "src/simulation/controller.py", "src/simulation/supply.py",
    "src/simulation/naval.py", "src/simulation/graph.py",
    "scripts/run_operator_pilot.py", "data/module_cards.json",
    "data/rules_profile.json", "data/simulation/map_east.json",
    "data/simulation/map_center.json", "data/simulation/map_west.json",
    "data/simulation/naval_network.json", "docs/DESIGN_SPECIFICATION.md",
    "research/rules_2024_layout.txt",
    "evidence/pass13/operator_pilot/private_after_031.json",
    "evidence/pass13/operator_pilot/private_after_032.json",
    "evidence/pass13/operator_pilot/CSA_009.json",
    "evidence/pass13/operator_pilot/CSA_009_before_priority_review.json",
    "evidence/pass20/CSA009_actual_check.py",
]


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def digest(x):
    return sha256(canonical(x).encode()).hexdigest()


def bindings():
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in PATHS}


def main():
    source_before = bindings(); checks = []; observations = {}
    result = {
        "schema": 1, "started_utc": datetime.now(timezone.utc).isoformat(),
        "passed": False, "index": 32, "choice": "CSA009 corrected fort",
        "scope": "Bounded independent source/accounting review of actual32 and its pre-execution priority correction; one same-card clone replay, not a new sample/game.",
        "checks": checks, "isolated_same_card_replays": 0, "new_games": 0,
        "pilot_mutated": False, "live_phases_or_current_views_read": False,
        "source_author_overlap": "Reviewer authored response/Campaign source, not military.py/play_build_fort or the CSA009 actor choice. Exact replay uses the same runtime, not a second independent game engine.",
        "provenance": "Reviewer history includes prior permitted private accounting; no globally blind reviewer claim. This review does not select a policy or consult live/future phase results.",
    }

    def require(value, name):
        if not value:
            raise AssertionError(name)
        checks.append(name)

    try:
        row = deepcopy(next(r for r in json.loads((PILOT / "journal.json").read_text())["records"] if r["index"] == 32))
        choice = json.loads((PILOT / "CSA_009.json").read_text())
        rejected = json.loads((PILOT / "CSA_009_before_priority_review.json").read_text())
        require(row["choice"] == choice, "actual row32 matches final corrected own CSA009 choice")
        result["journal_row_sha256"] = digest(row)
        require(choice["kind"] == "fort" and choice["side"] == "CSA" and choice["card_number"] == 49 and choice["use"] == "OC" and choice["purpose"] == "FORT" and choice["payload"] == {"space": "Manassas"}, "actual action is only49OC3 fort at Manassas")
        require(rejected["kind"] == "event" and rejected["use"] == "EC" and rejected["card_number"] == 49 and rejected["payload"] == {"choices": {}} and rejected["public_view_hash"] == choice["public_view_hash"], "preserved rejected49EC and final49OC share unchanged pre-outcome own-public input")
        require("PLANNED ONLY" in rejected["execution_status"] and "no execution" in choice["execution_status"] and "generic direct-SW" in choice["review_correction"]["error"], "old EC remained unexecuted and correction records actual priority mistake")
        state = WorldState.from_dict(json.loads((PILOT / "private_after_031.json").read_text()))
        expected = WorldState.from_dict(json.loads((PILOT / "private_after_032.json").read_text()))
        state.validate(); expected.validate()
        immutable31_hash = state.canonical_hash()
        require(state.turn == 2 and state.phase == "strategy" and state.current_side == "CSA" and state.normal_round == {"USA": 4, "CSA": 4} and state.strategy_round == 8, "immutable031 is final realCSA Summer strategy round")
        require(state.hands["CSA"] == [49] and len(state.hands["USA"]) == 0 and state.deck.resolving == [], "actual final own49 remains and no opposing card or response is resolving")
        require(not any(x.get("card") == 49 and x.get("use") == "EC" for x in state.logs), "no discarded-proposal49EC appears in preaction actual log")
        cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
        with zipfile.ZipFile(ROOT.parent / "upload/For_the_People_3.5.vmod.zip") as z:
            face_sha = sha256(z.read(cards[49]["image_member"])).hexdigest()
        require(cards[49]["ops"] == 3 and cards[49]["event_side"] == "CSA" and "Commerce Raider" in cards[49]["title"] and face_sha == cards[49]["image_sha256"], "actual49 printed3OC CSAidentity bound to original viewed face bytes")
        old_dispatch = deepcopy(state.dispatch_state); old_deck = deepcopy(state.deck.to_dict())
        random_before = digest((state.dice_rng_state, state.general_rng_state))
        revealed = prepare_normal_dispatch(state)
        prepared_hash = state.canonical_hash(); prepared = state.to_dict()
        require(revealed == "CSA-04" and old_dispatch["CSA"]["deck"]["current"] == "CSA-14", "required final normal preparation revealsCSA04 fromcompletedCSA14")
        a, b = old_dispatch["CSA"]["deck"], state.dispatch_state["CSA"]["deck"]
        require(len(b["draw_pile"]) == len(a["draw_pile"]) - 1 and b["discard"] == a["discard"] + [a["current"]] and b["reshuffles"] == a["reshuffles"], "exactly one required normal Dispatch reveal with no reshuffle")
        require(canonical(old_dispatch["USA"]) == canonical(state.dispatch_state["USA"]) and canonical(old_deck) == canonical(state.deck.to_dict()) and random_before == digest((state.dice_rng_state, state.general_rng_state)), "normal preparation changes no opposing Dispatch Strategy zone or game RNG")
        require(prepared_hash == row["before_state"] and prepare_normal_dispatch(state) == revealed and state.canonical_hash() == prepared_hash, "immutable031 plus idempotent normal preparation matches exact row32 prehash")
        view = policy_view(state, "CSA")
        require(public_hash(view) == choice["public_view_hash"] == "779ed90460c0926303a8b08cec18d3ea0da12d2c9a13d4c6afd81b55e9ff669c", "actual own-public actor hash matches both pre-execution choices")
        require(not {"hands", "deck", "seed", "dice_rng_state", "general_rng_state", "dispatch_state"}.intersection(view) and view["own_hand"] == [49] and view["opponent_card_count"] == 0, "actual actor input has only own49/count0 and no hidden deck/RNG")
        require(view["face_up_dispatch"]["purposes"] == ["SECURE", "SUPPORT", "FORT", "MANEUVER", "EVENT"] and view["objectives"]["CSA"] == {"target": "West Virginia", "plays_remaining": 1}, "currentCSA04 usefulFORT precedesEVENT after passive WV objective reassessment")
        require("does not improve Charleston" in choice["review_correction"]["error"] and "no required expiring-gain action" in choice["review_correction"]["corrected_rule"], "correction restricts expiring-gain priority to an actual changed political result, not genericSW")
        space = state.spaces["Manassas"]
        require(space.control == "CSA" and space.pc is None and space.home_side == "CSA" and space.fort is None and not space.coastal_fort and space.infantry == {"USA": 0, "CSA": 1} and not space.cavalry and not space.army and set(space.generals) == {"Bragg", "J. Johnston"}, "actual target is friendly unfortified garrison1SP/two generals with no enemy force")
        require(len(space.generals) <= space.infantry["CSA"] + 1, "source remains legal5.34 before and after stationary fort placement")
        onmap_before = sum(s.fort == "CSA" for s in state.spaces.values())
        require(state.available_forts["CSA"] == 2 and onmap_before < 6 and onmap_before + 1 <= 6, "realCSAavailable2 and physicalsix-counter placement limit respected")
        graph = MapGraph.load(); services = RulesServices(state, graph, local_connectivity_complete=True)
        query_hash = state.canonical_hash(); supply = services.supply(state, "CSA", "Manassas")
        require(supply.status == "supplied" and list(supply.path) == ["Manassas", "Fredericksburg", "Hanover", "Richmond"] and supply.source == "Richmond" and state.canonical_hash() == query_hash, "fresh nonmutating actual Manassas positiveLOC witness")
        paired = supply.evidence["source_evidence"]["paired_source_path"]
        require(paired[0] == "Richmond" and paired[-1] == "Fayetteville, NC" and not state.spaces["Richmond"].resource_destroyed and not state.spaces["Fayetteville, NC"].resource_destroyed and state.spaces["Richmond"].resource_value > 0 and state.spaces["Fayetteville, NC"].resource_value > 0, "ultimateRichmond resource has actual second intactresource link")
        for name in list(supply.path)[1:] + paired[1:]:
            s = state.spaces[name]
            require(s.control in (None, "CSA") and not s.infantry["USA"] and s.fort != "USA" and not any(state.cavalry[c]["side"] == "USA" for c in s.cavalry), name + ": independent8.1 friendly/neutral enemyfree supply condition")
        for link in supply.evidence["links"] + supply.evidence["source_evidence"]["links"]:
            edge = next(e for e in graph.edges if e["source_record_id"] == link["source_record_id"])
            require({edge["a"], edge["b"]} == {link["from"], link["to"]} and edge["river"] is None and bool({"road", "rail"}.intersection(edge["modes"])), "actual nonriver land supply edge " + link["source_record_id"])
        receipt = apply_choice(state, graph, choice, "play")
        result["isolated_same_card_replays"] = 1
        after = state.to_dict()
        require(receipt == row["receipt"], "one same-card replay matches entire actual build-fort receipt")
        require(state.canonical_hash() == row["after_state"] == expected.canonical_hash(), "same-card replay matches immutable032 and exact journal posthash")
        require(receipt["action_id"] == "build-fort-Manassas" and receipt["rule_sections"] == ["4.1E", "6.86"] and receipt["details"]["side"] == "CSA" and receipt["details"]["space"] == "Manassas" and receipt["details"]["forts_remaining"] == 1, "one actual normalCSA3OC fortfunction carries human source sections")
        require(len(receipt["details"]["supply_checks"]) == 1 and receipt["details"]["supply_checks"][0]["result"] == json.loads(json.dumps(supply.to_dict())), "receipt retains fresh actual positiveLOC check once")
        changes = {}
        for name in prepared["spaces"]:
            old, new = prepared["spaces"][name], after["spaces"][name]
            if canonical(old) != canonical(new):
                changes[name] = {k: [old.get(k), new.get(k)] for k in set(old) | set(new) if canonical(old.get(k)) != canonical(new.get(k))}
        require(changes == {"Manassas": {"fort": [None, "CSA"]}}, "only physicalboard change is oneCSA counterfort at Manassas")
        expected_available = deepcopy(prepared["available_forts"]); expected_available["CSA"] -= 1
        require(after["available_forts"] == expected_available and sum(s.fort == "CSA" for s in state.spaces.values()) == onmap_before + 1, "one actualfort counter leaves available2to1 and adds oneonmap")
        for key in ("armies", "generals", "cavalry", "capitals", "state_control", "border_first_control", "destroyed_resources", "event_flags", "fort_return_track", "army_return_track", "cavalry_sp_return_track", "blockade", "amphibious", "emancipation", "foreign_intervention", "used_strategic_infantry"):
            require(canonical(prepared[key]) == canonical(after[key]), key + ": no unrelated action or earlyphase effect")
        require(prepared["sw"] == after["sw"] == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 103, "direction": "+"}}, "no49ECUnionSWloss or fortconstruction bonus; bothSW103plus")
        expected_deck = deepcopy(prepared["deck"]); expected_deck["hands"]["CSA"].remove(49); expected_deck["discard"].append(49)
        require(canonical(expected_deck) == canonical(after["deck"]), "49ordinaryOCdiscard once noECremoval/replacement/additionalcard")
        require(not state.hands["USA"] and not state.hands["CSA"] and state.normal_round == {"USA": 4, "CSA": 5} and state.strategy_round == 9, "final fifthCSAcard plays whileUSAstaysat4normalplays; bothhands0")
        require(state.current_side is None and state.phase == "capital_relocation" and state.turn == 2 and not state.game_over, "bothhands0 stops exactly before real political phase steps, notearlynewturn")
        require(state.objectives["CSA"] == {"target": None, "plays_remaining": 0} and prepared["objectives"]["USA"] == after["objectives"]["USA"], "completed actualfortobjective clears with no invented extra commitment play")
        require(canonical(prepared["dispatch_state"]) == canonical(after["dispatch_state"]), "forteffect reveals noextraDispatch beyondrequirednormalpreparation")
        require(canonical(prepared["dice_rng_state"]) == canonical(after["dice_rng_state"]) and canonical(prepared["general_rng_state"]) == canonical(after["general_rng_state"]), "construction consumes no die/general randomness")
        require(len(after["logs"]) == len(prepared["logs"]) + 1 and after["logs"][-1]["kind"] == "normal" and after["logs"][-1]["card"] == 49 and after["logs"][-1]["use"] == "OC" and after["logs"][-1]["action_id"] == "build-fort-Manassas", "only one final normal49OC receipt, no49EC or phase log")
        char = state.spaces["Charleston, WV"]
        require(char.pc == "USA" and char.infantry["CSA"] == 5 and set(char.generals) == {"Smith", "Beauregard"} and state.state_control["West Virginia"] == "CSA", "Charlestonconversion/attrition/WVaward remainunexecutedat actual32boundary")
        observations = {
            "immutable031_hash": immutable31_hash, "row32_before": row["before_state"], "row32_after": row["after_state"],
            "own_public_hash": choice["public_view_hash"], "actual49_face_sha256": face_sha,
            "policy_correction": {"before": "unexecuted49EC directSW", "after": "actual49OC3 FORT Manassas", "same_public_input": True, "new_bot_rules_or_resources": False},
            "required_normal_dispatch": {"from": "CSA-14", "to": "CSA-04", "reveals": 1, "effect_extra_reveals": 0},
            "positive_supply": supply.to_dict(), "changed_spaces": changes,
            "available_CSA_forts_before": 2, "available_CSA_forts_after": 1,
            "onmap_CSA_counterforts_before": onmap_before, "onmap_CSA_counterforts_after": onmap_before + 1,
            "normal_round": state.normal_round, "strategy_round": state.strategy_round,
            "phase": state.phase, "current_side": state.current_side, "turn": state.turn,
            "hand_counts": {s: len(state.hands[s]) for s in ("USA", "CSA")}, "SW": state.sw,
            "effect_receipt": receipt,
        }
        result["passed"] = True
    except Exception as exc:
        result["failure"] = {"class": type(exc).__name__, "message": str(exc)}
        result["traceback"] = traceback.format_exc()
    source_after = bindings()
    if source_before != source_after:
        result["passed"] = False
        result["changed_during_audit"] = [p for p in source_before if source_before[p] != source_after[p]]
    result.update({"finished_utc": datetime.now(timezone.utc).isoformat(), "checks_passed": len(checks), "source_stable": source_before == source_after, "observations": observations, "source_hashes": source_after, "source_basis": {"rules": "GMT2024 4.1E,6.86-6.87,8.1-8.2,3.32; paper unchanged expiring-gain and first useful Dispatch-purpose priority", "official_pdf_sha256": "4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4", "current_printing_parity": "Not newly established by this audit; module sourceface49 is hash-bound"}, "limits": ["Exact actual32 only; clone replay is samecard/runtime, not another sample", "Unexecutedbefore-reviewEC expectation98minus is historical proposal only, never actual32", "No livepolitical/attrition/endturnphase read or executed", "No complete all-map optimality or futurefortdefense outcome proof", "No new broadunit count, completedgame, winrate or physicalplaytest"]})
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("passed", "checks_passed", "source_stable", "isolated_same_card_replays", "new_games")}, indent=2))
    if not result["passed"]:
        print(result.get("traceback", result.get("changed_during_audit")))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
