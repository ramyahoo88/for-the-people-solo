"""Audit accepted record39 only; no game imports, execution or random calls."""
from collections import defaultdict, deque
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "evidence/pass13/operator_pilot/"


def read(name):
    return json.loads((ROOT / name).read_text())


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


before_path = BASE + "private_after_038.json"
after_path = BASE + "private_after_039.json"
before, after = read(before_path), read(after_path)
journal_path = BASE + "journal.json"
# Inspect only record39; never use earlier/later actor choices as audit input.
record = next(r for r in read(journal_path)["records"] if r["index"] == 39)
preplan = read("evidence/pass22/union_strategic_audit.json")
frozen_public_path = "evidence/pass22/public_USA_before039.json"
frozen_public = read(frozen_public_path)
assert digest(frozen_public["view"]) == frozen_public["public_view_hash"] == preplan["public_view_hash"]
assert sha256((ROOT / frozen_public_path).read_bytes()).hexdigest() == preplan["input_sha256"][BASE + "public_USA_current.json"]
for name, row in frozen_public["view"]["spaces"].items():
    assert row["unrevealed_general_count"] == 0
    assert {k: v for k, v in row.items() if k != "unrevealed_general_count"} == before["spaces"][name]
choice_path = BASE + "FALL_B_USA.json"
choice = read(choice_path)
assert record["command"] == "phase" and record["choice_file"] == "FALL_B_USA.json"
assert record["choice"] == choice
assert sha256((ROOT / choice_path).read_bytes()).hexdigest() == preplan["input_sha256"][choice_path]
assert record["choice"]["public_view_hash"] == preplan["public_view_hash"]
assert digest(before) == record["before_state"] and digest(after) == record["after_state"]
assert before["turn"] == after["turn"] == 3
assert before["phase"] == "reinforcement_B_USA" and after["phase"] == "reinforcement_B_CSA"
changed_keys = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
assert changed_keys == ["logs", "phase", "spaces", "used_strategic_infantry"]
# All private randomness and deck content are compared opaquely; no values are emitted.
opaque_equal = {key: before[key] == after[key] for key in
                ("deck", "general_rng_state", "dice_rng_state", "dispatch_state")}
assert all(opaque_equal.values())
assert before["deck"]["hands"] == after["deck"]["hands"] == {"USA": [], "CSA": []}
assert before["used_strategic_infantry"] == {"USA": [], "CSA": []}

receipt = record["receipt"]
assert receipt["implemented"] is True and receipt["action_id"] == "reinforcement-B-USA"
details = receipt["details"]
assert (details["used"], details["limit"], details["before_infantry"], details["after_infantry"]) == (11, 15, 28, 28)
proposed = choice["phase_choices"]["strategic"]
actual = details["transfers"]
assert [{key: row[key] for key in ("origin", "destination", "infantry", "mode")}
        for row in actual] == proposed
expected_spaces = deepcopy(before["spaces"])
tokens = []
source_rows = []
for index, transfer in enumerate(actual):
    origin, amount = transfer["origin"], transfer["infantry"]
    source = before["spaces"][origin]
    assert source["infantry"]["USA"] == amount
    assert source["generals"] == source["cavalry"] == [] and source["army"] is None
    assert source["pc"] is None and source["home_side"] == "USA"
    expected_tokens = [f"turn3:USA:{index}:{i}:{origin}" for i in range(amount)]
    assert transfer["infantry_tokens"] == expected_tokens
    tokens.extend(expected_tokens)
    expected_spaces[origin]["infantry"]["USA"] -= amount
    expected_spaces["Washington, DC"]["infantry"]["USA"] += amount
    source_rows.append({"origin": origin, "before": amount, "moved": amount, "after": 0})
assert expected_spaces == after["spaces"]
assert len(tokens) == len(set(tokens)) == 11
assert after["used_strategic_infantry"] == {"USA": tokens, "CSA": []}
for side in ("USA", "CSA"):
    assert sum(s["infantry"][side] for s in before["spaces"].values()) == sum(
        s["infantry"][side] for s in after["spaces"].values())
washington = after["spaces"]["Washington, DC"]
assert washington["infantry"]["USA"] == 15 and washington["cavalry"] == []
assert washington["army"] == "Army of the Potomac" and len(washington["generals"]) == 5
assert 5 <= washington["infantry"]["USA"] + 3
assert len(after["logs"]) == len(before["logs"]) + 1
assert after["logs"][:-1] == before["logs"]
entry = after["logs"][-1]
assert entry["kind"] == "phase_complete" and entry["phase"] == "reinforcement_B_USA"
assert entry["effect_details"] == details and entry["rule_sections"] == receipt["rule_sections"]

edges, nodes = {}, {}
adj = defaultdict(list)


def safe(name):
    s = before["spaces"][name]
    control = s["pc"] if s["pc"] is not None else s["home_side"]
    return (control == "USA" and s["infantry"]["CSA"] == 0 and s["fort"] != "CSA"
            and not any(before["cavalry"][c]["side"] == "CSA" for c in s["cavalry"]))


def permitted(edge):
    rules = edge.get("restrictions", {})
    first = edge.get("mode_available_from_turn", {}).get("rail", edge.get("available_from_turn"))
    return (edge.get("reviewed") is True and "rail" in edge["modes"]
            and type(first) is int and first <= 3
            and rules.get("side") in (None, "USA")
            and (rules.get("sides") is None or "USA" in rules["sides"])
            and not any(rules.get(k) is False for k in ("strategic_movement", "LOC", "loc"))
            and (edge.get("ordinary_strategy_movement") is not False
                 or rules.get("strategic_movement") is True and rules.get("loc") is True)
            and all(type(edge.get("blue_bar_at_endpoints", {}).get(n)) is bool and safe(n)
                    for n in (edge["a"], edge["b"])))


for region in ("east", "center", "west"):
    partition = read(f"data/simulation/map_{region}.json")
    nodes.update({n["name"]: n for n in partition["nodes"]})
    for index, edge in enumerate(partition["edges"]):
        edge_id = f"{region}:{index:04}"
        edges[edge_id] = edge
        if permitted(edge):
            for a, b in ((edge["a"], edge["b"]), (edge["b"], edge["a"])):
                adj[a].append((b, edge_id))


def shortest(origin, targets):
    queue = deque([(origin, [origin], [])])
    seen = {origin}
    while queue:
        name, path, links = queue.popleft()
        if name in targets:
            return {"path": path, "edge_ids": links}
        for neighbor, edge_id in sorted(adj[name]):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, path + [neighbor], links + [edge_id]))
    raise AssertionError("No positive friendly rail witness")


north = {n for n, node in nodes.items() if safe(n) and
         (node["properties"].get("north_exit_rail") is True
          or node["properties"].get("north_edge_rail_exit") is True)}
routes = []
crossed_edges = set()
for row in actual:
    route = row["route"]
    assert route["status"] == "allowed" and route["path"][0] == row["origin"]
    assert route["path"][-1] == row["destination"] == "Washington, DC"
    assert len(route["path"]) == len(route["edge_ids"]) + 1
    for a, b, edge_id in zip(route["path"], route["path"][1:], route["edge_ids"]):
        edge = edges[edge_id]
        assert {a, b} == {edge["a"], edge["b"]} and permitted(edge)
        if any(edge["blue_bar_at_endpoints"].values()):
            crossed_edges.add(edge_id)
    assert len(route["edge_ids"]) == len(shortest(row["origin"], {"Washington, DC"})["edge_ids"])
    routes.append({"origin": row["origin"], "infantry": row["infantry"], "route": route,
                   "source_positive_north_rail_LOC": shortest(row["origin"], north)})
assert crossed_edges == {"center:0117"}
assert edges["east:0139"]["ordinary_strategy_movement"] is False
assert sum(r["infantry"] for r in actual if "east:0139" in r["route"]["edge_ids"]) == 8
assert actual[-1]["route"]["path"] == ["Philadelphia", "Wilmington, DE", "Baltimore", "Washington, DC"]
assert choice["source_checks"]["routes"][-1]["spaces"] == ["Philadelphia", "York", "Baltimore", "Washington, DC"]
source_matches = {name: sha256((ROOT / name).read_bytes()).hexdigest() == expected
                  for name, expected in record["source_hashes"].items()}
assert all(source_matches.values())
output = {
    "status": "ACCEPTED_RECORD39_TARGETED_AUDIT_PASS", "record_index": 39,
    "before_canonical_hash": digest(before), "after_canonical_hash": digest(after),
    "record39_canonical_hash": digest(record),
    "preplan_public_hash": preplan["public_view_hash"],
    "preplan_public_byte_hash": preplan["input_sha256"][BASE + "public_USA_current.json"],
    "choice_byte_hash": sha256((ROOT / choice_path).read_bytes()).hexdigest(),
    "actual_input_byte_hashes": {name: sha256((ROOT / name).read_bytes()).hexdigest()
                                 for name in (before_path, after_path, journal_path, frozen_public_path)},
    "source_hashes_bound_to_record39": record["source_hashes"],
    "all_record39_source_hashes_match": all(source_matches.values()),
    "changed_top_level_keys": changed_keys, "opaque_unchanged_fields": opaque_equal,
    "source_deltas": source_rows, "Washington_infantry": {"before": 4, "after": 15},
    "USA_infantry_total": {"before": 28, "after": 28},
    "used_tokens": {"before_count": 0, "after_count": 11, "unique_count": 11,
                    "CSA_before_count": 0, "CSA_after_count": 0},
    "capacity": {"used": 11, "limit": 15, "unused": 4},
    "actual_routes": routes, "blue_bar_edges": sorted(crossed_edges),
    "destination_positive_north_rail_LOC": shortest("Washington, DC", north),
    "phase_transition": [before["phase"], after["phase"]],
    "unchanged": {"generals": True, "cavalry": True, "armies": True, "PC_forts_resources": True,
                  "SW": True, "all_cards_and_deck": True, "all_RNG": True,
                  "turn_and_round_counters": True, "all_other_top_level_state": True},
    "boundary": "Only immutable038/039, journal record39, frozen preplan evidence/choice and static sources; opaque private deck/RNG equality without values; no live game execution or broad rerun.",
}
target = ROOT / "evidence/pass22/union_strategic_actual_audit.json"
target.write_text(json.dumps(output, indent=2) + "\n")
print(json.dumps({"status": output["status"], "before": digest(before), "after": digest(after),
                  "source_hashes_match": True, "USA_infantry": [28, 28],
                  "Washington": [4, 15], "unique_used_tokens": 11,
                  "changed_top_level_keys": changed_keys, "opaque_RNG_deck_unchanged": True}))
