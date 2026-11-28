"""Own-public-only CSA010 Campaign precheck; no game imports or execution."""
from collections import defaultdict, deque
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ["evidence/pass22/public_CSA_before046.json",
          "evidence/pass13/operator_pilot/CSA_010.json",
          "evidence/pass13/operator_pilot/campaign_046/public_request_01.json",
          "evidence/pass13/operator_pilot/campaign_046/decision_01.json"]
SECOND_INPUTS = ["evidence/pass13/operator_pilot/campaign_046/public_request_02.json",
                 "evidence/pass13/operator_pilot/campaign_046/decision_02.json"]
STATIC = ["data/module_spaces.json", "data/module_cards.json", "data/rules_profile.json",
          "data/simulation/map_east.json", "data/simulation/map_center.json", "data/simulation/map_west.json",
          "research/rules_2024_layout.txt", "research/rules_2024.pdf", "docs/FORCE_PROCEDURE.md",
          "docs/DESIGN_SPECIFICATION.md", "src/simulation/campaign.py", "src/simulation/campaign_live.py",
          "src/simulation/military.py", "src/simulation/responses.py", "src/simulation/turns.py"]


def read(name):
    return json.loads((ROOT / name).read_text())


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


original, shell, request, decision = map(read, INPUTS)
view, ledger = request["view"], request["ledger"]
assert digest(original["view"]) == original["public_view_hash"] == shell["public_view_hash"]
assert digest(view) == request["public_view_hash"] == decision["public_view_hash"]
assert digest(ledger) == request["ledger_hash"] == decision["ledger_hash"]
assert original["view"]["spaces"] == view["spaces"]
assert 99 in original["view"]["own_hand"] and 99 not in view["own_hand"]
assert view["resolving_cards"] == [{"card": 99, "side": "CSA", "use": "EC", "kind": "normal"}]
assert (shell["kind"], shell["side"], shell["card_number"], shell["use"], shell["payload"]) == ("campaign", "CSA", 99, "EC", {})
assert (ledger["side"], ledger["card_number"], ledger["maximum"], ledger["slots_used"]) == ("CSA", 99, 2, 0)
assert ledger["used_components"] == ledger["activations"] == ledger["losses"] == []
assert view["turn"] == 3 and view["phase"] == "strategy" and view["current_side"] == "CSA"
spaces, nodes, edges, adjacency = view["spaces"], {}, {}, defaultdict(list)


def friendly(name):
    square = spaces[name]
    return ((square["pc"] if square["pc"] is not None else square["home_side"]) == "CSA"
            and square["infantry"]["USA"] == 0 and square["fort"] != "USA"
            and not any(view["cavalry"][c]["side"] == "USA" for c in square["cavalry"]))


for region in ("east", "center", "west"):
    part = read(f"data/simulation/map_{region}.json")
    nodes.update({n["name"]: n for n in part["nodes"]})
    for index, edge in enumerate(part["edges"]):
        edge_id = f"{region}:{index:04}"
        edges[edge_id] = edge
        if not edge.get("reviewed") or edge.get("ordinary_strategy_movement") is False:
            continue
        if not {"rail", "road"}.intersection(edge["modes"]) or edge.get("restrictions"):
            continue
        if not all(friendly(n) and edge.get("blue_bar_at_endpoints", {}).get(n) is False
                   for n in (edge["a"], edge["b"])):
            continue
        if not any(type(edge.get("mode_available_from_turn", {}).get(mode, edge.get("available_from_turn"))) is int
                   and edge.get("mode_available_from_turn", {}).get(mode, edge.get("available_from_turn")) <= 3
                   for mode in ("rail", "road") if mode in edge["modes"]):
            continue
        for a, b in ((edge["a"], edge["b"]), (edge["b"], edge["a"])):
            adjacency[a].append((b, edge_id))


def path(origin, targets):
    queue = deque([(origin, [origin], [])])
    seen = {origin}
    while queue:
        name, route, links = queue.popleft()
        if name in targets:
            return {"path": route, "edge_ids": links}
        for neighbor, edge_id in sorted(adjacency[name]):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, route + [neighbor], links + [edge_id]))
    raise AssertionError("Positive ordinary friendly route absent")


def inspect_route(origin, steps):
    name, route = origin, [origin]
    for step in steps:
        assert set(step) == {"action", "destination", "edge_id", "mode"} and step["action"] == "move"
        edge = edges[step["edge_id"]]
        assert {name, step["destination"]} == {edge["a"], edge["b"]}
        assert edge.get("reviewed") and edge.get("ordinary_strategy_movement") is not False
        assert step["mode"] in edge["modes"] and not edge.get("restrictions")
        assert edge.get("mode_available_from_turn", {}).get(step["mode"], edge.get("available_from_turn")) <= 3
        assert all(friendly(n) and edge["blue_bar_at_endpoints"][n] is False for n in (name, step["destination"]))
        name = step["destination"]
        route.append(name)
    all_rail = all(s["mode"] == "rail" for s in steps)
    allowance = 8 + (2 if all_rail else 0)
    assert len(steps) <= allowance
    return {"path": route, "steps": steps, "movement_cost": len(steps),
            "all_rail_bonus": all_rail, "movement_allowance": allowance}


d = decision["decision"]
assert (d["kind"], d["commander"], d["origin"], d["infantry"], d["cavalry"], d["companions"]) == (
    "CORPS", "Van Dorn", "Richmond", 5, ["Stuart"], [])
assert view["generals"]["Van Dorn"]["space"] == view["generals"]["Stuart"]["space"] == "Richmond"
assert view["cavalry"]["Stuart"]["sp"] == 1 and spaces["Richmond"]["infantry"]["CSA"] == 7
assert 5 + 1 == 6 and spaces["Richmond"]["generals"] == ["Stuart", "Van Dorn", "Pemberton"]
assert spaces["Richmond"]["fort"] == "CSA" and spaces["Richmond"]["army"] is None
assert [spaces["Manassas"]["infantry"]["CSA"], len(spaces["Manassas"]["generals"])] == [2, 2]
first = inspect_route("Richmond", d["steps"])
assert first["path"] == ["Richmond", "Hanover", "Fredericksburg", "Manassas"]
assert len(path("Richmond", {"Manassas"})["edge_ids"]) == first["movement_cost"] == 3
selected_tokens = sorted(t for t, location in ledger["infantry_positions"].items() if location == "Richmond")[:5]
assert len(selected_tokens) == 5 and not set(selected_tokens).intersection(ledger["used_components"])
slot1_components = selected_tokens + ["general:Van Dorn", "general:Stuart", "cavalry:Stuart"]
enemy_adjacency = []
for destination in first["path"][1:]:
    for edge_id, edge in edges.items():
        if destination not in (edge["a"], edge["b"]) or not {"road", "rail"}.intersection(edge["modes"]):
            continue
        origin = edge["b"] if edge["a"] == destination else edge["a"]
        square = spaces[origin]
        if square["infantry"]["USA"] == 0 and not any(view["cavalry"][c]["side"] == "USA" for c in square["cavalry"]):
            continue
        assert spaces[destination]["infantry"]["CSA"] > 0 or not square["generals"]
        enemy_adjacency.append({"origin": origin, "destination": destination, "edge_id": edge_id,
                                "reason": "Destination already CSA occupied" if spaces[destination]["infantry"]["CSA"] > 0
                                          else "No general with force"})
resources = {name for name, square in spaces.items()
             if friendly(name) and square["resource_value"] and not square["resource_destroyed"]}
paired_richmond = path("Richmond", resources - {"Richmond"})
end_LOC = path("Manassas", {"Richmond"})
second_steps = [{"action": "move", "destination": n, "edge_id": e, "mode": mode} for n, e, mode in [
    ("Lewisburg", "east:0103", "road"), ("Wytheville", "east:0104", "road"),
    ("Lynchburg", "east:0027", "rail"), ("Appomattox Court House", "east:0030", "rail"),
    ("Burkeville", "east:0031", "rail"), ("Amelia C.H.", "east:0032", "rail"), ("Richmond", "east:0035", "rail")]]
second = inspect_route("Charleston, WV", second_steps)
assert second["movement_cost"] == 7 and not second["all_rail_bonus"]
assert view["generals"]["Smith"]["political"] >= view["generals"]["Beauregard"]["political"]
assert spaces["Charleston, WV"]["infantry"]["CSA"] == 4
assert set(spaces["Charleston, WV"]["generals"]) == {"Smith", "Beauregard"}
second_request, second_decision = map(read, SECOND_INPUTS)
view2, ledger2, d2 = second_request["view"], second_request["ledger"], second_decision["decision"]
assert digest(view2) == second_request["public_view_hash"] == second_decision["public_view_hash"]
assert digest(ledger2) == second_request["ledger_hash"] == second_decision["ledger_hash"]
assert view2["spaces"] == spaces
assert view2["own_hand"] == view["own_hand"] and view2["resolving_cards"] == view["resolving_cards"]
assert ledger2["slots_used"] == 1 and ledger2["maximum"] == 2
assert set(ledger2["used_components"]) == set(slot1_components)
assert ledger2["infantry_positions"] == ledger["infantry_positions"] and ledger2["losses"] == []
assert len(ledger2["activations"]) == 1 and ledger2["activations"][0]["cancelled"] is True
assert ledger2["activations"][0]["receipt"] == "land-corps-Richmond-Richmond"
assert (d2["kind"], d2["commander"], d2["origin"], d2["infantry"], d2["cavalry"], d2["companions"]) == (
    "CORPS", "Smith", "Charleston, WV", 4, [], ["Beauregard"])
assert d2["steps"] == second_steps
slot2_tokens = sorted(t for t, location in ledger2["infantry_positions"].items() if location == "Charleston, WV")
assert len(slot2_tokens) == 4
slot2_components = slot2_tokens + ["general:Smith", "general:Beauregard"]
assert not set(slot2_components).intersection(ledger2["used_components"])
assert not set(slot2_components).intersection(slot1_components)
assert 5 <= (7 + 4 + 1) + 1
output = {"status": "CSA010_BOTH_PUBLIC_DECISIONS_PRECHECK_PASS_SLOT1_CANCELLED_IN_WORK",
          "input_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in INPUTS + SECOND_INPUTS + STATIC},
          "outer_public_hash": original["public_view_hash"], "slot1_public_hash": request["public_view_hash"],
          "slot1_ledger_hash": request["ledger_hash"], "slot1_route": first,
          "slot1_components": slot1_components, "slot1_enemy_adjacency": enemy_adjacency,
          "source_Richmond_expected_after": {"infantry": 2, "generals": ["Pemberton"], "fort": "CSA"},
          "Manassas_expected_after": {"infantry": 7, "cavalry_SP": 1, "total_SP": 8, "generals": 4},
          "ordinary_gate_ratio": {"attacker_SP": 15, "defender_SP": 8, "at_least_2_to_1": False},
          "endpoint_LOC_to_Richmond": end_LOC, "Richmond_paired_resource_LOC": paired_richmond,
          "slot1_result_observed_only_in_fresh_own_public_request": {"cancelled": True,
              "Richmond_infantry": 7, "Manassas_infantry": 2, "lost_infantry": 0},
          "slot2_public_hash": second_request["public_view_hash"], "slot2_ledger_hash": second_request["ledger_hash"],
          "slot2_actual_selected_route": second, "slot2_components": slot2_components,
          "slot2_expected_if_completed": {"infantry_moved": 4, "commander": "Smith", "companion": "Beauregard",
              "Richmond": {"infantry": 11, "cavalry_SP": 1, "total_SP": 12, "generals": 5},
              "Charleston_WV": {"infantry": 0, "generals": 0, "PC": "CSA"}},
          "boundary": "Own-public snapshots/fresh ledgers, exact own decisions and static sources only; first cancelled result visible in request02; no durable046 acceptance or live execution/response/hidden hand/RNG asserted."}
(ROOT / "evidence/pass22/CSA010_precheck.json").write_text(json.dumps(output, indent=2) + "\n")
print(json.dumps({"status": output["status"], "slot1_cancelled_in_fresh_request": True,
                  "slot1_planned_cost_allowance": [3, 8], "Manassas_actual_before_slot2": 2,
                  "slot2_movement_allowance": [7, 8], "Richmond_if_slot2_completed": [11, 1]}))
