"""Independent actual index30 audit; exactly one same-card clone replay.

Reads immutable029/030, row30 and USA008 only. Does not read current views,
CSA008 or later choices. Private accounting is compared without reporting
opposing identities or raw deck/Dispatch/RNG contents.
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
OUT = ROOT / "evidence/pass18/USA008_actual_review.json"
PATHS = [
    "src/simulation/political_action.py", "src/simulation/state.py",
    "src/simulation/turns.py", "src/simulation/controller.py",
    "src/simulation/services.py", "src/simulation/supply.py",
    "src/simulation/naval.py", "src/simulation/graph.py",
    "scripts/run_operator_pilot.py", "data/module_cards.json",
    "data/rules_profile.json", "data/simulation/map_east.json",
    "data/simulation/map_center.json", "data/simulation/map_west.json",
    "data/simulation/naval_network.json", "docs/DESIGN_SPECIFICATION.md",
    "research/rules_2024_layout.txt",
    "evidence/pass13/operator_pilot/private_after_029.json",
    "evidence/pass13/operator_pilot/private_after_030.json",
    "evidence/pass13/operator_pilot/USA_008.json",
    "evidence/pass18/USA008_actual_check.py",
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
        "passed": False, "index": 30, "choice": "USA_008",
        "scope": "Bounded source/accounting audit of actual30 only; one exact clone replay is the same card, not a new game/sample.",
        "checks": checks, "isolated_same_card_replays": 0,
        "completed_games": 0, "new_game_samples": 0,
        "pilot_mutated": False, "current_views_read": False,
        "future_CSA008_choice_read": False,
        "opposing_hand_identities_written": False,
        "source_author_overlap": "Reviewer authored response/Campaign services, not political_action.py or the USA008 actor choice. Uses the same executable runtime; not a second independent game engine.",
        "information_handling_error": "An exploratory diagnostic printed the permitted immutable029 USA Dispatch internal draw/RNG structure before failing on nonexistent SpaceState.to_dict. Reported immediately to coordinator; values were not passed to an actor or used to select/revise any choice. They are not reprinted or copied into these artifacts. This audit does not claim the reviewer never encountered immutable hidden random-state data. Later diagnostics and evidence use only hashes/counts/current face.",
    }

    def require(value, label):
        if not value:
            raise AssertionError(label)
        checks.append(label)

    try:
        row = deepcopy(next(r for r in json.loads((PILOT / "journal.json").read_text())["records"] if r["index"] == 30))
        choice = json.loads((PILOT / "USA_008.json").read_text())
        require(row["choice"] == choice, "actual row30 matches frozen own USA008 choice")
        result["journal_row_sha256"] = digest(row)
        state = WorldState.from_dict(json.loads((PILOT / "private_after_029.json").read_text()))
        expected = WorldState.from_dict(json.loads((PILOT / "private_after_030.json").read_text()))
        state.validate(); expected.validate()
        immutable29_hash = state.canonical_hash()
        require(state.turn == 2 and state.phase == "strategy" and state.current_side == "USA" and state.normal_round == {"USA": 3, "CSA": 3}, "immutable029 is actual Union Summer strategy position")
        require(choice["kind"] == "politics" and choice["side"] == "USA" and choice["card_number"] == 107 and choice["use"] == "OC" and choice["payload"] == {"targets": ["Winchester, VA"]}, "actual action is exactly107OC1 for one Winchester PC")
        cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
        card = cards[107]
        with zipfile.ZipFile(ROOT.parent / "upload/For_the_People_3.5.vmod.zip") as z:
            actual_face_sha = sha256(z.read(card["image_member"])).hexdigest()
        require(card["title"] == "Guerrilla Raids Delay Supply" and card["ops"] == 1 and card["event_side"] == "CSA" and actual_face_sha == card["image_sha256"], "actual supplied107 identity/CSA alignment/1OC bound to immutable original face bytes")
        require(cards[4]["ops"] == 1 and cards[4]["event_side"] == "BOTH" and sorted(state.hands["USA"]) == [4, 107], "both held cards can pay1PC and enemy107 precedes BOTH4 under ordinary thrift")
        require(not any(a["side"] == "CSA" for a in state.armies.values()), "no current CSA Army target makes CostlyMistake a competing actual event effect")
        old_dispatch = deepcopy(state.dispatch_state); old_deck = deepcopy(state.deck.to_dict())
        random_before = digest((state.dice_rng_state, state.general_rng_state))
        revealed = prepare_normal_dispatch(state)
        prepared_hash = state.canonical_hash(); prepared = state.to_dict()
        require(revealed == "USA-16" and old_dispatch["USA"]["deck"]["current"] == "USA-07", "required normal preparation advances completedUSA07 to currentUSA16")
        a, b = old_dispatch["USA"]["deck"], state.dispatch_state["USA"]["deck"]
        require(len(b["draw_pile"]) == len(a["draw_pile"]) - 1 and b["discard"] == a["discard"] + [a["current"]] and b["reshuffles"] == a["reshuffles"], "normal preparation consumes exactly one Dispatch with no reshuffle")
        require(canonical(old_dispatch["CSA"]) == canonical(state.dispatch_state["CSA"]) and canonical(old_deck) == canonical(state.deck.to_dict()) and random_before == digest((state.dice_rng_state, state.general_rng_state)), "normal Dispatch preparation changes no opposing Dispatch Strategy zone or game randomness")
        require(prepared_hash == row["before_state"], "immutable029 plus required normal Dispatch preparation equals exact row30 prehash")
        require(prepare_normal_dispatch(state) == revealed and state.canonical_hash() == prepared_hash, "same normal Dispatch preparation is idempotent")
        view = policy_view(state, "USA")
        require(public_hash(view) == choice["public_view_hash"] == "60b59da9600c69b004843848866678d178cfe2b34eaf512034f1ab24a331abab", "actual own-public actor view matches frozen USA008 hash")
        require(not {"hands", "deck", "seed", "dice_rng_state", "general_rng_state", "dispatch_state"}.intersection(view) and sorted(view["own_hand"]) == [4, 107] and view["opponent_card_count"] == 2, "actual actor input excludes opposing identities future decks and RNG")
        require(state.objectives["USA"] == {"target": "Winchester, VA", "plays_remaining": 1} and view["face_up_dispatch"]["id"] == "USA-16", "live Winchester follow-through has exactly one normal play left despite new Dispatch purpose order")
        require(state.capitals["USA"] == "Washington, DC" and state.spaces["Washington, DC"].control == "USA" and not state.spaces["Washington, DC"].infantry["CSA"], "Union capital remains at friendly Washington; no captured-government OC prohibition")
        win = state.spaces["Winchester, VA"]
        require(win.infantry == {"USA": 5, "CSA": 0} and win.generals == ["Pope"] and win.pc is None and win.home_side == "CSA" and win.control == "CSA" and win.fort is None and not win.cavalry and not win.army, "actual Winchester implicitCSA control has5 friendly infantry and Pope with no enemy fort force or Army")
        require(win.resource_value == 0 and not win.resource_destroyed and not win.coastal_fort, "Winchester is not a resource or coastal-fort capture")
        graph = MapGraph.load(); services = RulesServices(state, graph, local_connectivity_complete=True)
        query_hash = state.canonical_hash(); supply = services.supply(state, "USA", "Winchester, VA")
        require(supply.status == "supplied" and list(supply.path) == ["Winchester, VA", "Harpers Ferry", "Chambersburg", "Harrisburg"] and supply.source == "Harrisburg" and state.canonical_hash() == query_hash, "fresh nonmutating positive LOC has actual HarpersFerry Chambersburg Harrisburg witness")
        for path_space in supply.path[1:]:
            s = state.spaces[path_space]
            require(s.control in (None, "USA") and not s.infantry["CSA"] and s.fort != "CSA" and not any(state.cavalry[c]["side"] == "CSA" for c in s.cavalry), path_space + ": independent8.1 intermediate control and enemy-free check")
        require(graph.nodes["Harrisburg"]["properties"]["north_exit_rail"] is True and state.spaces["Harpers Ferry"].control == "USA", "Harrisburg is sourced north-exit rail; empty HarpersFerry remains friendly")
        for link in supply.evidence["links"]:
            edge = next(e for e in graph.edges if e["source_record_id"] == link["source_record_id"])
            require({edge["a"], edge["b"]} == {link["from"], link["to"]} and edge["river"] is None and bool({"road", "rail"}.intersection(edge["modes"])), "LOC actual edge witness " + link["source_record_id"])
        valley = ("Winchester, VA", "Strasburg", "Staunton")
        require(all(state.spaces[n].control == "CSA" for n in valley), "before PC all three valley spaces haveCSA political control despite enemy Winchester occupation")
        va_before = sum(2 if n in valley else 1 for n, s in state.spaces.items() if s.state == "Virginia" and s.control == "USA")
        receipt = apply_choice(state, graph, choice, "play")
        result["isolated_same_card_replays"] = 1
        after = state.to_dict()
        require(receipt == row["receipt"], "one same-card clone replay reproduces complete recorded receipt")
        require(state.canonical_hash() == row["after_state"] == expected.canonical_hash(), "same-card replay matches exact immutable030 poststate and journal hash")
        require(receipt["action_id"] == "normal-oc-political-placement" and receipt["details"]["ops"] == 1 and receipt["details"]["targets"] == ["Winchester, VA"], "one actual1OC normalfunction pays exactly one PC")
        changes = {}
        for name in prepared["spaces"]:
            old, new = prepared["spaces"][name], after["spaces"][name]
            if canonical(old) != canonical(new):
                changes[name] = {k: [old.get(k), new.get(k)] for k in set(old) | set(new) if canonical(old.get(k)) != canonical(new.get(k))}
        require(changes == {"Winchester, VA": {"pc": [None, "USA"]}}, "only board change is actual null-to-USA Winchester PC; no SP/general/Army move")
        require(receipt["details"]["conversions"] == [{"space": "Winchester, VA", "side": "USA", "eligibility": "own_supplied_infantry_11.3A", "before_control": "CSA", "after_control": "USA"}], "actual conversion uses11.3A supplied infantry once")
        require(len(receipt["details"]["supply_checks"]) == 1 and receipt["details"]["supply_checks"][0]["result"] == json.loads(json.dumps(supply.to_dict())), "receipt retains same actual positive LOC once")
        for key in ("armies", "generals", "cavalry", "capitals", "state_control", "border_first_control", "destroyed_resources", "event_flags", "available_forts", "fort_return_track", "army_return_track", "cavalry_sp_return_track", "blockade", "amphibious", "emancipation", "foreign_intervention", "used_strategic_infantry"):
            require(canonical(prepared[key]) == canonical(after[key]), key + ": no unrelated effect")
        require(prepared["sw"] == after["sw"] == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 103, "direction": "+"}}, "no SW/state/resource/fort/battle or fortune award")
        require(all(not receipt["details"][k] for k in ("resources_destroyed", "coastal_captures", "weapons_removed", "sw_transactions")) and receipt["details"]["terminal_result"] is None and not state.game_over, "receipt grants no resource/coastal/weapon/terminal consequence")
        expected_deck = deepcopy(prepared["deck"])
        expected_deck["hands"]["USA"].remove(107); expected_deck["discard"].append(107)
        require(canonical(expected_deck) == canonical(after["deck"]), "exactly107 leaves own hand for ordinary discard; no event removal/replacement/reshuffle/opposing-hand change")
        require(state.hands["USA"] == [4] and len(state.hands["CSA"]) == 2, "postaction own4 retained and opposing hand count unchanged")
        require(state.normal_round == {"USA": 4, "CSA": 3} and state.strategy_round == 7 and state.current_side == "CSA" and state.phase == "strategy", "one real normal/strategy round advances and play alternates")
        require(state.objectives["USA"] == {"target": None, "plays_remaining": 0} and prepared["objectives"]["CSA"] == after["objectives"]["CSA"], "second normal objective play expires Winchester without ticking CSA objective")
        require(canonical(prepared["dispatch_state"]) == canonical(after["dispatch_state"]), "actual PC effect reveals no additional Dispatch")
        require(canonical(prepared["dice_rng_state"]) == canonical(after["dice_rng_state"]) and canonical(prepared["general_rng_state"]) == canonical(after["general_rng_state"]), "no dice or general random state consumed")
        require(len(after["logs"]) == len(prepared["logs"]) + 1 and after["logs"][-1]["kind"] == "normal" and after["logs"][-1]["card"] == 107 and after["logs"][-1]["use"] == "OC", "one normal107OC receipt only; no event response or extra function")
        require(not all(state.spaces[n].control == "CSA" for n in valley) and state.spaces["Winchester, VA"].control == "USA", "actual political flip now breaks all-three-CSA valley attrition-source condition")
        va_after = sum(2 if n in valley else 1 for n, s in state.spaces.items() if s.state == "Virginia" and s.control == "USA")
        require(va_after == va_before + 2 and va_after < 14 and state.state_control["Virginia"] == "CSA", "Winchester adds2 to future Virginia threshold count without immediate state/SW award")
        require(state.state_control["West Virginia"] == "CSA" and state.border_first_control["West Virginia"] == "CSA", "unrelated WV threshold/state check remains pending and unchanged")
        require(sha256((PILOT / "private_after_029.json").read_bytes()).hexdigest() == source_before["evidence/pass13/operator_pilot/private_after_029.json"] and sha256((PILOT / "private_after_030.json").read_bytes()).hexdigest() == source_before["evidence/pass13/operator_pilot/private_after_030.json"], "immutable source snapshots unchanged by clone replay")
        observations = {
            "immutable029_hash": immutable29_hash, "row30_before": row["before_state"], "row30_after": row["after_state"],
            "own_public_hash": choice["public_view_hash"], "actual_card_face_sha256": actual_face_sha,
            "normal_dispatch": {"from": "USA-07", "to": "USA-16", "required_preparation_reveals": 1, "effect_extra_reveals": 0},
            "changed_spaces": changes, "positive_supply": supply.to_dict(),
            "valley_all_CSA_before": True, "valley_all_CSA_after": False,
            "future_VA_weighted_count_before": va_before, "future_VA_weighted_count_after": va_after,
            "actual_VA_state": state.state_control["Virginia"], "actual_WV_state": state.state_control["West Virginia"],
            "normal_round": state.normal_round, "strategy_round": state.strategy_round,
            "USA_objective": state.objectives["USA"], "SW": state.sw,
            "infantry_totals": {s: state.total_infantry(s) for s in ("USA", "CSA")},
            "hand_counts": {s: len(state.hands[s]) for s in ("USA", "CSA")},
            "effect_receipt": receipt,
        }
        result["passed"] = True
    except Exception as exc:
        result["failure"] = {"class": type(exc).__name__, "message": str(exc)}
        result["traceback"] = traceback.format_exc()
    source_after = bindings()
    if source_after != source_before:
        result["passed"] = False
        result["source_changed_during_audit"] = [p for p in source_before if source_before[p] != source_after[p]]
    result.update({"finished_utc": datetime.now(timezone.utc).isoformat(), "checks_passed": len(checks), "observations": observations, "source_stable": source_before == source_after, "source_hashes": source_after, "source_basis": {"rules": "GMT2024 8.1/8.2,8.41-8.43,11.3A-C,12.1; paper objective and hand-thrift rules", "official_pdf_sha256": "4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4", "face_basis": "107 metadata and SHA binding to actual supplied original module bytes; no new claim of current-printing visual parity"}, "limits": ["Actual30 only; same implementation clone replay is not a new sample/game", "No current view or prospective CSA008 plan read", "No whole-campaign strength/win-rate/physical-playtest claim", "Valley control changes its attrition-only eligibility; ordinary CSA LOCs still require separate tracing", "Future state-count contribution is not an immediate VP/SW/state award", "Exploratory immutable Dispatch internal-data output disclosed above; no clean information-handling claim for reviewer"]})
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("passed", "checks_passed", "source_stable", "isolated_same_card_replays", "completed_games")}, indent=2))
    if not result["passed"]:
        print(result.get("traceback", result.get("source_changed_during_audit")))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
