"""Targeted accepted046 audit. Private deck/RNG values are never emitted."""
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


before_name, after_name = BASE + "private_after_045.json", BASE + "private_after_046.json"
before, after = read(before_name), read(after_name)
journal_name = BASE + "journal.json"
record = next(r for r in read(journal_name)["records"] if r["index"] == 46)
precheck = read("evidence/pass22/CSA010_precheck.json")
shell_name = BASE + "CSA_010.json"
assert record["choice"] == read(shell_name)
assert sha256((ROOT / shell_name).read_bytes()).hexdigest() == precheck["input_sha256"][shell_name]
assert record["command"] == "play" and record["receipt"]["implemented"] is True
assert record["receipt"]["action_id"] == "campaign-land-99"
assert digest(after) == record["after_state"]
assert after["logs"][:len(before["logs"])] == before["logs"]
new_logs = after["logs"][len(before["logs"]):]
assert new_logs[0] == {"kind": "normal_dispatch_reveal", "side": "CSA", "dispatch": "CSA-15", "turn": 3, "normal_round": 1}
prepared = deepcopy(before)
# The runner prepares the normal Dispatch before recording journal.before_state.
prepared["dispatch_state"]["CSA"] = deepcopy(after["dispatch_state"]["CSA"])
prepared["logs"].append(new_logs[0])
assert digest(prepared) == record["before_state"]
changed = sorted(k for k in before if before[k] != after[k])
assert changed == ["current_side", "deck", "dispatch_state", "generals", "initiative_campaign",
                   "logs", "normal_round", "spaces", "strategy_round"]

details = record["receipt"]["details"]
ledger, selections, activations = details["campaign_ledger"], details["selections"], details["activations"]
assert len(selections) == len(activations) == len(record["campaign_decisions"]) == 2
requests = [read(BASE + f"campaign_046/public_request_{i:02}.json") for i in (1, 2)]
decisions = [read(BASE + f"campaign_046/decision_{i:02}.json") for i in (1, 2)]
assert record["campaign_decisions"] == decisions
for request, decision, selection in zip(requests, decisions, selections):
    assert digest(request["view"]) == request["public_view_hash"] == decision["public_view_hash"] == selection["own_public_view_hash"]
    assert digest(request["ledger"]) == request["ledger_hash"] == decision["ledger_hash"]
    plan, chosen = selection["plan"], decision["decision"]
    assert plan["activation_use"] == "EC" and plan["card_number"] == 99 and plan["movement_allowance"] == 8
    assert plan["rail_bonus"] is False and plan["kind"] == "CORPS" and plan["army"] is None
    for key in ("origin", "commander", "infantry", "cavalry"):
        assert plan[key] == chosen[key]
    assert [{k: step[k] for k in ("action", "destination", "edge_id", "mode")} for step in plan["steps"]] == chosen["steps"]
    assert all(not step[k] for step in plan["steps"] for k in
               ("pickup_infantry", "drop_infantry", "pickup_cavalry", "drop_cavalry", "pickup_generals", "drop_generals"))

first, second = [a["receipt"]["details"] for a in activations]
assert (first["endpoint"], first["movement_spent"], first["stopped"], first["steps_executed"]) == (
    "Richmond", 0, "response_cancelled", [])
assert (second["endpoint"], second["movement_spent"], second["movement_allowance"], second["stopped"]) == (
    "Richmond", 7, 8, None)
assert len(second["steps_executed"]) == 7
assert first["sw_transactions"] == second["sw_transactions"] == []
assert not any(e["kind"] in {"battle", "overrun", "empty_fort"} for d in (first, second) for e in d["entries"])
responses1 = [e for e in first["entries"] if e["kind"] == "response"]
responses2 = [e for e in second["entries"] if e["kind"] == "response"]
assert len(responses1) == 1 and responses1[0]["window"] == "activation"
assert responses1[0]["details"]["cancelled"] is True
cancel = responses1[0]["details"]["decisions"]
assert len(cancel) == 1 and (cancel[0]["side"], cancel[0]["card"], cancel[0]["action"]) == ("USA", 1, "cancel_activation")
assert cancel[0]["need"]["implemented"] is True and cancel[0]["need"]["source"]
assert cancel[0]["need"]["public_view_hash"] != requests[0]["public_view_hash"]
need_flags = {k: cancel[0]["need"][k] for k in ("prevents_defeat", "protects_capital", "saves_army",
              "protects_objective", "cuts_army_loc", "prevents_unfavorable_battle", "changes_battle_result")}
assert need_flags["prevents_unfavorable_battle"] is True and any(need_flags.values())
assert [e["window"] for e in responses2] == ["activation"] + [w for _ in range(7) for w in ("before_expenditure", "entry")]
assert all(e["details"]["implemented"] is True and not e["details"]["decisions"] for e in responses2)

assert ledger["maximum"] == ledger["slots_used"] == 2
assert ledger["naval_moves"] == 0 and ledger["special_army_naval"] is False and ledger["losses"] == []
used1 = set(ledger["activations"][0]["components"])
used2 = set(ledger["activations"][1]["components"])
assert used1 == set(precheck["slot1_components"]) and used2 == set(precheck["slot2_components"])
assert not used1.intersection(used2) and set(ledger["used_components"]) == used1 | used2
assert len(used1) == 8 and len(used2) == 6 and len(ledger["used_components"]) == 14
assert ledger["activations"][0]["cancelled"] is True and ledger["activations"][0]["infantry_updates"] == []
assert ledger["activations"][1]["cancelled"] is False
initial_positions = requests[0]["ledger"]["infantry_positions"]
expected_positions = deepcopy(initial_positions)
for token in precheck["slot2_components"]:
    if token.startswith("infantry:"):
        expected_positions[token] = "Richmond"
assert ledger["infantry_positions"] == expected_positions and len(expected_positions) == 24
assert all(ledger["infantry_positions"][t] == "Richmond" for t in precheck["slot1_components"] if t.startswith("infantry:"))

expected_spaces, expected_generals = deepcopy(before["spaces"]), deepcopy(before["generals"])
expected_spaces["Charleston, WV"]["infantry"]["CSA"] = 0
expected_spaces["Charleston, WV"]["generals"] = []
expected_spaces["Richmond"]["infantry"]["CSA"] += 4
expected_spaces["Richmond"]["generals"].extend(["Smith", "Beauregard"])
for name in ("Smith", "Beauregard"):
    expected_generals[name]["space"] = "Richmond"
assert after["spaces"] == expected_spaces and after["generals"] == expected_generals
assert after["spaces"]["Manassas"] == before["spaces"]["Manassas"]
assert len(after["spaces"]["Richmond"]["generals"]) == 5
assert after["spaces"]["Richmond"]["infantry"]["CSA"] == 11
assert after["cavalry"] == before["cavalry"] and after["cavalry"]["Stuart"]["space"] == "Richmond"
for side in ("CSA", "USA"):
    assert sum(s["infantry"][side] for s in before["spaces"].values()) == sum(s["infantry"][side] for s in after["spaces"].values())

# Only the two already publicly revealed paid identities may be examined.
expected_deck = deepcopy(before["deck"])
for side, card in (("USA", 1), ("CSA", 99)):
    expected_deck["hands"][side].remove(card)
expected_deck["discard"].extend([1, 99])
assert after["deck"] == expected_deck
assert before["general_rng_state"] == after["general_rng_state"]
assert before["dice_rng_state"] == after["dice_rng_state"]
assert before["dispatch_state"]["USA"] == after["dispatch_state"]["USA"]
bd, ad = before["dispatch_state"]["CSA"]["deck"], after["dispatch_state"]["CSA"]["deck"]
assert ad["draw_pile"] == bd["draw_pile"][:-1] and ad["current"] == "CSA-15"
assert ad["discard"] == bd["discard"] + [bd["current"]]
assert all(ad[k] == bd[k] for k in ("side", "seed", "reshuffles", "rng_state"))
assert after["dispatch_state"]["CSA"]["prepared_normal_round"] == [3, 1]
assert before["initiative_campaign"] == 99 and after["initiative_campaign"] is None
assert before["normal_round"] == {"USA": 0, "CSA": 0} and after["normal_round"] == {"USA": 0, "CSA": 1}
assert (before["strategy_round"], after["strategy_round"], before["current_side"], after["current_side"]) == (0, 1, "CSA", "USA")
assert before["turn"] == after["turn"] == 3 and before["phase"] == after["phase"] == "strategy"
paid = [row for row in new_logs if row["kind"] in {"normal", "response"}]
assert [(r["kind"], r["side"], r["card"], r["normal_round"]) for r in paid] == [("response", "USA", 1, 0), ("normal", "CSA", 99, 1)]
assert paid[0]["effect_details"]["printed_replacement_draws"] == 0
cards = read("data/module_cards.json")
face_paths = {1: "tmp/pass13_response_cards/1.png", 99: "tmp/pass14_campaign_faces/099.png"}
face_hashes = {n: sha256((ROOT / path).read_bytes()).hexdigest() for n, path in face_paths.items()}
assert all(face_hashes[n] == next(c for c in cards if c["number"] == n)["image_sha256"] for n in face_hashes)
assert paid[0]["effect_details"]["source_face_sha256"] == face_hashes[1]
assert paid[-1]["effect_details"] == details
assert all(sha256((ROOT / name).read_bytes()).hexdigest() == value for name, value in record["source_hashes"].items())
assert all(sha256((ROOT / name).read_bytes()).hexdigest() == value for name, value in precheck["input_sha256"].items())

output = {"status": "ACCEPTED_CSA010_RECORD46_TARGETED_AUDIT_PASS", "record": 46,
          "snapshot045_canonical_hash": digest(before), "prepared_journal_before_hash": digest(prepared),
          "snapshot046_canonical_hash": digest(after), "record46_canonical_hash": digest(record),
          "input_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in
                           (before_name, after_name, journal_name, shell_name, "evidence/pass22/CSA010_precheck.json")},
          "record46_source_hashes": record["source_hashes"], "all_source_and_precheck_hashes_match": True,
          "changed_top_level_keys": changed,
          "payments": {"CSA_normal": 99, "USA_interrupt": 1, "new_discards_in_order": [1, 99], "replacement_draws": 0},
          "response_need_hash": cancel[0]["need"]["public_view_hash"],
          "response_material_flags": need_flags, "visually_read_source_face_hashes": face_hashes,
          "response_view_binding": "Source uses fresh work.public_view(responder) for need/options/selection; choose_response validates its exact public hash. No private Union hand view reconstructed or displayed in this audit.",
          "slot1": {"cancelled": True, "movement_spent": 0, "endpoint": "Richmond", "used_component_count": 8, "response_windows": 1},
          "slot2": {"cancelled": False, "movement_spent": 7, "allowance": 8, "rail_bonus": False,
                    "endpoint": "Richmond", "used_component_count": 6, "response_windows": 15,
                    "steps": decisions[1]["decision"]["steps"]},
          "final_public_counts": {"Richmond_infantry": 11, "Richmond_cavalry_SP": 1,
                                  "Richmond_generals": 5, "Manassas_infantry": 2,
                                  "Charleston_WV_infantry": 0, "Charleston_WV_generals": 0,
                                  "CSA_infantry_total": 24, "USA_infantry_total": 28},
          "normal_clock": {"USA_before_after": [0, 0], "CSA_before_after": [0, 1], "strategy_round_before_after": [0, 1]},
          "unchanged": {"all_RNG": True, "Strategy_deck_order": True, "USA_Dispatch_state": True,
                        "SW_PC_forts_resources": True, "all_other_state_fields": True},
          "limits": "No game execution, hidden future values, new actor choice, broad replay/test run, policy optimality or game/strength claim. Private045/046 used only for completed46 audit; publicly revealed1/99 are the only inspected paid hand identities."}
(ROOT / "evidence/pass22/CSA010_actual_audit.json").write_text(json.dumps(output, indent=2) + "\n")
print(json.dumps({"status": output["status"], "slot1_cancelled_spent": 0, "slot2_spent_allowance": [7, 8],
                  "final_Richmond_infantry_cavalry": [11, 1], "Manassas_unchanged": 2,
                  "distinct_component_counts": [8, 6], "cards_paid": [1, 99], "RNG_unchanged": True}))
