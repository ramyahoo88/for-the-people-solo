"""Post-freeze independent reporting/guard audit; never replay or start a game.

Private files are used only for opaque byte/canonical hashes and log kind/turn
count fields. Helpers receive public-only facades, not WorldState instances.
Historical guards are exercised read-only, with in-memory mismatch fixtures.
"""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def function(tree, name):
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)


def ast_same(a, b):
    return ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-operator-sha", required=True,
                        help="Exact reporting-only runner SHA approved by root after writer freeze")
    args = parser.parse_args()
    base = json.loads((ROOT / "evidence/pass25/metrics_independent_baseline.json").read_text())
    pre = ROOT / "evidence/pass25/pre_metrics_terminal"
    pilot = ROOT / "evidence/pass13/operator_pilot"
    checks = []

    def confirm(name, condition):
        assert condition, name
        checks.append({"name": name, "status": "confirmed"})

    scripts = tuple(base["old_four_script_sha256"])
    new_sources = {p: sha(ROOT / p) for p in scripts}
    confirm("Exact root-approved new operator source", new_sources["scripts/run_operator_pilot.py"] == args.approved_operator_sha)
    confirm("Exact saved-v19 old four script baselines retained", all(sha(ROOT / "evidence/pass25/baseline_v19" / Path(p).name) == h for p, h in base["old_four_script_sha256"].items()))
    confirm("Every v19 game/input source pin except approved reporting runner unchanged", all(sha(ROOT / p) == h for p, h in base["v19_game_and_input_source_pins"].items() if p != "scripts/run_operator_pilot.py"))
    old_operator = (ROOT / "evidence/pass25/baseline_v19/run_operator_pilot.py").read_text()
    new_operator = (ROOT / "scripts/run_operator_pilot.py").read_text()
    old_tree, new_tree = ast.parse(old_operator), ast.parse(new_operator)
    confirm("Entire apply_choice and write functions AST-identical", all(ast_same(function(old_tree, n), function(new_tree, n)) for n in ("apply_choice", "write")))
    old_replay, new_replay = function(old_tree, "replay"), function(new_tree, "replay")

    def result_index(node):
        return next(i for i, n in enumerate(node.body) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "result" for t in n.targets))

    confirm("All replay game reconstruction/checks before reporting result unchanged", ast_same(ast.Module(body=old_replay.body[:result_index(old_replay)], type_ignores=[]), ast.Module(body=new_replay.body[:result_index(new_replay)], type_ignores=[])))
    old_main, new_main = function(old_tree, "main"), function(new_tree, "main")

    def public_export_index(node):
        return next(i for i, n in enumerate(node.body) if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == "side")

    confirm("Main initialization/actions/phase execution/rollback/public export AST unchanged", ast_same(ast.Module(body=old_main.body[:public_export_index(old_main)+1], type_ignores=[]), ast.Module(body=new_main.body[:public_export_index(new_main)+1], type_ignores=[])))
    confirm("Only new runner function is reporting operator_metrics", {n.name for n in new_tree.body if isinstance(n, ast.FunctionDef)} - {n.name for n in old_tree.body if isinstance(n, ast.FunctionDef)} == {"operator_metrics"})

    # Do not access private hand/deck/random values. Canonicalize the whole
    # object opaquely, and retain only kind/turn log fields for actual counts.
    def opaque_state(path):
        raw = json.loads(path.read_text())
        return {"bytes_sha256": sha(path), "canonical_sha256": canonical(raw),
                "count_logs": [{"kind": r.get("kind"), "turn": r.get("turn")} for r in raw["logs"]]}

    pre_world, current_world = opaque_state(pre / "private_state.json"), opaque_state(pilot / "private_state.json")
    confirm("Whole current private world bytes and source-canonical hash unchanged", current_world["bytes_sha256"] == pre_world["bytes_sha256"] == base["terminal_files"]["private_state.json"] and current_world["canonical_sha256"] == pre_world["canonical_sha256"] == base["opaque_terminal_world_canonical_sha256"])
    old_history = json.loads((pre / "journal.json").read_text())
    new_history = json.loads((pilot / "journal.json").read_text())
    old_rows, rows = old_history["records"], new_history["records"]
    confirm("All62 accepted rows/receipts/choices/source pins exact opaque equality", len(rows) == 62 and canonical(rows) == canonical(old_rows) == base["accepted_record_list_sha256"] and [canonical(r) for r in rows] == [r["row_sha256"] for r in base["accepted_record_identity_and_hash"]])
    metric_keys = {"complete_games", "completed_operator_scenarios", "automated_games", "full_campaigns", "new_games_from_replay", "normal_plays_current_turn", "normal_plays_total"}
    top_old, top_new = ({k: v for k, v in h.items() if k != "records" and k not in metric_keys} for h in (old_history, new_history))
    confirm("Journal changes restricted to top-level derived metric fields", top_old == top_new and set(new_history) - set(old_history) <= metric_keys)
    public_terminal = {}
    for side in ("USA", "CSA"):
        name = f"public_{side}_current.json"
        wrapper = json.loads((pilot / name).read_text())
        confirm(side + " public bytes/hash/keyset unchanged with no metrics fields", sha(pilot / name) == base["public"][side]["file_sha256"] and canonical(wrapper["view"]) == wrapper["public_view_hash"] == base["public"][side]["view_hash"] and sorted(wrapper["view"]) == base["public"][side]["view_keys"] and not (metric_keys & set(wrapper["view"])))
        public_terminal[side] = wrapper["view"]

    # Import reporting and validators only after the explicit root-approved
    # hash guard. Never call main/replay/apply_choice or construct WorldState.
    operator = load_module(ROOT / "scripts/run_operator_pilot.py", "metrics_independent_operator")
    from src.simulation.state import WorldState

    class PublicMetricsFacade:
        validate_terminal = WorldState.validate_terminal

        def __init__(self, view, opaque):
            for k in ("scenario", "turn", "phase", "game_over", "result", "state_control", "sw"):
                setattr(self, k, deepcopy(view[k]))
            self.logs = deepcopy(opaque["count_logs"])
            self._opaque_canonical = opaque["canonical_sha256"]

        def canonical_hash(self):
            return self._opaque_canonical

    count_rows = []
    for r in rows:
        entry = {"index": r["index"], "after_state": r["after_state"], "choice": {"kind": r.get("choice", {}).get("kind")}}
        if "command" in r:
            entry["command"] = r["command"]
        count_rows.append(entry)
    history_fixture = {"records": count_rows, **{k: new_history.get(k) for k in metric_keys}}
    terminal = PublicMetricsFacade(public_terminal["CSA"], current_world)
    expected = {"complete_games": 1, "completed_operator_scenarios": 1, "automated_games": 0, "full_campaigns": 0, "new_games_from_replay": 0, "normal_plays_current_turn": 11, "normal_plays_total": 28}
    facade_before, history_before = deepcopy(terminal.__dict__), deepcopy(history_fixture)
    first = operator.operator_metrics(terminal, history_fixture)
    second = operator.operator_metrics(terminal, history_fixture)
    confirm("Actual valid13.2 operator draw derives1/auto0/Campaign0/current11/total28", first == expected)
    confirm("Reporting helper idempotent and pure on public/count-only facade and history", first == second and terminal.__dict__ == facade_before and history_fixture == history_before)
    confirm("First four missing commands remain absent and count as normal play", [r["index"] for r in count_rows if "command" not in r] == [1, 2, 3, 4] and sum(r.get("command", "play") == "play" and r["choice"]["kind"] != "initiative" for r in count_rows) == 28)
    partial_results = {}
    for text_index, binding in base["partial_prefixes"].items():
        index = int(text_index)
        wrapper = json.loads((ROOT / binding["public_path"]).read_text())
        opaque = opaque_state(pilot / f"private_after_{index:03}.json")
        confirm(f"Partial{index} retained public and opaque world unchanged", sha(ROOT / binding["public_path"]) == binding["public_file_sha256"] and opaque["bytes_sha256"] == binding["opaque_private_file_sha256"] and opaque["canonical_sha256"] == binding["opaque_world_canonical_sha256"])
        facade = PublicMetricsFacade(wrapper["view"], opaque)
        partial_history = {"records": deepcopy(count_rows[:index]), "complete_games": 1, "completed_operator_scenarios": 1}
        actual = operator.operator_metrics(facade, partial_history)
        confirm(f"Partial{index} derives0 completion despite stale-top1; current-turn0 and correct lifetime", actual == {**expected, "complete_games": 0, "completed_operator_scenarios": 0, "normal_plays_current_turn": 0, "normal_plays_total": binding["normal_plays_in_accepted_prefix"]})
        partial_results[text_index] = actual

    rejected_terminal = []
    for label, change, hchange in (
        ("false_winner", {"result": {**terminal.result, "winner": "CSA"}}, None),
        ("wrong_scenario_turn", {"turn": 2}, None),
        ("unreached_endpoint", {"phase": "attrition"}, None),
        ("bare_terminal", {"result": None}, None),
        ("simultaneous_conditions", {"sw": {"USA": {"value": 84, "direction": "-"}, "CSA": {"value": 79, "direction": "-"}}}, None),
        ("missing_accepted_final", {}, {"records": []}),
        ("wrong_accepted_final_hash", {}, {"records": [{"after_state": "0" * 64}]}),
    ):
        fixture, hist = deepcopy(terminal), deepcopy(history_fixture)
        for k, v in change.items():
            setattr(fixture, k, v)
        if hchange is not None:
            hist.update(hchange)
        try:
            operator.operator_metrics(fixture, hist)
        except (ValueError, RuntimeError):
            rejected_terminal.append(label)
        else:
            raise AssertionError("Invalid terminal accepted: " + label)
    confirm("Seven malformed/ambiguous/unrecorded terminal claims rejected", len(rejected_terminal) == 7)
    confirm("Actual journal top-derived counts equal pure actual metrics", {k: new_history.get(k) for k in metric_keys} == expected)
    replay = json.loads((pilot / "replay_current.json").read_text())
    confirm("Fresh replay metadata reports same completed trace and0new samples", replay["passed"] is True and replay["accepted_records_replayed"] == 62 and replay["final_state_hash"] == current_world["canonical_sha256"] and {k: replay.get(k) for k in metric_keys} == expected and len(replay["checks"]) == 62)

    # Read-only legacy verification and negative guard fixtures. Never invoke
    # legacy.main or compile/execute the historical recorded-game checker.
    legacy = load_module(ROOT / "scripts/recheck_legacy84.py", "metrics_independent_legacy84")
    confirm("Legacy exceptions pin exact old/new runner and old/new naval copies", legacy.OLD_RUN_OPERATOR_SHA == base["old_four_script_sha256"]["scripts/run_operator_pilot.py"] == "c9d53f73c797c8ed68529fa17b33e4e99e656061a33e1e454e9465674a7613f5" and legacy.CURRENT_RUN_OPERATOR_SHA == args.approved_operator_sha and legacy.BASELINE_RUN_OPERATOR == "evidence/pass25/baseline_v19/run_operator_pilot.py" and legacy.OLD_NAVAL_SHA == "10a151a71e00d5b3cc2724a0cbf92c278a70b9e8c038ed02f0a43a34ab698125" and legacy.CURRENT_NAVAL_SHA == "a18b476522d658f13b5033a2c1d2f4dd08b9d1aab836775c313de043f1eca179")
    context = legacy.verify_historical_review()
    confirm("Exactly two qualified historical source exceptions; all other pins enforced", {x["path"] for x in context["source_exceptions"]} == {legacy.RUN_OPERATOR, legacy.NAVAL})
    confirm("Fresh61 paths use Pass25 and cannot restamp Pass15/Pass23", all(p.startswith("evidence/pass25/") for p in (legacy.CURRENT_RECEIPT, legacy.RECHECK_RECEIPT, legacy.RUN_OUTPUT)))
    fresh = legacy.validate_current_recheck(context)
    confirm("Fresh same61 receipt validates exact source/check identity with0new samples", fresh["checks_passed"] == 61 and fresh["completed_games"] == fresh["new_games_from_replay"] == 0)
    original_checker = (ROOT / legacy.CHECKER).read_text()
    redirected, transform = legacy.redirected_checker_ast(original_checker, str(ROOT / legacy.CHECKER))
    literals = [n for n in ast.walk(redirected) if isinstance(n, ast.Constant) and n.value == legacy.CURRENT_RECEIPT]
    confirm("Historical AST redirect changes one output literal only", len(literals) == 1 and transform["constant_replacements"] == 1)
    literals[0].value = legacy.HISTORICAL
    confirm("Reversing output literal recovers entire frozen checker AST", ast_same(redirected, ast.parse(original_checker)))
    original_file_hash = legacy.file_hash
    third_source = next(p for p in context["historical"]["source_hashes"] if p not in {legacy.NAVAL, legacy.RUN_OPERATOR})
    mismatch_paths = [legacy.RUN_OPERATOR, legacy.BASELINE_RUN_OPERATOR, legacy.NAVAL, legacy.BASELINE_NAVAL, legacy.CHECKER, legacy.HISTORICAL, legacy.FROZEN, third_source]
    rejected_hashes = []
    for changed in mismatch_paths:
        def bad_hash(name, root=legacy.ROOT, changed=changed):
            return "0" * 64 if name == changed else original_file_hash(name, root)
        legacy.file_hash = bad_hash
        try:
            legacy.verify_historical_review()
        except AssertionError:
            rejected_hashes.append(changed)
        else:
            raise AssertionError("Historical guard accepted mismatch: " + changed)
        finally:
            legacy.file_hash = original_file_hash
    confirm("Eight current/old-baseline/artifact/nonexception hash mismatches rejected", len(rejected_hashes) == len(mismatch_paths) == 8)
    original_load = legacy.load_json
    rejected_old_pins = []
    for changed in (legacy.RUN_OPERATOR, legacy.NAVAL):
        def bad_load(name, root=legacy.ROOT, changed=changed):
            value = original_load(name, root)
            if name == legacy.HISTORICAL:
                value = deepcopy(value)
                value["source_hashes"][changed] = "0" * 64
            return value
        legacy.load_json = bad_load
        try:
            legacy.verify_historical_review()
        except AssertionError:
            rejected_old_pins.append(changed)
        else:
            raise AssertionError("Historical guard accepted changed old source pin: " + changed)
        finally:
            legacy.load_json = original_load
    confirm("Both historical old-source pins fail closed when changed", len(rejected_old_pins) == 2)
    current_protected = {str(p.relative_to(ROOT)): sha(p) for d in (ROOT / "evidence/pass15", ROOT / "evidence/pass23") for p in sorted(d.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    confirm("Entire Pass15 and Pass23 historical artifact sets/bytes untouched", current_protected == base["protected_Pass15_and_Pass23_files"])
    confirm("Post-audit all four source files and complete world/public/accepted rows unchanged", {p: sha(ROOT / p) for p in scripts} == new_sources and sha(pilot / "private_state.json") == current_world["bytes_sha256"] and canonical(json.loads((pilot / "journal.json").read_text())["records"]) == base["accepted_record_list_sha256"] and all(sha(pilot / f"public_{side}_current.json") == base["public"][side]["file_sha256"] for side in ("USA", "CSA")))
    result = {"status": "frozen_independent_reporting_only_postfix_review", "checks": checks, "bounded_checks_confirmed": len(checks),
              "approved_operator_sha256": args.approved_operator_sha, "old_four_source_sha256": base["old_four_script_sha256"], "new_four_source_sha256": new_sources,
              "actual_metrics": first, "partial_metrics": partial_results, "invalid_terminal_claims_rejected": rejected_terminal,
              "historical_hash_mismatches_rejected": rejected_hashes, "historical_old_pins_rejected": rejected_old_pins,
              "source_exceptions": context["source_exceptions"], "fresh_same61_verification_path": legacy.RECHECK_RECEIPT,
              "fresh_same61_file_sha256": sha(ROOT / legacy.RECHECK_RECEIPT), "fresh_same61_checks": 61,
              "opaque_world_bytes_sha256": current_world["bytes_sha256"], "opaque_world_source_canonical_sha256": current_world["canonical_sha256"],
              "accepted_record_list_sha256": base["accepted_record_list_sha256"], "public_view_hashes": {s: base["public"][s]["view_hash"] for s in ("USA", "CSA")},
              "journal_top_only_derived_fields": True, "same62_rows_and_receipts": True, "public_policy_fields_unchanged": True,
              "protected_Pass15_and_Pass23_files": current_protected,
              "game_phase_action_or_replay_execution_by_reviewer": False, "full_unit_rerun_by_reviewer": False,
              "private_hand_deck_or_future_RNG_values_inspected": False, "private_access_scope": "Opaque bytes/canonical hashes plus normal-log kind/turn count fields only",
              "new_scenario_or_sample_created": False, "source_edits_by_reviewer": False,
              "limits": "Reporting helper and strict guard checks only; root full720/clean verification and coherent save remain separate. No new independent rules/game/strength sample"}
    output = ROOT / "evidence/pass25/metrics_independent_review.json"
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"receipt": str(output), "status": result["status"], "bounded_checks_confirmed": len(checks), "actual_metrics": first, "partial_completion_counts": {k: v["complete_games"] for k, v in partial_results.items()}, "game_or_replay_executed": False}, indent=2))


if __name__ == "__main__":
    main()
