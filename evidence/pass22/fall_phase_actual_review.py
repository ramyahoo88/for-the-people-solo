"""Bounded read-only accounting of notified actual Fall records40 through45.

No game/phase/action executor is called. Actual private snapshots are used for
canonical hash and opaque equality checks. Supply/rail queries receive only a
physical-board facade with no deck, hands, random state, plans or general pools.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.state import SpaceState
from src.simulation.supply import SupplyResolver


PILOT = ROOT / "evidence/pass13/operator_pilot"
OUT = ROOT / "evidence/pass22/fall_phase_actual_review.json"


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def physical(raw):
    board = SimpleNamespace(
        spaces={n: SpaceState(**deepcopy(s)) for n, s in raw["spaces"].items()},
        turn=raw["turn"], cavalry=deepcopy(raw["cavalry"]),
        destroyed_resources=list(raw["destroyed_resources"]),
        event_flags=deepcopy(raw["event_flags"]),
    )
    board.control_of = lambda n: board.spaces[n].control
    return board


def check(checks, name, predicate):
    assert predicate, name
    checks.append({"name": name, "status": "confirmed"})


def assert_logs(before, after, row, phase, *, extra_prefix=()):
    assert after["logs"][:-1] == before["logs"] + list(extra_prefix)
    log = after["logs"][-1]
    assert log["kind"] == "phase_complete" and log["turn"] == 3 and log["phase"] == phase
    assert log["rule_sections"] == row["receipt"]["rule_sections"]
    assert log["effect_details"] == row["receipt"]["details"]


def main():
    journal = json.loads((PILOT / "journal.json").read_text())
    rows = {i: next(r for r in journal["records"] if r["index"] == i) for i in (40, 41, 42, 43, 44, 45)}
    snapshots = {i: json.loads((PILOT / f"private_after_{i:03}.json").read_text()) for i in (39, 40, 41, 42, 43, 44, 45)}
    graph = MapGraph.load()
    checks40, checks41 = [], []
    pre, post, row = snapshots[39], snapshots[40], rows[40]
    check(checks40, "Immutable039/040 canonical digests equal journal40 before/after", canonical(pre) == row["before_state"] and canonical(post) == row["after_state"])
    check(checks40, "Actual turn3 CSA StepB advances only to Union StepC", pre["turn"] == post["turn"] == 3 and pre["phase"] == "reinforcement_B_CSA" and post["phase"] == "reinforcement_C_USA")
    requested = row["choice"]["phase_choices"]["strategic"]
    expected_requested = [
        {"origin": "Mobile", "destination": "Richmond", "infantry": 2, "mode": "ordinary"},
        {"origin": "New Orleans", "destination": "Richmond", "infantry": 2, "mode": "ordinary"},
        {"origin": "Charleston, SC", "destination": "Richmond", "infantry": 1, "mode": "ordinary"},
        {"origin": "Morehead City", "destination": "Richmond", "infantry": 1, "mode": "ordinary"},
        {"origin": "Chattanooga", "destination": "Manassas", "infantry": 1, "mode": "ordinary"},
    ]
    check(checks40, "Accepted payload is the five notified existing-infantry transfers", requested == expected_requested)
    receipt = row["receipt"]
    recorded = receipt["details"]["transfers"]
    check(checks40, "Receipt endpoints/amounts/modes equal accepted choice", [{k: t[k] for k in ("origin", "destination", "infantry", "mode")} for t in recorded] == requested)
    total = sum(t["infantry"] for t in requested)
    check(checks40, "Exactly seven existing CSA infantry use the ordinary seven-SP limit", total == receipt["details"]["used"] == receipt["details"]["limit"] == 7)
    board = physical(pre)
    initial_physical = canonical({"spaces": {n: asdict(s) for n, s in board.spaces.items()}, "cavalry": board.cavalry})
    naval = NavalResolver(board, graph)
    resolver = SupplyResolver(board, graph, naval, event117_active=board.event_flags.get("st_marks_blockade_runner", False))
    route_proofs, source_proofs = [], {}
    edge_by_id = {e["source_record_id"]: e for e in graph.edges}
    for transfer in recorded:
        origin, destination, amount = transfer["origin"], transfer["destination"], transfer["infantry"]
        source = board.spaces[origin]
        check(checks40, f"{origin}: original infantry sufficient with no general/cavalry/Army departure floor", source.infantry["CSA"] >= amount and not source.generals and not source.cavalry and source.army is None)
        proof = resolver.loc("CSA", origin)
        check(checks40, f"{origin}: actual positive8.1/8.2 LOC", proof.status == "supplied")
        source_proofs[origin] = proof.to_dict()
        path, ids = transfer["route"]["path"], transfer["route"]["edge_ids"]
        check(checks40, f"{origin}: performed rail witness has correct endpoints/count", transfer["route"]["status"] == "allowed" and path[0] == origin and path[-1] == destination and len(ids) == len(path) - 1)
        for n in path:
            space = board.spaces[n]
            check(checks40, f"{origin} witness {n}: friendly control with no enemy SP/fort", space.control == "CSA" and space.infantry["USA"] == 0 and space.fort != "USA" and not any(board.cavalry[c]["side"] == "USA" for c in space.cavalry))
        for a, b, identifier in zip(path, path[1:], ids):
            edge = edge_by_id[identifier]
            check(checks40, f"{origin} witness edge {identifier}: reviewed current railroad and legal land crossing", {a, b} == {edge["a"], edge["b"]} and edge.get("reviewed") is True and graph.available(edge, "rail", 3) and resolver._land_allowed("CSA", a, b, edge)[0] is True)
        route_proofs.append({"origin": origin, "destination": destination, "infantry": amount,
                             "path": path, "edge_ids": ids, "rail_and_crossing_permission_confirmed": True})
    check(checks40, "Read-only route/LOC queries did not alter physical board", canonical({"spaces": {n: asdict(s) for n, s in board.spaces.items()}, "cavalry": board.cavalry}) == initial_physical)
    expected = deepcopy(pre["spaces"])
    for t in requested:
        expected[t["origin"]]["infantry"]["CSA"] -= t["infantry"]
        expected[t["destination"]]["infantry"]["CSA"] += t["infantry"]
    check(checks40, "All spaces equal the exact seven-infantry arithmetic and no other spatial changes", post["spaces"] == expected)
    tokens = [token for t in recorded for token in t["infantry_tokens"]]
    check(checks40, "Seven distinct once-only tokens; no repeated StepB or touched USA ledger", pre["used_strategic_infantry"]["CSA"] == [] and len(tokens) == len(set(tokens)) == 7 and post["used_strategic_infantry"]["CSA"] == tokens and pre["used_strategic_infantry"]["USA"] == post["used_strategic_infantry"]["USA"])
    infantry_pre = sum(s["infantry"]["CSA"] for s in pre["spaces"].values())
    infantry_post = sum(s["infantry"]["CSA"] for s in post["spaces"].values())
    check(checks40, "CSA infantry conserved at24; no new reinforcement", infantry_pre == infantry_post == receipt["details"]["before_infantry"] == receipt["details"]["after_infantry"] == 24)
    richmond_cavalry = sum(post["cavalry"][c]["sp"] for c in post["spaces"]["Richmond"]["cavalry"] if post["cavalry"][c]["side"] == "CSA")
    check(checks40, "Richmond reaches7infantry+1cavalry and Manassas2infantry", post["spaces"]["Richmond"]["infantry"]["CSA"] == 7 and richmond_cavalry == 1 and post["spaces"]["Manassas"]["infantry"]["CSA"] == 2)
    check(checks40, "Bounded public defensive arithmetic: Richmond capital8SP denies ordinary2:1 to Washington15", pre["capitals"]["CSA"] == "Richmond" and pre["spaces"]["Washington, DC"]["infantry"]["USA"] == 15 and pre["spaces"]["Washington, DC"]["army"] is not None and 15 < 2 * (7 + richmond_cavalry))
    ignored40 = {"spaces", "phase", "used_strategic_infantry", "logs"}
    unchanged40 = [k for k in pre if k not in ignored40]
    check(checks40, "All other top-level fields equal opaquely, including cards/RNG/SW/generals/resources/control", all(pre[k] == post[k] for k in unchanged40))
    assert_logs(pre, post, row, "reinforcement_B_CSA")
    check(checks40, "Only one actual phase-completion log appended with exact receipt", True)
    # Bound the tie check to the five chosen uncommitted donors. This does not
    # certify a complete candidate set or globally best defensive allocation.
    theatre = {"east": 0, "center": 1, "west": 2}
    ranked = sorted(requested, key=lambda t: (-pre["spaces"][t["origin"]]["infantry"]["CSA"], theatre[graph.nodes[t["origin"]]["partition"]], t["origin"]))
    check(checks40, "Within chosen donor class: descending surplus then East/Center/West/name ordering", [t["origin"] for t in ranked] == [t["origin"] for t in requested])
    source_hashes = {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in row["source_hashes"]}
    check(checks40, "Journal40 recorded source hashes still match files", source_hashes == row["source_hashes"])

    pre41, post41, row41 = snapshots[40], snapshots[41], rows[41]
    check(checks41, "Immutable040/041 canonical digests equal journal41 before/after", canonical(pre41) == row41["before_state"] and canonical(post41) == row41["after_state"])
    check(checks41, "Actual turn3 Union StepC advances only to Confederate StepC", pre41["turn"] == post41["turn"] == 3 and pre41["phase"] == "reinforcement_C_USA" and post41["phase"] == "reinforcement_C_CSA")
    tree = ast.parse((ROOT / "src/simulation/reinforcements.py").read_text())
    schedule = next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "GENERAL_SCHEDULE" for t in n.targets))
    scheduled_usa = schedule[3]["USA"]
    due_usa = [g for g in pre41["generals"].values() if g["side"] == "USA" and g.get("status") in {"return", "returning"} and g.get("return_turn", g.get("arrival_turn", 4)) <= 3]
    check(checks41, "Printed-core turn3 USA cohort zero; no due USA returning general", len(scheduled_usa) == len(due_usa) == 0)
    check(checks41, "Actual empty destination list and receipt zero regular/cavalry placements", row41["choice"]["phase_choices"]["generals"]["placements"] == [] and row41["receipt"]["details"]["public_placements"] == [] and row41["receipt"]["details"]["cohort_counts"] == {"regular": 0, "cavalry": 0})
    unchanged41 = [k for k in pre41 if k not in {"phase", "logs"}]
    check(checks41, "Every other top-level field unchanged opaquely, including general RNG and physical units", all(pre41[k] == post41[k] for k in unchanged41))
    source_sections = ["10.6", "Printed Game Turn Record Track", "5.54"]
    cohort41 = [{"kind": "general_cohort_configured", "side": "USA", "pool": kind,
                 "count": 0, "source_sections": source_sections} for kind in ("regular", "cavalry")]
    assert_logs(pre41, post41, row41, "reinforcement_C_USA", extra_prefix=cohort41)
    check(checks41, "Only two empty-cohort logs and one actual Union StepC completion log appended", True)
    check(checks41, "Journal41 source binding equals journal40 source binding", row41["source_hashes"] == row["source_hashes"])

    checks42, checks43, checks44 = [], [], []
    # Identities here are taken only from the already accepted simultaneous
    # reveal43 public receipt. No hidden pool/random selection is replayed.
    public_reveals = rows[43]["receipt"]["details"]["revealed"]
    public_names = [entry["general"] for entry in public_reveals]
    pre42, post42, row42 = snapshots[41], snapshots[42], rows[42]
    check(checks42, "Immutable041/042 digests equal actual journal42", canonical(pre42) == row42["before_state"] and canonical(post42) == row42["after_state"])
    check(checks42, "Actual CSA StepC advances to simultaneous reveal phase", pre42["phase"] == "reinforcement_C_CSA" and post42["phase"] == "general_reveal" and pre42["turn"] == post42["turn"] == 3)
    check(checks42, "Two regular Richmond destinations were accepted; receipt has no identity field", row42["choice"]["phase_choices"]["generals"]["placements"] == [["regular", "Richmond"], ["regular", "Richmond"]] and all("general" not in t for t in row42["receipt"]["details"]["public_placements"]))
    check(checks42, "Actual core turn3 CSA cohort is two regulars and no due return or cavalry", len(schedule[3]["CSA"]) == 2 and all(not pre42["generals"][n]["cavalry"] for n in schedule[3]["CSA"]) and not any(g["side"] == "CSA" and g.get("status") in {"return", "returning"} and g.get("return_turn", g.get("arrival_turn", 4)) <= 3 for g in pre42["generals"].values()) and row42["receipt"]["details"]["cohort_counts"] == {"regular": 2, "cavalry": 0})
    check(checks42, "No CSA Army or current objective overrides largest infantry-force category", not any(a["side"] == "CSA" for a in pre42["armies"].values()) and pre42["objectives"]["CSA"]["target"] is None)
    richmond = pre42["spaces"]["Richmond"]
    richmond_sp = richmond["infantry"]["CSA"] + sum(pre42["cavalry"][c]["sp"] for c in richmond["cavalry"] if pre42["cavalry"][c]["side"] == "CSA")
    other_max = max(s["infantry"]["CSA"] for n, s in pre42["spaces"].items() if n != "Richmond")
    check(checks42, "Richmond uniquely largest infantry force7 versus other maximum4", richmond["infantry"]["CSA"] == 7 and other_max == 4)
    check(checks42, "Both blind arrivals meet SP capacity including prior face-down arrival", richmond_sp == 8 and len(richmond["generals"]) == 1 and len(richmond["generals"]) < richmond_sp and len(richmond["generals"]) + 1 < richmond_sp)
    physical42 = physical(pre42)
    loc42 = SupplyResolver(physical42, graph, NavalResolver(physical42, graph), event117_active=physical42.event_flags.get("st_marks_blockade_runner", False)).loc("CSA", "Richmond")
    check(checks42, "Richmond has positive actual ordinary LOC", loc42.status == "supplied")
    check(checks42, "Only publicly revealed43 identities are used for retrospective identity accounting", public_names == ["Van Dorn", "Pemberton"] and set(public_names) == set(schedule[3]["CSA"]))
    expected_generals42 = deepcopy(pre42["generals"])
    expected_spaces42 = deepcopy(pre42["spaces"])
    expected_spaces42["Richmond"]["generals"] += public_names
    for name in public_names:
        expected_generals42[name].update(status="face_down", space="Richmond", revealed=False, arrival_turn=3)
    expected_blind = [{**token, "general": name} for token, name in zip(row42["receipt"]["details"]["public_placements"], public_names)]
    check(checks42, "Only two face-down generals and their public destination tokens added; no unit conversion", pre42["blind_arrivals"] == [] and post42["blind_arrivals"] == expected_blind and post42["generals"] == expected_generals42 and post42["spaces"] == expected_spaces42)
    unchanged42 = [k for k in pre42 if k not in {"spaces", "generals", "phase", "blind_arrivals", "general_rng_state", "logs"}]
    check(checks42, "All other fields equal opaquely; general random state changed without inspecting its values", all(pre42[k] == post42[k] for k in unchanged42) and pre42["general_rng_state"] != post42["general_rng_state"])
    cohort42 = [{"kind": "general_cohort_configured", "side": "CSA", "pool": kind,
                 "count": count, "source_sections": source_sections} for kind, count in (("regular", 2), ("cavalry", 0))]
    assert_logs(pre42, post42, row42, "reinforcement_C_CSA", extra_prefix=cohort42)
    check(checks42, "Only real regular/cavalry cohort logs plus exact StepC completion log", True)

    pre43, post43, row43 = snapshots[42], snapshots[43], rows[43]
    check(checks43, "Immutable042/043 digests equal actual journal43", canonical(pre43) == row43["before_state"] and canonical(post43) == row43["after_state"])
    check(checks43, "Both factions placement steps completed before actual simultaneous reveal", pre43["phase"] == "general_reveal" and post43["phase"] == "deal" and all(not pool for side in pre43["general_pools"].values() for pool in side.values()))
    check(checks43, "Reveal receipt equals the two committed blind arrivals in original slot order", row43["receipt"]["details"]["revealed"] == pre43["blind_arrivals"])
    expected_generals43 = deepcopy(pre43["generals"])
    for name in public_names:
        expected_generals43[name].update(status="map", revealed=True)
    check(checks43, "Only committed generals become face-up; no command or identity substitution", post43["generals"] == expected_generals43 and post43["blind_arrivals"] == [])
    check(checks43, "Actual strategic ledgers reset only after reveal; no marker return due or credited", post43["used_strategic_infantry"] == {"USA": [], "CSA": []} and row43["receipt"]["details"]["forts_returned"] == [] and row43["receipt"]["details"]["army_markers_returned"] == [])
    unchanged43 = [k for k in pre43 if k not in {"generals", "phase", "blind_arrivals", "used_strategic_infantry", "logs"}]
    check(checks43, "All other fields unchanged opaquely, including physical SP, deck and random states", all(pre43[k] == post43[k] for k in unchanged43))
    assert_logs(pre43, post43, row43, "general_reveal", extra_prefix=[{"kind": "simultaneous_general_reveal", "turn": 3, "generals": public_names}])
    check(checks43, "Single simultaneous-reveal log and actual phase-completion log", True)

    pre44, post44, row44 = snapshots[43], snapshots[44], rows[44]
    check(checks44, "Immutable043/044 digests equal actual journal44", canonical(pre44) == row44["before_state"] and canonical(post44) == row44["after_state"])
    check(checks44, "Actual turn3 deal advances only to initiative", pre44["phase"] == "deal" and post44["phase"] == "initiative" and pre44["turn"] == post44["turn"] == 3 and post44["current_side"] is None)
    before_deck, after_deck = pre44["deck"], post44["deck"]
    before_counts = {"draw": len(before_deck["draw_pile"]), "discard": len(before_deck["discard"]), "removed": len(before_deck["removed"]), "USA_hand": len(before_deck["hands"]["USA"]), "CSA_hand": len(before_deck["hands"]["CSA"]), "resolving": len(before_deck["resolving"])}
    after_counts = {"draw": len(after_deck["draw_pile"]), "discard": len(after_deck["discard"]), "removed": len(after_deck["removed"]), "USA_hand": len(after_deck["hands"]["USA"]), "CSA_hand": len(after_deck["hands"]["CSA"]), "resolving": len(after_deck["resolving"])}
    check(checks44, "Exactly six cards each from empty hands and twelve-card draw reduction", before_counts == {"draw": 112, "discard": 18, "removed": 0, "USA_hand": 0, "CSA_hand": 0, "resolving": 0} and after_counts == {"draw": 100, "discard": 18, "removed": 0, "USA_hand": 6, "CSA_hand": 6, "resolving": 0} and row44["receipt"]["details"]["hand_size"] == {"USA": 6, "CSA": 6})
    check(checks44, "Undrawn pile prefix equal opaquely; no reshuffle or discard/removal/RNG change", after_deck["draw_pile"] == before_deck["draw_pile"][:-12] and all(before_deck[k] == after_deck[k] for k in before_deck if k not in {"draw_pile", "hands", "draws"}) and after_deck["draws"] == before_deck["draws"] + 12)
    # The order and actual identities of the twelve dealt cards remain opaque;
    # counts and unchanged zones suffice for this bounded phase audit.
    check(checks44, "Both normal-play counters reset with no committed initiative", post44["normal_round"] == {"USA": 0, "CSA": 0} and post44["strategy_round"] == 0 and post44["initiative_campaign"] is None)
    unchanged44 = [k for k in pre44 if k not in {"deck", "phase", "normal_round", "strategy_round", "logs"}]
    check(checks44, "Every other field unchanged opaquely, including all physical resources and nondeck random states", all(pre44[k] == post44[k] for k in unchanged44))
    check(checks44, "Exactly one count-only actual deal log; no hidden identity log", post44["logs"] == pre44["logs"] + [{"kind": "strategy_deal", "turn": 3, "hand_size": 6, "convention": "alternatingUSA-first; identities private to each policy"}])
    for i in (42, 43, 44, 45):
        assert rows[i]["source_hashes"] == row["source_hashes"]

    checks45 = []
    pre45, post45, row45 = snapshots[44], snapshots[45], rows[45]
    check(checks45, "Immutable044/045 digests equal actual journal45", canonical(pre45) == row45["before_state"] and canonical(post45) == row45["after_state"])
    check(checks45, "Actual initiative selects CSA and commits publicly named99 without a play", pre45["phase"] == "initiative" and post45["phase"] == "strategy" and post45["current_side"] == "CSA" and post45["initiative_campaign"] == 99 and row45["receipt"] == {"initiative": "CSA", "campaign_card": 99})
    #99 is the publicly committed card, specifically permitted for this audit.
    #No other actual hand identity is selected, inspected or output.
    card_metadata = next(c for c in json.loads((ROOT / "data/module_cards.json").read_text()) if c["number"] == 99)
    check(checks45, "Publicly committed99 is an actual held Campaign and remains held", 99 in pre45["deck"]["hands"]["CSA"] and 99 in post45["deck"]["hands"]["CSA"] and "campaign" in card_metadata["title"].lower())
    unchanged45 = [k for k in pre45 if k not in {"phase", "current_side", "initiative_campaign", "logs"}]
    check(checks45, "All other fields unchanged opaquely, including both six-card hands, normal counters and all RNG", all(pre45[k] == post45[k] for k in unchanged45) and all(len(post45["deck"]["hands"][side]) == 6 for side in ("USA", "CSA")) and post45["normal_round"] == {"USA": 0, "CSA": 0})
    check(checks45, "Only initiative log appended; no normal play or campaign effect", post45["logs"] == pre45["logs"] + [{"kind": "initiative", "turn": 3, "side": "CSA", "committed_campaign": 99}])
    halted = json.loads((PILOT / "halt_045.json").read_text())
    check(checks45, "Retained failed attempt bound to unchanged44 and accepted45 before-state; no result", halted["before_state"] == canonical(pre45) == row45["before_state"] and halted["completed"] is False and halted["winner"] is None and halted["error"]["class"] == "TypeError")
    corrected = deepcopy(halted["choice"])
    nested_action = corrected.pop("action")
    corrected.update(nested_action)
    check(checks45, "Accepted retry changes only nested action wrapper into actual top-level initiative fields", corrected == row45["choice"] and "action" not in row45["choice"] and row45["choice"]["kind"] == "initiative")
    check(checks45, "Failed attempt is not an additional accepted journal index", sum(r["index"] == 45 for r in journal["records"]) == 1)

    immutable = {f"private_after_{i:03}.json": {"canonical_sha256": canonical(snapshots[i]), "file_sha256": sha256((PILOT / f"private_after_{i:03}.json").read_bytes()).hexdigest()} for i in (39, 40, 41, 42, 43, 44, 45)}
    output = {
        "status": "frozen_actual_records40_through45_only",
        "scope": "Read-only actual accounting/positive route queries; no actor advice or future action execution",
        "actual_record_indices_reviewed": [40, 41, 42, 43, 44, 45], "immutable_bindings": immutable,
        "journal_record_canonical_sha256": {str(i): canonical(rows[i]) for i in (40, 41, 42, 43, 44, 45)},
        "source_hashes_at_review": source_hashes,
        "record40": {"checks": checks40, "checks_confirmed": len(checks40),
                     "transfers": route_proofs, "source_LOC": source_proofs,
                     "CSA_infantry_before_after": [infantry_pre, infantry_post],
                     "Richmond_final": {"CSA_infantry": 7, "CSA_cavalry_SP": 1},
                     "Manassas_final_CSA_infantry": 2,
                     "opaque_equal_field_names": unchanged40,
                     "policy_limit": "Donor floor and within-selected-class order checked; no exhaustive optimality or certain-defense claim",
                     "route_note_difference": "Actual Charleston SC witness uses Kingston/Florence/Wilmington; frozen note listed Branchville/Columbia. Payload specifies endpoints, and performed witness is independently legal."},
        "record41": {"checks": checks41, "checks_confirmed": len(checks41),
                     "scheduled_USA_regular": 0, "scheduled_USA_cavalry": 0,
                     "due_USA_returning_generals": 0, "actual_placements": 0,
                     "opaque_equal_field_names": unchanged41},
        "record42": {"checks": checks42, "checks_confirmed": len(checks42), "actual_regular_destinations": ["Richmond", "Richmond"], "Richmond_positive_LOC": loc42.to_dict(), "opaque_equal_field_names": unchanged42},
        "record43": {"checks": checks43, "checks_confirmed": len(checks43), "actual_public_revealed_arrivals": public_reveals, "opaque_equal_field_names": unchanged43},
        "record44": {"checks": checks44, "checks_confirmed": len(checks44), "counts_before": before_counts, "counts_after": after_counts, "opaque_equal_field_names": unchanged44, "dealt_identity_or_order_review": "Not inspected; bounded count/opaque-zone audit only"},
        "record45": {"checks": checks45, "checks_confirmed": len(checks45), "public_initiative": "CSA", "public_committed_campaign": 99, "opaque_equal_field_names": unchanged45, "normal_plays_added": 0, "retained_halt_file_sha256": sha256((PILOT / "halt_045.json").read_bytes()).hexdigest(), "failed_attempt_counting": "No additional accepted record, normal play or result", "future_campaign_activations": "Not reviewed or executed"},
        "game_phase_action_execution": False, "hidden_card_or_random_values_output": False,
        "private_information_sent_to_actors": False, "production_or_test_edits": False,
        "later_records": "Not assessed; root notification required before extension",
        "scenario_ending": "Not reached or adjudicated by this review",
    }
    OUT.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUT), "status": output["status"],
                      "record40_checks": len(checks40), "record41_checks": len(checks41),
                      "record42_checks": len(checks42), "record43_checks": len(checks43), "record44_checks": len(checks44),
                      "record45_checks": len(checks45),
                      "game_phase_action_execution": False, "private_values_output": False}, indent=2))


if __name__ == "__main__":
    main()
