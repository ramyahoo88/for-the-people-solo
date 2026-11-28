"""Bounded public-only paper/graph audit; never imports or executes game code."""
from collections import defaultdict, deque
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = "evidence/pass13/operator_pilot/public_USA_current.json"
CHOICE = "evidence/pass13/operator_pilot/FALL_B_USA.json"
STATIC = [
    "data/module_spaces.json", "data/rules_profile.json",
    "data/simulation/map_east.json", "data/simulation/map_center.json",
    "data/simulation/map_west.json", "research/rules_2024_layout.txt",
    "research/rules_2024.pdf", "docs/DESIGN_SPECIFICATION.md",
    "docs/FORCE_PROCEDURE.md", "src/simulation/reinforcements.py",
    "src/simulation/graph.py", "src/simulation/supply.py",
    "src/simulation/state.py",
]


def read_json(name):
    return json.loads((ROOT / name).read_text())


envelope = read_json(PUBLIC)
view = envelope["view"]
plan = read_json(CHOICE)
public_hash = sha256(json.dumps(view, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
assert public_hash == envelope["public_view_hash"] == plan["public_view_hash"]
assert view["scenario"] == "1861" and view["turn"] == 3
assert view["phase"] == plan["phase"] == "reinforcement_B_USA"
assert view["own_hand"] == [] and view["opponent_card_count"] == 0
assert not view["resolving_cards"] and not view["game_over"]
assert view["objectives"]["USA"] == {"target": None, "plays_remaining": 0}
assert view["face_up_dispatch"]["theatres"] == ["CENTER", "WEST", "EAST"]
assert view["face_up_dispatch"]["tie_direction"] == "descending"

spaces = view["spaces"]
nodes = {}
edges = {}
adj = defaultdict(list)


def control(name):
    square = spaces[name]
    return square["pc"] if square["pc"] is not None else square["home_side"]


def friendly_clear(name):
    square = spaces[name]
    return (control(name) == "USA" and square["infantry"]["CSA"] == 0
            and square["fort"] != "CSA"
            and not any(view["cavalry"][c]["side"] == "CSA" for c in square["cavalry"]))


def permitted_rail(edge):
    restrictions = edge.get("restrictions", {})
    first = edge.get("mode_available_from_turn", {}).get("rail", edge.get("available_from_turn"))
    if not (edge.get("reviewed") is True and "rail" in edge["modes"]
            and type(first) is int and first <= view["turn"]):
        return False
    if restrictions.get("side") not in (None, "USA"):
        return False
    if restrictions.get("sides") is not None and "USA" not in restrictions["sides"]:
        return False
    if any(restrictions.get(k) is False for k in ("strategic_movement", "LOC", "loc")):
        return False
    if edge.get("ordinary_strategy_movement") is False:
        if not (restrictions.get("strategic_movement") is True and restrictions.get("loc") is True):
            return False
    # Under 6.24 Union river crossing needs no Union naval-control oracle.
    # All admitted endpoints are friendly, with no enemy SP or fort.
    return all(type(edge.get("blue_bar_at_endpoints", {}).get(n)) is bool
               and friendly_clear(n) for n in (edge["a"], edge["b"]))


for region in ("east", "center", "west"):
    partition = read_json(f"data/simulation/map_{region}.json")
    for node in partition["nodes"]:
        nodes.setdefault(node["name"], node)
    for index, edge in enumerate(partition["edges"]):
        edge_id = f"{region}:{index:04}"
        edges[edge_id] = edge
        if permitted_rail(edge):
            for a, b in ((edge["a"], edge["b"]), (edge["b"], edge["a"])):
                adj[a].append((b, edge_id))


def shortest(origin, targets, descending=False):
    todo = deque([(origin, [origin], [])])
    seen = {origin}
    while todo:
        name, path, links = todo.popleft()
        if name in targets:
            return {"spaces": path, "edge_ids": links, "edges": len(links)}
        for neighbor, edge_id in sorted(adj[name], reverse=descending):
            if neighbor not in seen:
                seen.add(neighbor)
                todo.append((neighbor, path + [neighbor], links + [edge_id]))
    raise AssertionError(f"No witnessed friendly rail path from {origin}")


north = {n for n, node in nodes.items()
         if friendly_clear(n) and (node["properties"].get("north_exit_rail") is True
                                 or node["properties"].get("north_edge_rail_exit") is True)}
expected = [("Urbana", 3), ("Zanesville", 2), ("Pittsburgh", 2), ("Columbus, OH", 1),
            ("Springfield, IL", 1), ("Indianapolis", 1), ("Philadelphia", 1)]
transfers = plan["phase_choices"]["strategic"]
assert [(t["origin"], t["infantry"]) for t in transfers] == expected
assert all(set(t) == {"origin", "destination", "infantry", "mode"}
           and t["destination"] == "Washington, DC" and t["mode"] == "ordinary" for t in transfers)
assert sum(t["infantry"] for t in transfers) == 11 <= 15
assert sum(s["infantry"]["USA"] for s in spaces.values()) == 28
destination = spaces["Washington, DC"]
assert destination["infantry"]["USA"] == 4 and destination["cavalry"] == []
assert destination["army"] == "Army of the Potomac" and len(destination["generals"]) == 5
assert view["armies"][destination["army"]]["side"] == "USA"
assert view["capitals"]["USA"] == "Washington, DC"
route_records = {r["origin"]: r for r in plan["source_checks"]["routes"]}
result = []
remaining = 11
amount_at_destination = 4
for transfer in transfers:
    origin, amount = transfer["origin"], transfer["infantry"]
    square = spaces[origin]
    assert square["infantry"]["USA"] == amount and not square["generals"]
    assert square["army"] is None and not square["cavalry"]
    assert origin != view["capitals"]["USA"]
    witness = route_records[origin]
    assert witness["spaces"][0] == origin and witness["spaces"][-1] == "Washington, DC"
    assert len(witness["spaces"]) == len(witness["edge_ids"]) + 1
    for a, b, edge_id in zip(witness["spaces"], witness["spaces"][1:], witness["edge_ids"]):
        edge = edges[edge_id]
        assert {a, b} == {edge["a"], edge["b"]} and permitted_rail(edge)
    independent = shortest(origin, {"Washington, DC"})
    descending = shortest(origin, {"Washington, DC"}, descending=True)
    assert len(witness["edge_ids"]) == independent["edges"]
    remaining -= amount
    amount_at_destination += amount
    assert amount_at_destination <= 15 and 5 <= amount_at_destination + 3
    result.append({"origin": origin, "infantry": amount, "source_after": 0,
                   "source_pc": square["pc"], "source_home_side": square["home_side"],
                   "remaining_deficit": remaining, "destination_after": amount_at_destination,
                   "recorded_route": witness, "shortest_edges": independent["edges"],
                   "descending_shortest_witness": descending,
                   "source_positive_north_rail_LOC": shortest(origin, north)})
assert remaining == 0 and amount_at_destination == 15
crossed_edges = sorted({e for r in result for e in r["recorded_route"]["edge_ids"]
                        if any(edges[e]["blue_bar_at_endpoints"].values())})
assert crossed_edges == ["center:0117"]
assert edges["east:0139"]["ordinary_strategy_movement"] is False
assert edges["east:0139"]["restrictions"]["strategic_movement"] is True
preserved = {n: spaces[n]["infantry"]["USA"] for n in (
    "Frederick", "Wheeling", "Parkersburg", "Winchester, VA", "Grafton",
    "Fort Monroe", "Forts St. Philip/Jackson")}
assert sum(preserved.values()) == 13
output = {
    "status": "PUBLIC_PAPER_GRAPH_CHECKS_PASS",
    "public_view_hash": public_hash,
    "input_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest()
                     for name in [PUBLIC, CHOICE] + STATIC},
    "bound_phase": {"turn": 3, "phase": view["phase"], "own_hand_count": 0,
                    "opponent_hand_count": 0},
    "transfers": result,
    "destination_positive_north_rail_LOC": shortest("Washington, DC", north),
    "blue_bar_edges_on_recorded_routes": crossed_edges,
    "B_and_O_edge": "east:0139",
    "projected_arithmetic": {"USA_infantry_before": 28, "USA_infantry_after": 28,
                             "Washington_before": 4, "Washington_after": 15,
                             "capacity_used": 11, "capacity_limit": 15, "unused_expires": 4,
                             "preserved_infantry": preserved, "general_moves": 0,
                             "cavalry_moves": 0, "new_infantry": 0, "card_draws": 0},
    "limits": ["No game-runtime import, execution, RNG, live-state mutation, or full test suite.",
               "Public JSON is the sole position input; only listed static sources were read.",
               "Projection is paper arithmetic, not an observed reinforcement receipt.",
               "Private used-token ledger is not exposed by public view; executor must enforce its once-only guard.",
               "Shortest claim is within supplied reviewed 2014 module graph at turn 3, not full physical-2024 map parity.",
               "No claim of global optimality, campaign strength, or prior test independence."],
}
target = ROOT / "evidence/pass22/union_strategic_audit.json"
target.write_text(json.dumps(output, indent=2) + "\n")
print(json.dumps({"status": output["status"], "public_view_hash": public_hash,
                  "choice_sha256": output["input_sha256"][CHOICE],
                  "route_lengths": [r["shortest_edges"] for r in result],
                  "capacity_used": 11, "Washington_after": 15,
                  "destination_LOC": output["destination_positive_north_rail_LOC"],
                  "route_tie_origins": [r["origin"] for r in result
                      if r["recorded_route"]["spaces"] != r["descending_shortest_witness"]["spaces"]]}))
