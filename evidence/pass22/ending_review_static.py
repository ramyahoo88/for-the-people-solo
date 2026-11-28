"""Read-only source receipt for the 1861 ending review.

This script parses source and existing test definitions; it never imports the
game, constructs a game state, executes a test, or opens an actual-play record.
Only this script's named JSON receipt is written.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "evidence/pass22/ending_review_static.json"
FILES = (
    "research/official_rules_2024.pdf",
    "research/rules_2024_layout.txt",
    "data/rules_profile.json",
    "src/phase_math.py",
    "src/simulation/victory.py",
    "src/simulation/turns.py",
    "src/simulation/phases.py",
    "src/simulation/state_control.py",
    "src/simulation/administration.py",
    "src/simulation/state.py",
    "src/simulation/services.py",
    "tests/simulation/test_victory.py",
    "tests/simulation/test_administration.py",
    "tests/simulation/test_state_turns.py",
    "tests/simulation/test_state_control.py",
    "tests/simulation/test_phases.py",
    "tests/simulation/test_events.py",
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parsed(path: str):
    return ast.parse((ROOT / path).read_text())


def definition(path: str, name: str):
    return next(n for n in ast.walk(parsed(path))
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and n.name == name)


def assignments(node):
    return {target.id: ast.unparse(n.value)
            for n in ast.walk(node) if isinstance(n, ast.Assign)
            for target in n.targets if isinstance(target, ast.Name)}


def check(name, value, source):
    if not value:
        raise AssertionError(name)
    return {"name": name, "source": source, "status": "present_in_static_source"}


def main():
    profile = json.loads((ROOT / "data/rules_profile.json").read_text())
    manifest = {name: {"sha256": digest((ROOT / name).read_bytes()),
                       "bytes": (ROOT / name).stat().st_size}
                for name in FILES}
    assert manifest["research/official_rules_2024.pdf"]["sha256"] == profile["rules_sha256"]

    score = definition("src/simulation/victory.py", "score_1861")
    score_assignments = assignments(score)
    phase_order = next(ast.literal_eval(n.value) for n in ast.walk(parsed("src/simulation/turns.py"))
                       if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name)
                       and t.id == "POLITICAL_PHASES" for t in n.targets))
    end = ast.unparse(definition("src/simulation/administration.py", "resolve_turn_end"))
    driver = ast.unparse(definition("src/simulation/turns.py", "advance_phase"))
    terminal = ast.unparse(definition("src/simulation/state.py", "validate_terminal"))
    checkpoint = ast.unparse(definition("src/simulation/phases.py", "_checkpoint"))
    weariness = ast.unparse(definition("src/simulation/phases.py", "resolve_weariness"))
    state_control = ast.unparse(definition("src/simulation/state_control.py", "resolve_state_control"))
    public = ast.unparse(definition("src/simulation/state.py", "public_view"))
    services = ast.unparse(definition("src/simulation/services.py", "register_phases"))
    score_branches = [n for n in score.body if isinstance(n, ast.If)]
    simultaneous = next(n for n in score_branches if ast.unparse(n.test) == "union and confederate")
    checks = [
        check("Official PDF matches declared rules-profile digest", True, "data/rules_profile.json"),
        check("Union predicate: all three Border States OR Confederate SW strictly below80",
              score_assignments["union"] == "all((controls[name] == 'USA' for name in names)) or confederate_sw < 80",
              "src/simulation/victory.py:43"),
        check("Confederate predicate: Missouri and Kentucky OR Union SW strictly below85",
              score_assignments["confederate"] == "all((controls[name] == 'CSA' for name in names[:2])) or union_sw < 85",
              "src/simulation/victory.py:44"),
        check("Simultaneous scenario predicates raise ScoringAmbiguity before either winner return",
              isinstance(simultaneous.body[0], ast.Raise)
              and isinstance(simultaneous.body[0].exc, ast.Call)
              and simultaneous.body[0].exc.func.id == "ScoringAmbiguity"
              and score.body.index(simultaneous) < min(score.body.index(n) for n in score_branches
              if ast.unparse(n.test) in {"union", "confederate"}),
              "src/simulation/victory.py:45-50"),
        check("Neither scenario predicate returns a draw",
              ast.unparse(score.body[-1]).startswith("return Score(None, 'draw', '13.2'"),
              "src/simulation/victory.py:51"),
        check("Political sequence finishes occupation, state, weariness and attrition before turn_end",
              phase_order == ("capital_relocation", "political_pc", "political_state", "political_weariness", "attrition", "turn_end"),
              "src/simulation/turns.py:47"),
        check("Short-scenario turn_end uses turn3 gate and scenario scorer",
              "if state.phase != 'turn_end' or state.game_over:" in end
              and "if work.turn != 3:" in end
              and "score_1861(work.state_control, work.sw['USA']['value'], work.sw['CSA']['value'])" in end,
              "src/simulation/administration.py:196-206"),
        check("Driver cannot advance unended short scenario beyond Fall1861",
              "if work.scenario == '1861' and work.turn == 3:" in driver
              and "1861 final victory adjudication has not ended the scenario" in driver,
              "src/simulation/turns.py:268-269"),
        check("World terminal validator independently limits13.2 to turn3/turn_end and rejects simultaneous predicates",
              "self.scenario != '1861' or self.turn != 3 or checkpoint != 'turn_end'" in terminal
              and "1861 simultaneous victory conditions need an authoritative ruling" in terminal,
              "src/simulation/state.py:374-383"),
        check("Political automatic checkpoint is explicitly scoped to campaign",
              isinstance(definition("src/simulation/phases.py", "_checkpoint").body[0], ast.If)
              and "if state.scenario != 'campaign':\n        return" in checkpoint,
              "src/simulation/phases.py:70-72"),
        check("Fall weariness and conditional EP guilt use actual SW transaction handler",
              "if work.turn % 3 == 0:" in weariness
              and "_sw(work, 'USA', -5, 'Fall war weariness', transactions)" in weariness
              and "if work.emancipation:" in weariness
              and "_sw(work, 'CSA', -5, 'Fall war guilt afterEP', transactions)" in weariness,
              "src/simulation/phases.py:220-224"),
        check("State-control resolution consults first-control history and records newly gained control",
              "first = work.border_first_control[name]" in state_control
              and "work.border_first_control[name] = winner" in state_control
              and "elif first == 'CSA' and current == 'CSA' and (usa >= p['threshold']):" in state_control,
              "src/simulation/state_control.py:112-127"),
        check("Public view exposes ending arithmetic and permanent-control/destruction histories",
              all(repr(k) + ":" in public for k in ("sw", "state_control", "border_first_control", "destroyed_resources", "mississippi_bonus_awarded", "emancipation", "game_over", "result")),
              "src/simulation/state.py:327-355"),
        check("Services registers state-control and actual turn_end handler",
              "register_state_control(driver," in services
              and "driver.register_phase('turn_end', resolve_turn_end)" in services,
              "src/simulation/services.py:319-333"),
    ]

    required_tests = {
        "tests/simulation/test_victory.py": (
            "test_1861_exact_sw_thresholds_are_strict",
            "test_1861_union_needs_all_three_states_csa_needs_two",
            "test_simultaneous_scenario_conditions_block_instead_of_fake_draw",
            "test_simultaneous_campaign_zero_goes_union",
            "test_two_to_one_requires_strictly_greater_at_actual_turn_end",
        ),
        "tests/simulation/test_administration.py": (
            "test_1861_scoring_actual_fall_only_and_true_draw",
            "test_1861_simultaneous_conditions_block_atomic",
        ),
        "tests/simulation/test_state_turns.py": (
            "test_source_1861_terminal_predicate_and_simultaneous_ambiguity",
            "test_bare_terminal_flag_or_false_result_is_atomic_rejection",
            "test_unadjudicated_campaign_zero_blocks_next_normal_card_centrally",
        ),
        "tests/simulation/test_state_control.py": (
            "test_first_union_border_control_gains_only_own_value_and_records_history",
            "test_union_first_border_never_reverts_when_opponent_gets_markers",
            "test_csa_first_later_union_conversion_gains_and_loses_value_without_refill",
            "test_step_two_order_projects_known_fall_tail",
        ),
        "tests/simulation/test_phases.py": (
            "test_fall_weariness_and_ep_guilt_use_real_direction",
            "test_campaign_weariness_zero_does_not_continue_into_attrition",
        ),
    }
    for path, names in required_tests.items():
        defined = {n.name for n in ast.walk(parsed(path)) if isinstance(n, ast.FunctionDef)}
        assert set(names) <= defined, (path, set(names) - defined)

    pdf_pages = {}
    for page in (11, 12, 39, 40, 41, 44, 45):
        text = subprocess.run(
            ["pdftotext", "-f", str(page), "-l", str(page), "-layout",
             str(ROOT / "research/official_rules_2024.pdf"), "-"],
            check=True, capture_output=True, text=True,
        ).stdout
        pdf_pages[str(page)] = {"layout_text_sha256": digest(text.encode()), "characters": len(text)}

    rules_lines = (ROOT / "research/rules_2024_layout.txt").read_text().splitlines()
    anchors = {heading: next(i for i, line in enumerate(rules_lines, 1) if heading in line)
               for heading in ("3.42 POLITICAL CONTROL DETERMINATION", "3.6 End of Turn",
                               "12.1.3 BORDER STATES", "12.1.4 STATE CONTROL VALUES",
                               "12.4 Impact of Changing Fortunes of War", "12.9 Union War Weariness",
                               "13.1 Setup", "13.2 1861 Victory Conditions",
                               "17.2 Automatic Campaign Game Victory", "17.21 STRATEGIC WILL",
                               "17.22 CONFEDERATE RESOURCES", "17.3 Winning the Campaign Game")}
    receipt = {
        "review": "pass22 static 1861 ending source audit",
        "review_status": "frozen_read_only_source_review",
        "scope": "Static sources and existing test definitions only; no actual state or ending adjudication",
        "official_source": {"url": profile["rules_url"], "pdf_profile_digest_matches": True,
                            "pdf_pages_read": pdf_pages, "layout_line_anchors": anchors},
        "source_manifest": manifest,
        "receipt_script_sha256": digest(Path(__file__).read_bytes()),
        "static_checks": checks,
        "existing_test_definitions_inspected_not_executed": required_tests,
        "runtime_game_execution": False,
        "test_execution": False,
        "actual_play_state_or_journal_read": False,
        "hidden_hand_actor_plan_or_random_state_read": False,
        "production_or_test_modifications": False,
        "adjudication": {
            "scenario_section": "13.2;13.1 is setup",
            "endpoint": "Actual conclusion of Fall1861 after completed mandatory phases including attrition",
            "union": "MO+KY+WV state control OR Confederate SW<80",
            "confederate": "MO+KY state control OR Union SW<85",
            "neither": "draw",
            "both": "unresolved official precedence; existing code blocks",
            "current_outcome": "not assessed",
            "short_scenario_17_2_applicability": "Source-profile question: general3.6 reference versus Campaign-specific17.2 heading; current implementation excludes Campaign automatic results from named1861 profile",
        },
        "findings": [
            {"severity": "documentation", "finding": "Use13.2 for1861 ending;13.1 is setup", "implementation_fix_required": False},
            {"severity": "conditional_source_question", "finding": "Do not silently transfer17.21 simultaneous-zero Union precedence into13.2 simultaneous scenario conditions", "implementation_fix_required": False},
            {"severity": "conditional_profile_question", "finding": "Record explicit17.2 applicability scope before a material short-scenario automatic-condition case; no unsupported profile change in this review", "implementation_fix_required": False},
            {"severity": "known_out_of_scope_integration_limit", "finding": "WorldState17.22 terminal and full17.3 terminal adapters remain blocked; these are not13.2 predicate requirements", "implementation_fix_required": False},
        ],
        "confirmed_implementation_blocker_for_narrow_13_2_endpoint": None,
        "limitations": [
            "Static inspection and AST checks do not execute or establish legal play, preceding phases, supply, resource or port status",
            "Source/test definitions may change after this manifest; rebind review if relevant hashes change",
            "No new balance, game-completion or test-pass claim is made",
        ],
    }
    OUTPUT.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"receipt": str(OUTPUT), "status": receipt["review_status"],
                      "static_checks_present": len(checks), "game_execution": False,
                      "tests_executed": False, "actual_outcome": "not assessed"}, indent=2))


if __name__ == "__main__":
    main()
