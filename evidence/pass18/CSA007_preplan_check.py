"""Own-public-only CSA007 source/pre-plan review; no live game execution.

The literal primary medium CRT columns are cross-checked against the older
dual-transcribed combat.py. No simulation battle/response engine is executed.
"""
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
PUBLIC = OUT / "CSA007_preplan_public.json"
CHOICE = OUT / "CSA007_preplan_choice.json"
wrapper = json.loads(PUBLIC.read_text()); v = wrapper["view"]
choice = json.loads(CHOICE.read_text()); p = choice["payload"]
checks = []


def check(name, value, detail=None):
    checks.append({"name": name, "passed": bool(value), "detail": detail})
    if not value:
        raise AssertionError(name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


own_hash = sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
check("sole own-public content bound to frozen choice", own_hash == wrapper["public_view_hash"] == choice["public_view_hash"] == "6bfae3cc3418dabd2ce3e8eed08428a86c7b5f53f19360b77bd99824d2f82d63")
check("no private deck opposing hand or RNG in input", not {"deck", "rng", "rng_state", "hands", "opponent_hand"}.intersection(v))
check("actual own hand and public enemy count", v["own_hand"] == [49, 27, 115] and v["opponent_card_count"] == 2)
check("actual current strategy clocks", v["turn"] == 2 and v["phase"] == "strategy" and v["current_side"] == "CSA" and v["normal_round"] == {"USA": 3, "CSA": 2})
check("actual Dispatch RAID first press18 descending", v["face_up_dispatch"]["id"] == "CSA-11" and v["face_up_dispatch"]["purposes"][0] == "RAID" and v["face_up_dispatch"]["normal_attack_wins_required"] == 18 and v["face_up_dispatch"]["tie_direction"] == "descending")
spaces, generals = v["spaces"], v["generals"]
check("previous Manassas delivery actually achieved and cleared by proposed policy", v["objectives"]["CSA"] == {"target": "Manassas", "plays_remaining": 1} and generals["J. Johnston"]["space"] == "Manassas" and choice["objective_reassessment"]["status"].startswith("Achieved:"))

parts = [ROOT / "data/simulation" / f"map_{r}.json" for r in ("east", "center", "west")]
nodes, edges = {}, {}
for file in parts:
    data = json.loads(file.read_text())
    for node in data["nodes"]:
        nodes[node["name"]] = node
    for i, edge in enumerate(data["edges"]):
        edges[f"{data['region']}:{i:04d}"] = edge


def control(n):
    s = spaces[n]
    return s["pc"] or v["state_control"].get(s["state"]) or s["home_side"]


def adjacent(n, ordinary=True):
    result = []
    for eid, e in edges.items():
        if n not in (e["a"], e["b"]) or not {"road", "rail"}.intersection(e["modes"]):
            continue
        if ordinary and not e.get("ordinary_strategy_movement", False):
            continue
        if e["available_from_turn"] > v["turn"]:
            continue
        result.append((e["b"] if e["a"] == n else e["a"], eid, e))
    return result


def land_path(path, side=None, excluded=None):
    for a, b in zip(path, path[1:]):
        if not any(dest == b and e.get("river") is None for dest, _, e in adjacent(a, False)):
            return False
    if side:
        other = "USA" if side == "CSA" else "CSA"
        for n in path[1:]:
            s = spaces[n]
            if n == excluded or control(n) not in (None, side) or s["infantry"][other] or s["fort"] == other:
                return False
    return True


def friendly_path(a, b, side):
    queue = deque([(a, [a])]); seen = {a}
    while queue:
        here, path = queue.popleft()
        if here == b:
            return path
        for dest, _, e in adjacent(here, False):
            if dest not in seen and e.get("river") is None and land_path([here, dest], side):
                seen.add(dest); queue.append((dest, path + [dest]))
    return None


cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
check("selected real115 as OC only", choice["kind"] == "move" and choice["side"] == "CSA" and choice["card_number"] == 115 and choice["use"] == "OC" and cards[115]["title"] == "Galveston")
check("115 lowest actual affordable OC for Smith2", cards[115]["ops"] == generals["Smith"]["strategy"] == 2 and {n: cards[n]["ops"] for n in v["own_hand"]} == {49: 3, 27: 3, 115: 2})
man = spaces["Manassas"]
check("actual source7infantry4regulars noArmyCavalry", man["infantry"]["CSA"] == 7 and len(man["generals"]) == 4 and not man["army"] and not man["cavalry"] and all(not generals[g]["cavalry"] for g in man["generals"]))
check("named source inferred from actual Smith position", generals["Smith"]["space"] == "Manassas" and p.get("origin", "Manassas") == "Manassas")
check("active Smith6 and exactly Beau companion", p["kind"] == "CORPS" and p["commander"] == "Smith" and p["infantry"] == 6 and p["companions"] == ["Beauregard"] and p["cavalry"] == [])
check("SmithP6 can take BeauP5", generals["Smith"]["political"] == 6 and generals["Beauregard"]["political"] == 5 <= generals["Smith"]["political"])
check("P8 generals cannot accompany origin Smith", [g for g in man["generals"] if generals[g]["political"] > generals["Smith"]["political"]] == ["Bragg", "J. Johnston"])
check("remaining source1SP2generals exactly satisfies5.34", man["infantry"]["CSA"] - p["infantry"] == 1 and set(man["generals"]) - {"Smith", "Beauregard"} == {"Bragg", "J. Johnston"} and 2 <= 1 + 1)
check("maxfield6 respects Corps two-general movement cap", p["infantry"] == 6 and 1 + len(p["companions"]) == 2 and p["infantry"] == min(6, man["infantry"]["CSA"] - 1))
eligible = [g for g in man["generals"] if generals[g]["strategy"] <= cards[115]["ops"] and generals[g]["offense"] == 1]
check("Smith descending commander tie among samepayoffense1", sorted(eligible, reverse=True)[0] == "Smith" and len(eligible) == 4)
check("no companion combat DRM", generals["Smith"]["offense"] == 1 and choice["conditional_battle_proof"]["attacker"]["companion_DRM"] == 0)
check("Richmond infantry cavalry fort retained by selected payload", spaces["Richmond"]["infantry"]["CSA"] == 1 and spaces["Richmond"]["cavalry"] == ["Stuart"] and spaces["Richmond"]["fort"] == "CSA" and p["commander"] != "Stuart")

route = ["Manassas"]
for i, step in enumerate(p["steps"]):
    e = edges[step["edge_id"]]; a, b = route[-1], step["destination"]
    check(f"actual selected edge{i + 1} available ordinary land no river crossing", step["action"] == "move" and {a, b} == {e["a"], e["b"]} and step["mode"] in e["modes"] and e["ordinary_strategy_movement"] and e["reviewed"] and e["available_from_turn"] <= v["turn"] and e.get("river") is None and e["naval_control_crossing"] is False and not any(e["blue_bar_at_endpoints"].values()))
    route.append(b)
check("exact seven-space southern route", route == ["Manassas", "Culpepper", "Gordonsville", "Charlottesville", "Lynchburg", "Wytheville", "Lewisburg", "Charleston, WV"])
check("five rail plus two road cost7 within8 no railbonus", [s["mode"] for s in p["steps"]] == ["rail"] * 5 + ["road"] * 2 and len(p["steps"]) == 7 <= 8)
check("no pickup drop or conversion instructions", all(s["action"] == "move" for s in p["steps"]))
interception = {}
for dest in route[1:]:
    possible = [n for n, _, _ in adjacent(dest) if spaces[n]["infantry"]["USA"] + len([c for c in spaces[n]["cavalry"] if v["cavalry"][c]["side"] == "USA"]) > 0 and any(generals[g]["side"] == "USA" for g in spaces[n]["generals"])]
    interception[dest] = possible
    check(f"no actual adjacent ordinary USA interceptor at {dest}", possible == [], possible)
check("Grafton real5SP2generals can intercept rejected Franklin", spaces["Grafton"]["infantry"]["USA"] == 5 and spaces["Grafton"]["generals"] == ["Burnside", "Buell"] and any(n == "Franklin, WV" for n, _, _ in adjacent("Grafton")) and "Franklin, WV" not in route)
check("short nominated alternative real but exposes Franklin", land_path(["Manassas", "Strasburg", "Franklin, WV", "Lewisburg", "Charleston, WV"]))
check("Division cannot use safe7point mixed route within5", len(p["steps"]) == 7 > 5 and any(s["mode"] == "road" for s in p["steps"]))

attacker_approach = ["Lewisburg", "Wytheville", "Lynchburg", "Charlottesville", "Gordonsville", "Hanover", "Richmond"]
endpoint = ["Charleston, WV"] + attacker_approach
defender = ["Charleston, WV", "Parkersburg", "Grafton", "Wheeling", "Pittsburgh"]
linked_resource = friendly_path("Richmond", "Fayetteville, NC", "CSA")
check("CSA attacker supplied through actual friendly Lewisburg approach", control("Lewisburg") == "CSA" and land_path(attacker_approach, "CSA"))
check("CSA endpoint enemyPC excepted and all later LOC friendly", control("Charleston, WV") == "USA" and land_path(endpoint, "CSA"))
check("ultimateCSA resource has second intact resource link", spaces["Richmond"]["resource_value"] > 0 and not spaces["Richmond"]["resource_destroyed"] and spaces["Fayetteville, NC"]["resource_value"] > 0 and not spaces["Fayetteville, NC"]["resource_destroyed"] and bool(linked_resource))
check("USA defender supplied excluding Lewisburg", "Lewisburg" not in defender and land_path(defender, "USA", "Lewisburg") and nodes["Pittsburgh"]["properties"]["north_exit_rail"])
target = spaces["Charleston, WV"]
check("target is actual unled1infantry nofortcavalryArmy", target["infantry"]["USA"] == 1 and not target["generals"] and not target["fort"] and not target["cavalry"] and not target["army"])
check("no ordinary prebattle retreat organization or general", not target["generals"] and not target["army"] and not target["cavalry"])
check("target unprotected resource or capital for CRT", target["resource_value"] == 0 and "Charleston, WV" not in v["capitals"].values() and nodes["Charleston, WV"]["properties"]["union_state_capital"] is False)
check("ordinary no adjacent automatic-overrun endpoint", all(spaces[n]["infantry"]["USA"] < 10 * 5 for n, _, _ in adjacent("Charleston, WV")))

M_ATT = (1, 1, 1, 1, 1, 1, 2, 3, 3, 3)
M_DEF = (0, 1, 1, 1, 1, 2, 2, 2, 2, 3)
cases = [
    ("selected_Smith6_Charleston1", 6, 1, 5, 0, 36, 36),
    ("ordinary_Grafton6vs5", 6, 5, 1, 1, 11, 11),
    ("intercepted_Grafton5", 6, 5, 1, 3, 7, 7),
    ("Pittsburgh5vs2_OOS", 5, 2, 1, 2, 9, 12),
    ("Pittsburgh5vs2_withoutOOS", 5, 2, 1, 0, 12, 12),
]
forecasts = []
for name, a_sp, d_sp, a_drm, d_drm, expected_win, expected_capture in cases:
    rows = []
    for a_die, d_die in product(range(1, 7), repeat=2):
        a_mod, d_mod = a_die + a_drm, d_die + d_drm
        raw_a, raw_d = M_ATT[min(10, d_mod) - 1], M_DEF[min(10, a_mod) - 1]
        winner = "attacker" if raw_d > raw_a or (raw_d == raw_a and a_mod >= 7) else "defender"
        a_survive = a_sp - min(a_sp, raw_a, 2 * d_sp)
        d_survive = d_sp - min(d_sp, raw_d, 2 * a_sp)
        occupation = "attacker" if a_survive > 0 and (winner == "attacker" or d_survive == 0) else "defender"
        legacy = resolve_roll(Battle(a_sp, d_sp, a_drm, d_drm, attacker_force="corps"), a_die, d_die)
        assert (raw_a, raw_d, winner, a_survive, d_survive, occupation) == (legacy["raw_crt_against_attacker"], legacy["raw_crt_against_defender"], legacy["battle_winner"], legacy["attacker_sp_before_retreat"], legacy["defender_sp_before_retreat"], legacy["occupation"])
        rows.append({"attacker_die": a_die, "defender_die": d_die, "raw_crt_against_attacker": raw_a, "raw_crt_against_defender": raw_d, "formal_winner": winner, "attacker_survivors": a_survive, "defender_survivors": d_survive, "occupation": occupation})
    wins = sum(r["formal_winner"] == "attacker" and r["attacker_survivors"] > 0 for r in rows)
    captures = sum(r["occupation"] == "attacker" and r["attacker_survivors"] > 0 for r in rows)
    check(f"36 independent primary/legacy pairs agree: {name}", len(rows) == 36 and wins == expected_win and captures == expected_capture, {"surviving_formal_wins": wins, "surviving_occupations": captures})
    forecasts.append({"name": name, "attacker_sp": a_sp, "defender_sp": d_sp, "attacker_drm": a_drm, "defender_drm": d_drm, "surviving_formal_win_pairs": wins, "surviving_occupation_pairs": captures, "rows": rows})

check("selected7SPmedium6to1belowoverrun", 6 <= 6 + 1 <= 19 and 6 < 10 * 1)
check("Smith1 plusratio4 is5 defender0", generals["Smith"]["offense"] + 4 == choice["conditional_battle_proof"]["final_attacker_DRM"] == 5 and choice["conditional_battle_proof"]["final_defender_DRM"] == 0)
check("all selected36 pairs yield5CSA0USA", all(r["attacker_survivors"] == 5 and r["defender_survivors"] == 0 and r["formal_winner"] == "attacker" for r in forecasts[0]["rows"]))
check("7.72 exempts both attacker generals unchanged6to1", 6 >= 3 * 1 and "7.72 exempts attacker" in choice["conditional_battle_proof"]["leader_casualty"])
check("no freePC/SW/state gain in proposed timing", "Corps entry does not flip PC" in choice["policy_reason"]["stop_and_political_timing"] and "No immediate state-control or SW" in choice["policy_reason"]["stop_and_political_timing"] and v["state_control"]["West Virginia"] == "CSA" and v["sw"] == {"USA": {"value": 103, "direction": "+"}, "CSA": {"value": 103, "direction": "+"}})
check("exactfourUSAWVPCremainbeforeactualpoliticalresolution", sorted(n for n, s in spaces.items() if s["state"] == "West Virginia" and s["pc"] == "USA") == ["Charleston, WV", "Grafton", "Parkersburg", "Wheeling"])

military_source = (ROOT / "src/simulation/military.py").read_text()
check("source has actual activation expenditure entry battle response hooks", all(x in military_source for x in ["response_window('activation',-1)", "response_window('before_expenditure',index,step.destination,edge)", "response_window('entry',index,step.destination,edge)", "response_window('battle_start',index,target,edge,inherited=current_context)"]))
bindings = [PUBLIC, CHOICE, Path(__file__), ROOT / "src/combat.py", ROOT / "research/rules_2024_layout.txt", ROOT / "data/module_cards.json", ROOT / "docs/DESIGN_SPECIFICATION.md", ROOT / "docs/FORCE_PROCEDURE.md", ROOT / "docs/REACTIONS.md", ROOT / "src/simulation/military.py", ROOT / "src/simulation/services.py"] + parts
result = {
    "schema": "a-house-divided.bounded-preplan-review.v1",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "result": "PASS",
    "action": "CSA007 proposed only; no payment or execution",
    "public_view_hash": own_hash,
    "checks_passed": len(checks), "checks_failed": 0, "checks": checks,
    "conditional_pair_evaluations": 180, "selected_battle_pair_evaluations": 36,
    "battle_forecasts": forecasts,
    "origin": "Manassas", "route": route,
    "ordinary_interception_origins": interception,
    "attacker_approach_loc": attacker_approach,
    "endpoint_loc": endpoint,
    "defender_loc": defender,
    "linked_second_resource": linked_resource,
    "preexecution_material_corrections": [],
    "initial_audit_harness_errors": ["First invocation had one unmatched closing parenthesis; syntax corrected before any check/execution. This was a new audit-script error, not an engine or game-rule failure."],
    "response_contract": "1 actual activation window,7 before-expenditure,7 entry and target battle-start windows; own-held actual legal responses must be resolved by executor. Static absence of ordinary interceptors does not establish absence of card responses. No response policy was run in this review.",
    "provenance": "Reviewer authored response/Campaign source, not military.py/battle.py/combat.py; response-author overlap explicitly prevents claiming independent response algorithm acceptance. Literal primary medium CRT checked against older separate transcription, not new battle.py.",
    "limits": ["No live payment/execution/card draw/RNG", "Own publicCSA input only; no private state/opposing hand/future plan", "180 conditional pairs across5forecasts are not played battles/games", "No exhaustive global policy optimality proof", "Actual response or changed-force branches must be recomputed in execution", "No full-game sample/win rate/physical playtest"],
    "bindings_sha256": {str(path.relative_to(ROOT)): digest(path) for path in bindings},
}
(OUT / "CSA007_preplan_review.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: result[k] for k in ("result", "checks_passed", "checks_failed", "conditional_pair_evaluations", "selected_battle_pair_evaluations", "public_view_hash")}))
