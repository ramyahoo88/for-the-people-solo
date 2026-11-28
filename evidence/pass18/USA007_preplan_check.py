"""Bounded pre-execution audit: own public input, static sources and legacy CRT.

No WorldState, TurnDriver, live action, opposing hand or RNG is loaded. The
literal medium columns below are read from GMT2024 rule7.10 and cross-checked
against the older separately transcribed combat.py, not simulation/battle.py.
"""
from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.combat import Battle, resolve_roll

OUT = ROOT / "evidence/pass18"
PUBLIC = OUT / "USA007_preplan_public.json"
CHOICE = OUT / "USA007_preplan_choice.json"
checks = []


def check(name, condition, detail=None):
    checks.append({"name": name, "passed": bool(condition), "detail": detail})
    if not condition:
        raise AssertionError(name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


wrapper = json.loads(PUBLIC.read_text())
view = wrapper["view"]
choice = json.loads(CHOICE.read_text())
canonical_public_hash = sha256(json.dumps(view, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
check("own public content matches wrapper and selected choice", canonical_public_hash == wrapper["public_view_hash"] == choice["public_view_hash"] == "133b447db7e7243d30fdbcb6a9e61cb20f57b081549ee583d82c7018656864d1")
check("input contains no private deck or RNG", not {"rng", "rng_state", "deck", "hands", "opponent_hand"}.intersection(view))
check("actual own hand and public enemy count", view["own_hand"] == [13, 4, 107] and view["opponent_card_count"] == 3)
check("strategy turn and normal clocks", view["turn"] == 2 and view["phase"] == "strategy" and view["current_side"] == "USA" and view["normal_round"] == {"USA": 2, "CSA": 2})
check("actual Dispatch and press threshold", view["face_up_dispatch"]["id"] == "USA-07" and view["face_up_dispatch"]["purposes"][0] == "ATTACK" and view["face_up_dispatch"]["normal_attack_wins_required"] == 18)
check("no continuing objective", view["objectives"]["USA"] == {"target": None, "plays_remaining": 0})

spaces, generals = view["spaces"], view["generals"]
part = json.loads((ROOT / "data/simulation/map_east.json").read_text())
nodes = {n["name"]: n for n in part["nodes"]}
edges = {f"east:{i:04d}": e for i, e in enumerate(part["edges"])}
cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}


def control(name):
    s = spaces[name]
    return s["pc"] or view["state_control"].get(s["state"]) or s["home_side"]


def neighbors(name, *, ordinary=True):
    result = []
    for eid, edge in edges.items():
        if name not in (edge["a"], edge["b"]):
            continue
        if not set(edge["modes"]).intersection({"road", "rail"}):
            continue
        if ordinary and not edge["ordinary_strategy_movement"]:
            continue
        if view["turn"] < edge["available_from_turn"]:
            continue
        result.append((edge["b"] if edge["a"] == name else edge["a"], eid, edge))
    return result


def valid_land_path(path, *, side=None, excluded=None):
    for a, b in zip(path, path[1:]):
        opts = [e for dest, _, e in neighbors(a, ordinary=False) if dest == b]
        if not opts or not any(e.get("river") is None for e in opts):
            return False
    if side:
        other = "CSA" if side == "USA" else "USA"
        for n in path[1:]:
            if n == excluded or control(n) not in (None, side) or spaces[n]["infantry"][other] or spaces[n]["fort"] == other:
                return False
    return True


def friendly_path(a, b, side):
    queue = deque([(a, [a])]); visited = {a}
    while queue:
        here, path = queue.popleft()
        if here == b:
            return path
        for dest, _, edge in neighbors(here, ordinary=False):
            if dest in visited or edge.get("river") is not None:
                continue
            if valid_land_path([here, dest], side=side):
                visited.add(dest); queue.append((dest, path + [dest]))
    return None


p = choice["payload"]
check("selected exact Corps and real card", choice["kind"] == "move" and choice["side"] == "USA" and choice["use"] == "OC" and choice["card_number"] == 13 and p["kind"] == "CORPS" and p["commander"] == "Pope" and p["infantry"] == 6 and not p["cavalry"] and not p["companions"])
check("only held2OC can pay Pope2", cards[13]["ops"] == generals["Pope"]["strategy"] == 2 and [n for n in view["own_hand"] if cards[n]["ops"] >= 2] == [13])
check("OC does not grant the CSA event", cards[13]["event_side"] == "CSA" and cards[13]["title"] == "Missouri Guerrilla Raids" and choice["use"] == "OC")
dc = spaces["Washington, DC"]; army = view["armies"][dc["army"]]
check("source actual11infantry six generals Army fort", dc["infantry"]["USA"] == 11 and len(dc["generals"]) == 6 and dc["fort"] == "USA" and army["commander"] == "McDowell")
highest_subordinate = max(army["subordinates"], key=lambda g: generals[g]["political"])
check("Pope is not commander or highestP subordinate", p["commander"] in army["subordinates"] and highest_subordinate == "McClellan" and p["commander"] not in (army["commander"], highest_subordinate))
check("no origin-eligible optional companion", [g for g in dc["generals"] if g != "Pope" and generals[g]["political"] <= generals["Pope"]["political"]] == [])
left_infantry, left_generals = 11 - 6, len(dc["generals"]) - 1
check("departure leaves Army5SP5generals and protected roles", left_infantry == 5 and left_generals == 5 and left_generals <= left_infantry + 3 and left_infantry >= 2 and army["commander"] != "Pope" and highest_subordinate != "Pope")
check("Corps true6SP cap and field package", p["infantry"] == min(6, dc["infantry"]["USA"] - 2) and p["infantry"] > 0)
target = spaces["Winchester, VA"]
check("target1SP no general Army fort cavalry or protected capital/resource", target["infantry"]["CSA"] == 1 and not target["generals"] and not target["army"] and not target["fort"] and not target["cavalry"] and not target["resource_value"] and "Winchester, VA" not in view["capitals"].values() and not nodes["Winchester, VA"]["properties"]["union_state_capital"])

route = [p["origin"]]
for index, step in enumerate(p["steps"]):
    edge = edges[step["edge_id"]]; origin = route[-1]; dest = step["destination"]
    check(f"route step{index + 1} real available ordinary edge", step["action"] == "move" and {edge["a"], edge["b"]} == {origin, dest} and step["mode"] in edge["modes"] and edge["ordinary_strategy_movement"] and edge["available_from_turn"] <= view["turn"] and edge["reviewed"] and edge.get("river") is None)
    route.append(dest)
check("exact three-space road rail road route and ordinary8MP bound", route == ["Washington, DC", "Frederick", "Harpers Ferry", "Winchester, VA"] and [s["mode"] for s in p["steps"]] == ["road", "rail", "road"] and len(p["steps"]) == 3 <= 8)
check("B&O is not an ordinary shortcut or interception edge", edges["east:0139"]["ordinary_strategy_movement"] is False and edges["east:0139"]["restrictions"]["ordinary_interception"] is False)
check("no pickup drop conversion or rail-bonus step", all(s["action"] == "move" for s in p["steps"]) and len({s["mode"] for s in p["steps"]}) == 2)
adjacent_interception = {}
for dest in route[1:]:
    if spaces[dest]["infantry"]["USA"] or spaces[dest]["fort"] == "USA":
        possible = []
        reason = "5.81 enemy-occupied destination blocks CSA interception"
    else:
        possible = [n for n, _, _ in neighbors(dest) if spaces[n]["infantry"]["CSA"] + len(spaces[n]["cavalry"]) > 0 and any(generals[g]["side"] == "CSA" for g in spaces[n]["generals"])]
        reason = "no actual adjacent CSA force with general"
    adjacent_interception[dest] = {"origins": possible, "reason": reason}
    check(f"no ordinary adjacent CSA interception into {dest}", not possible, adjacent_interception[dest])

attacker_supply = ["Harpers Ferry", "Frederick", "Baltimore", "Wilmington, DE", "Philadelphia"]
endpoint_supply = ["Winchester, VA"] + attacker_supply
defender_supply = ["Winchester, VA", "Strasburg", "Manassas", "Culpepper", "Gordonsville", "Hanover", "Richmond"]
second_resource = friendly_path("Richmond", "Fayetteville, NC", "CSA")
check("attacker battle LOC uses friendly approach HarpersFerry to northern rail exit", control("Harpers Ferry") == "USA" and valid_land_path(attacker_supply, side="USA") and nodes["Philadelphia"]["properties"]["north_exit_rail"])
check("post-occupation endpoint positiveLOC without immediate PC", valid_land_path(endpoint_supply, side="USA") and control("Winchester, VA") == "CSA")
check("defender positiveLOC excludes attacking origin", "Harpers Ferry" not in defender_supply and valid_land_path(defender_supply, side="CSA", excluded="Harpers Ferry"))
check("Richmond resource remains linked to second undestroyed resource", spaces["Richmond"]["resource_value"] > 0 and not spaces["Richmond"]["resource_destroyed"] and spaces["Fayetteville, NC"]["resource_value"] > 0 and not spaces["Fayetteville, NC"]["resource_destroyed"] and bool(second_resource))
check("both sides ordinary supply; no Shenandoah battle-source substitution", valid_land_path(attacker_supply, side="USA") and valid_land_path(defender_supply, side="CSA") and bool(second_resource))

man = spaces["Manassas"]
high_p = max(generals[g]["political"] for g in man["generals"])
high_names = [g for g in man["generals"] if generals[g]["political"] == high_p]
check("Manassas highestP tie includes Johnston and Bragg", sorted(high_names) == ["Bragg", "J. Johnston"] and generals["J. Johnston"]["defense"] == 2)
intercept_moving = {"infantry": 6, "generals": ["J. Johnston", "Bragg"]}
intercept_left = {"infantry": 1, "generals": ["Beauregard", "Smith"]}
check("credible interceptor exact capacity and mandatory source support", man["infantry"]["CSA"] == intercept_moving["infantry"] + intercept_left["infantry"] and set(man["generals"]) == set(intercept_moving["generals"] + intercept_left["generals"]) and len(intercept_moving["generals"]) == 2 and len(intercept_left["generals"]) <= intercept_left["infantry"] + 1 and intercept_left["infantry"] > 0)
check("credible Manassas Strasburg link exists", any(n == "Strasburg" for n, _, _ in neighbors("Manassas")))
check("both nominated Burnside alternatives encounter Strasburg", valid_land_path(["Grafton", "Franklin, WV", "Strasburg", "Winchester, VA"]) and valid_land_path(["Grafton", "Franklin, WV", "Staunton", "Strasburg", "Winchester, VA"]))
check("Burnside arrival Strasburg has no ordinary friendly approach", control("Franklin, WV") == control("Staunton") == "CSA" and spaces["Winchester, VA"]["infantry"]["CSA"] == 1 and control("Culpepper") == "CSA" and control("Manassas") == "CSA")
check("Burnside companion does not add Corps battle rating", generals["Burnside"]["offense"] == 0 and generals["Buell"]["political"] <= generals["Burnside"]["political"])

# Independent literal transcription of the primary medium columns,1D6 modified
# result1..10. The actor's no-response facts exclude special casualty/fort cases.
M_ATT = (1, 1, 1, 1, 1, 1, 2, 3, 3, 3)
M_DEF = (0, 1, 1, 1, 1, 2, 2, 2, 2, 3)
cases = [
    ("selected_Pope6_Winchester1", 6, 1, 5, 0, False, 36),
    ("Pope6_Manassas7", 6, 7, 1, 2, False, 9),
    ("Burnside5_Manassas7", 5, 7, 0, 2, False, 4),
    ("optimistic_Pope6_Richmond2", 6, 2, 3, 4, True, 8),
    ("Burnside5_intercepted_by6", 5, 6, 0, 6, False, 0),
]
forecasts = []
for name, a_sp, d_sp, a_drm, d_drm, protected, expected in cases:
    rows = []
    for a_die, d_die in product(range(1, 7), repeat=2):
        raw_d = M_DEF[min(10, a_die + a_drm) - 1]
        raw_a = M_ATT[min(10, d_die + d_drm) - 1]
        star = a_die + a_drm >= 7 and not protected
        winner = "attacker" if raw_d > raw_a or (raw_d == raw_a and star) else "defender"
        a_survive = a_sp - min(a_sp, raw_a, 2 * d_sp)
        d_survive = d_sp - min(d_sp, raw_d, 2 * a_sp)
        legacy = resolve_roll(Battle(a_sp, d_sp, a_drm, d_drm, resource_or_capital=protected, attacker_force="corps"), a_die, d_die)
        assert (raw_a, raw_d, winner, a_survive, d_survive) == (legacy["raw_crt_against_attacker"], legacy["raw_crt_against_defender"], legacy["battle_winner"], legacy["attacker_sp_before_retreat"], legacy["defender_sp_before_retreat"])
        rows.append({"attacker_die": a_die, "defender_die": d_die, "raw_crt_against_attacker": raw_a, "raw_crt_against_defender": raw_d, "formal_winner": winner, "attacker_survivors": a_survive, "defender_survivors": d_survive})
    wins = sum(r["formal_winner"] == "attacker" and r["attacker_survivors"] > 0 for r in rows)
    check(f"36 literal medium pairs agree with legacy transcription: {name}", len(rows) == 36 and wins == expected, {"surviving_formal_win_pairs": wins})
    forecasts.append({"name": name, "attacker_sp": a_sp, "defender_sp": d_sp, "final_attacker_drm": a_drm, "final_defender_drm": d_drm, "protected": protected, "pair_count": 36, "surviving_formal_win_pairs": wins, "rows": rows})

selected = forecasts[0]
check("selected total7 is medium and6:1 is not overrun", 6 <= selected["attacker_sp"] + selected["defender_sp"] <= 19 and selected["attacker_sp"] < 10 * selected["defender_sp"])
check("selected DRMs are Pope1 plusratio4 versusleaderless0", generals["Pope"]["offense"] + 4 == selected["final_attacker_drm"] == 5 and selected["final_defender_drm"] == 0)
check("all ordinary pairs eliminate1CSA and leave5USA", all(r["attacker_survivors"] == 5 and r["defender_survivors"] == 0 and r["formal_winner"] == "attacker" for r in selected["rows"]))
check("7.72 exempts Pope at unchanged6:1 despite modified10+", selected["attacker_sp"] >= 3 * selected["defender_sp"] and "cannot kill Pope" in choice["source_checks"]["selected_36_pair_tally"])
check("attack meets18 gate without full-operation probability claim", selected["surviving_formal_win_pairs"] == 36 >= view["face_up_dispatch"]["normal_attack_wins_required"] and "conditional" in choice["source_checks"]["selected_36_pair_tally"])
check("no immediate target PC, state change or SW claimed", "No PC is placed by entry" in choice["source_checks"]["effects_and_timing"] and "Medium battle awards no large-battle SW" in choice["source_checks"]["effects_and_timing"] and view["sw"] == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 103, "direction": "+"}} and view["state_control"]["West Virginia"] == "CSA")

bindings = [PUBLIC, CHOICE, Path(__file__), ROOT / "src/combat.py", ROOT / "data/simulation/map_east.json", ROOT / "data/module_cards.json", ROOT / "research/rules_2024_layout.txt", ROOT / "docs/FORCE_PROCEDURE.md", ROOT / "docs/REACTIONS.md"]
result = {
    "schema": "a-house-divided.bounded-preplan-review.v1",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "result": "PASS_WITH_PREEXECUTION_WORDING_CORRECTION_APPLIED",
    "action": "USA007 proposed only; no payment or execution",
    "public_view_hash": canonical_public_hash,
    "checks_passed": len(checks), "checks_failed": 0,
    "checks": checks,
    "conditional_pair_evaluations": 180,
    "selected_battle_pair_evaluations": 36,
    "battle_forecasts": forecasts,
    "route": route,
    "ordinary_interception": adjacent_interception,
    "attacker_battle_loc": attacker_supply,
    "post_occupation_loc": endpoint_supply,
    "defender_battle_loc": defender_supply,
    "Richmond_second_resource_link": second_resource,
    "credible_interceptor": {"moving": intercept_moving, "left": intercept_left, "basis": "5.81 excess movement capacity plus minimum organizational support5.34; two generals move under5.33"},
    "preexecution_correction": "Rule7.72 exempts attacker general casualties at unchanged6:1; actor wording corrected before any execution. Payload unchanged.",
    "author_provenance": "Reviewer authored responses.py/response_policy.py/Campaign, not military.py/battle.py/combat.py. Response-source overlap means this is not an independent algorithm audit of interception/response code. Checks use literal primary CRT and public map/forces, not new battle/response engine execution.",
    "limits": ["No live card payment or execution", "No battle dice drawn and no RNG inspected", "No opposing hand/private snapshot/future plan inspected", "Conditional ordinary CRT rows exclude enemy card effects and changed-force branches", "No exhaustive all-map policy optimality proof", "No full-operation success probability, new independent game sample, completed game, win rate or physical playtest"],
    "initial_audit_harness_errors": ["An exploratory public-file read first addressed wrapper['spaces'] rather than wrapper['view']['spaces']; corrected immediately, no simulation or artifact mutation"],
    "bindings_sha256": {str(p.relative_to(ROOT)): digest(p) for p in bindings},
}
(OUT / "USA007_preplan_review.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: result[k] for k in ("result", "checks_passed", "checks_failed", "conditional_pair_evaluations", "selected_battle_pair_evaluations", "public_view_hash")}))
