"""Read-only public/source pre-plan contract audit. No game/RNG execution.

This verifier loads no private state, opposing view or opposing hand. Reviewer
history is not globally blind; previous authorized actual audits exposed hidden
accounting. This file verifies an already frozen public-input actor decision.
"""
import ast
from collections import deque
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/pass20"
PUBLIC = OUT / "CSA008_preplan_public.json"
CHOICE = OUT / "CSA008_preplan_choice.json"
wrapper = json.loads(PUBLIC.read_text()); v = wrapper["view"]
choice = json.loads(CHOICE.read_text())
checks = []


def check(label, condition, detail=None):
    checks.append({"name": label, "passed": bool(condition), "detail": detail})
    if not condition:
        raise AssertionError(label)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def function(source, name):
    node = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
    return ast.get_source_segment(source, node)


own_hash = sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
check("frozen own-public content matches actor choice", own_hash == wrapper["public_view_hash"] == choice["public_view_hash"] == "706f81c78c95dc486a3981d5b89ac252e08bd9dbf606119b9be23c60a5aea3b4")
check("own hand only and public opposing count1", v["own_hand"] == [49, 27] and v["opponent_card_count"] == 1 and not {"hands", "deck", "rng", "seed", "dice_rng_state", "general_rng_state", "dispatch_state"}.intersection(v))
check("normalCSA strategy current public clocks", v["turn"] == 2 and v["phase"] == "strategy" and v["current_side"] == "CSA" and v["normal_round"] == {"USA": 4, "CSA": 3})
check("expiring-gain public count window and EVENT first", len(v["own_hand"]) <= 2 and v["opponent_card_count"] <= 1 and v["face_up_dispatch"]["id"] == "CSA-14" and v["face_up_dispatch"]["purposes"][0] == "EVENT")
check("actual selected27EC no identity or index choice", choice["kind"] == "event" and choice["side"] == "CSA" and choice["card_number"] == 27 and choice["use"] == "EC" and choice["payload"] == {"choices": {}})
check("Charleston occupation achieved but new political objective not pre-awarded", v["objectives"]["CSA"] == {"target": "Charleston, WV", "plays_remaining": 1} and choice["objective"] == "West Virginia" and choice["objective_achieved"] is False)
cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
face_hashes = {}
with zipfile.ZipFile(ROOT.parent / "upload/For_the_People_3.5.vmod.zip") as z:
    for n in (27, 49):
        face_hashes[str(n)] = sha256(z.read(cards[n]["image_member"])).hexdigest()
        check(f"visually viewed actual face{n} matches original immutable member and metadata", face_hashes[str(n)] == cards[n]["image_sha256"] == sha(ROOT / f"tmp/actor_card_faces/{n:03d}.png"))
check("27printedCSA random discard ordinary disposition", cards[27]["ops"] == 3 and cards[27]["event_side"] == "CSA" and cards[27]["event_disposition_prototype"] == "Card Discarded" and "Choctaw Indians" in cards[27]["title"])
check("49actualseparateCSA3OCcard retained not a replacement", cards[49]["ops"] == 3 and cards[49]["event_side"] == "CSA" and cards[49]["event_disposition_prototype"] == "Card Discarded" and "Commerce Raider" in cards[49]["title"] and "one held #49 normal play" in choice["policy_reason"]["actual_card_window"])
check("FIpublicthreshold unmet103below110", v["sw"]["CSA"]["value"] == 103 < 110 and v["foreign_intervention"] is False)
check("opponentEPqualification absent from ownpublic", "ep_qualified_while_held" not in v and v["emancipation"] is False)
state_source = (ROOT / "src/simulation/state.py").read_text()
check("ownSpecialflag is owner-specific not enemyproof", '81 in self.hands[side] and self.ep_qualified_while_held' in state_source)

board = (ROOT / "src/simulation/board_events.py").read_text()
turns = (ROOT / "src/simulation/turns.py").read_text()
random_discard = function(board, "_random_discard")
apply_board = function(board, "_apply_board_effect")
prepare = function(board, "prepare_board_event")
play = function(board, "play_prepared_board_event")
turn_apply = function(turns, "_apply")
forced = function(state_source, "force_discard")
finish = function(state_source, "finish")
check("random branch accepts no actor selection keys", "_choice_keys(choices,())" in apply_board and "if allow_random:_random_discard" in apply_board and "randomness_deferred" in apply_board)
check("prepare checks real held card side and normal timing", all(t in prepare for t in ["card_number not in state.hands[side]", "state.current_side!=side", "state.deck.resolving", "Wrong faction for this event"]))
check("normaleventpreparation reservesbeforedeferredvalidation", prepare.index("reserved.deck.reserve") < prepare.index("_apply_board_effect") and "allow_random=False" in prepare)
check("preparation does not invoke RNGselection or consume identity", "_random_discard(" not in prepare and "rng." not in prepare and "random hand" not in prepare.lower().split('"""')[-1])
check("actual effect validates reservation then permits random branch", "work.canonical_hash()!=plan.reserved_state_hash" in play and "allow_random=True" in play and "return driver.play_normal" in play)
check("actual choice is uniform index of actual nonempty hand", "rng.randrange(len(state.hands[enemy]))" in random_discard and "selected=state.hands[enemy][index]" in random_discard and "if not state.hands[enemy]" in random_discard)
check("Special eligibility only after real selection", random_discard.index("selected=state.hands[enemy][index]") < random_discard.index("qualified=") and "state.ep_qualified_while_held" in random_discard and "state.sw['CSA']['value']>=110" in random_discard)
check("qualifiedSpecial resolves real response and remove event", "if qualified:" in random_discard and "play_response(enemy,selected,effect" in random_discard and "remove_on_event=True" in random_discard and "_special(work,ctx,selected,{},nested)" in random_discard)
check("unqualifiedSpecial forces explicitfalse and ordinarydiscard", "special_qualified=False if selected in {81,82} else None" in random_discard and "Qualified forced Special discard requires its event effects" in forced and "self.discard.append(number)" in forced)
check("unqualifiedSpecial marks later reshuffle no immediate draw", "self.reshuffle_before_next_turn = True" in forced and "draw_one" not in random_discard and "draw_one" not in forced)
special = function(board, "_special")
check("EPqualifiedbranchrequiresactuallosschoiceandrealSW", "not state.ep_qualified_while_held" in special and "_selected_losses(state,ctx,choices,81,'CSA','CSA',3)" in special and "_sw_delta(state,'CSA',-10" in special and "_sw_delta(state,'USA',-5" in special)
check("Specialpermanentremoval enforced by deck finish", 'if number in {81, 82}' in finish and 'Implemented Special Events are removed permanently' in finish)
check("outer event atomicclone reservation then effect then commit", turn_apply.index("work = self.state.clone()") < turn_apply.index("work.deck.reserve") < turn_apply.index("receipt = effect(work)") < turn_apply.index("self.state.replace_with(work)"))
check("normal remaining-hand rule keepsCSA49owed", 'elif work.hands[enemy]' in turn_apply and 'elif work.hands[side]' in turn_apply and 'work.current_side = side' in turn_apply and 'work.phase = "capital_relocation"' in turn_apply)
check("onlynormalcardadvancesround no forcedSpecialnormaltick", 'if kind == "normal":' in turn_apply and 'work.normal_round[side] += 1' in turn_apply and 'work.strategy_round += 1' in turn_apply and 'printed_replacement_draws' not in play)

spaces, generals = v["spaces"], v["generals"]
all_edges, nodes = [], {}
part_paths = [ROOT / "data/simulation" / f"map_{r}.json" for r in ("east", "center", "west")]
for path in part_paths:
    part = json.loads(path.read_text()); all_edges += part["edges"]
    nodes.update({n["name"]: n for n in part["nodes"]})


def control(n):
    s = spaces[n]
    return s["pc"] or v["state_control"].get(s["state"]) or s["home_side"]


def neighbors(n):
    return [(e["b"] if e["a"] == n else e["a"], e) for e in all_edges if n in (e["a"], e["b"]) and {"road", "rail"}.intersection(e["modes"]) and e["ordinary_strategy_movement"] and e["available_from_turn"] <= v["turn"]]


def positive_land_path(path, side):
    enemy = "CSA" if side == "USA" else "USA"
    return all(any(dest == b and e["river"] is None for dest, e in neighbors(a)) for a, b in zip(path, path[1:])) and all(control(n) in (None, side) and not spaces[n]["infantry"][enemy] and spaces[n]["fort"] != enemy and not any(v["cavalry"][c]["side"] == enemy for c in spaces[n]["cavalry"]) for n in path[1:])


counter = ["Grafton", "Franklin, WV"]
grafton = spaces["Grafton"]; franklin = spaces["Franklin, WV"]
check("public hypotheticalBurnside5Buell package legalfromGrafton", grafton["infantry"]["USA"] == 5 and grafton["generals"] == ["Burnside", "Buell"] and generals["Burnside"]["strategy"] == 2 and generals["Buell"]["political"] <= generals["Burnside"]["political"] and grafton["army"] is None)
check("FranklinemptyCSApcaccessiblebyoneordinaryCorpsroad", franklin["pc"] == "CSA" and sum(franklin["infantry"].values()) == 0 and not franklin["generals"] and not franklin["fort"] and any(n == "Franklin, WV" and "road" in e["modes"] and e["river"] is None for n, e in neighbors("Grafton")))
interceptors = [n for n, _ in neighbors("Franklin, WV") if spaces[n]["infantry"]["CSA"] + len([c for c in spaces[n]["cavalry"] if v["cavalry"][c]["side"] == "CSA"]) > 0 and any(generals[g]["side"] == "CSA" for g in spaces[n]["generals"])]
check("no actualCSAordinaryinterceptoradjacentFranklin", interceptors == [])
counter_loc = ["Franklin, WV", "Grafton", "Uniontown", "Pittsburgh"]
check("hypotheticalFranklinoccupation has positivefriendlynextphaseLOC", positive_land_path(counter_loc, "USA") and nodes["Pittsburgh"]["properties"]["north_exit_rail"] is True)
check("hypotheticalcounterdoesnotasserthiddencardcanpay", "does not assume" in choice["policy_reason"]["public_counter_route"])
char_loc = ["Charleston, WV", "Lewisburg", "Wytheville", "Lynchburg", "Charlottesville", "Gordonsville", "Hanover", "Richmond"]
second = ["Richmond", "Petersburg", "Hickford Jct", "Weldon", "Raleigh", "Fayetteville, NC"]
check("actualCharleston5SP2generals supplied by intactresourceLOC", spaces["Charleston, WV"]["infantry"]["CSA"] == 5 and spaces["Charleston, WV"]["generals"] == ["Smith", "Beauregard"] and positive_land_path(char_loc, "CSA") and positive_land_path(second, "CSA") and spaces["Richmond"]["resource_value"] > 0 and not spaces["Richmond"]["resource_destroyed"] and spaces["Fayetteville, NC"]["resource_value"] > 0 and not spaces["Fayetteville, NC"]["resource_destroyed"])
wv_now = {n: s["pc"] for n, s in spaces.items() if s["state"] == "West Virginia"}
check("currentWVfourUSAthreeCSAstatealreadyCSA", sum(x == "USA" for x in wv_now.values()) == 4 and sum(x == "CSA" for x in wv_now.values()) == 3 and v["state_control"]["West Virginia"] == "CSA")
projected = dict(wv_now); projected["Charleston, WV"] = "CSA"
check("conditionaloccupationphasegivesUSA3CSA4withnofirstcontrolaward", sum(x == "USA" for x in projected.values()) == 3 and sum(x == "CSA" for x in projected.values()) == 4 and v["border_first_control"]["West Virginia"] == "CSA")
with_counter = dict(projected); with_counter["Franklin, WV"] = "USA"
check("publiccountercouldrestoreUSA4atproperoccupationphase", sum(x == "USA" for x in with_counter.values()) == 4)
check("Specialunknownsacknowledgedbeforefuture49andphase", "unknown before actual resolution" in choice["mandatory_discard_handling"]["uncertainty"] and "actual forced-discard Special resolution" in choice["phase_forecast_if_current_board_conditions_remain"]["limits"])

bound = [PUBLIC, CHOICE, Path(__file__), ROOT / "src/simulation/board_events.py", ROOT / "src/simulation/state.py", ROOT / "src/simulation/turns.py", ROOT / "src/simulation/services.py", ROOT / "data/module_cards.json", ROOT / "data/event_policy.json", ROOT / "research/rules_2024_layout.txt", ROOT / "docs/DESIGN_SPECIFICATION.md"] + part_paths
result = {
    "schema": "a-house-divided.public-source-preplan-review.v1", "created_utc": datetime.now(timezone.utc).isoformat(),
    "passed": True, "checks_passed": len(checks), "checks_failed": 0, "checks": checks,
    "choice": "CSA008 proposed only", "public_view_hash": own_hash,
    "live_card_payments": 0, "game_or_RNG_executions": 0, "simulated_draws": 0, "new_games": 0,
    "current_input_boundary": "Frozen CSA008 choice and current own-publicCSA only, actual original27/49 faces, static primary rules/source/map. No opposing hand/private state/RNG/currentUSAview used in this verification.",
    "reviewer_history_provenance": "Reviewer previously encountered the remaining opposing identity during authorized USA008 actual accounting, and Dispatch internals in an acknowledged diagnostic error. Reviewer is not globally blind. The separate CSA actor selected this choice from its own public view before review and has not received opposing identity. No known hidden identity conditions this contract assessment or appears in this output.",
    "source_author_overlap": "Reviewer authored responses/Campaign source, not board_events.py, state.py or turns.py; this is static contract review, not independent runtime validation of every branch.",
    "actual_faces_sha256": face_hashes,
    "uniformity_basis": "randrange(actual_hand_length) then actual hand[index], performed only after reservation on actual play; no simulated draw or empirical randomness test. A public hand count1 guarantees one card is removed regardless of its undisclosed identity.",
    "conditional_special_branches_source_reviewed_not_executed": [
        {"selected_type": "ordinary", "scope": "Force-discard only; selected ordinary event does not execute; no replacement."},
        {"selected_type": "unqualifiedSpecial", "scope": "Discard and mark reshuffle before next turn; no Special event effect."},
        {"selected_type": "qualifiedEP", "scope": "Actual hidden while-held qualification is unknown here; if true, execute real forced response,3CSAinfantry choice/SW/flags/consequences and remove Special before outer play completes. No exact finalSW/SP forecast is certified."},
        {"selected_type": "FI", "scope": "Current publicCSA103<110 means not qualified at this selection window; no ForeignIntervention effect. A different eligible-state branch is outside this actual position and was not executed/tested here."},
    ],
    "normal_transition_contract": "Outer27 completes oneCSA normal play. With opposing hand emptied and real49stillheld, CSA retains the next normal decision under3.32; mandatory Special/terminal effects precede it. No free49execution, replacement, invented opposing pass card or premature phase award.",
    "public_counter_example": {"move": counter, "positive_LOC_after_occupation": counter_loc, "ordinary_interceptors": interceptors, "assumes_hidden_OC_available": False},
    "conditional_Charleston_LOC": char_loc,
    "conditional_WV_PC_counts": {"now": {"USA": 4, "CSA": 3}, "after_Charleston_conversion_without_counter": {"USA": 3, "CSA": 4}, "with_hypothetical_Franklin_counter": {"USA": 4, "CSA": 3}},
    "preexecution_material_corrections": [],
    "audit_harness_errors": ["Attempted source-image base64 transport exceeded text output limit and failed JSON parsing; viewed the already existing actual27/49PNG files instead. No game state/RNG or source file was modified."],
    "limitations": ["No live preparation/payment/execution or RNG evaluation", "No actual selected discard identity predicted or reported", "Hypothetical Special branches are source-reviewed only, not claimed runtime-tested", "No all-alternatives optimality proof, automatic finalWV/SW/scenario result or completed game"],
    "source_bindings_sha256": {str(path.relative_to(ROOT)): sha(path) for path in bound},
}
(OUT / "CSA008_preplan_review.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: result[k] for k in ("passed", "checks_passed", "checks_failed", "live_card_payments", "game_or_RNG_executions", "public_view_hash")}))
