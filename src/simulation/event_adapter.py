"""Atomic integration of supported normal event effects with actual card play.

This adapter supplies no movement/OC executor, interrupts, Special Events or
Campaign-card activations. It handles only the Campaign17.21 immediate CSA-SW
ending after a supported normal event. All other victory/phase gates remain
outside this bounded adapter; unsupported effects never become a pass.
"""
from __future__ import annotations
from copy import deepcopy
from typing import Any, Mapping
import json
from pathlib import Path
import random

from .events import EffectPlan, apply_prepared_event, prepare_event, resolve_event_roll
from .state import RulesBlocked, WorldState
from .turns import CardAuthorization, EffectReceipt, TurnDriver
from .victory import campaign_checkpoint

ROOT = Path(__file__).resolve().parents[2]


def _sections(plan: EffectPlan) -> tuple[str, ...]:
    sections = ["4.21", f"Strategy card {plan.card_number}"]
    if any(e["kind"] == "set_sw" for e in plan.effects):
        sections.append("12.4")
    if any(e.get("track") == "blockade" for e in plan.effects):
        sections.append("10.53")
    if any(e.get("track") == "amphibious" for e in plan.effects) or plan.card_number == 116:
        sections.append("6.41")
    return tuple(sections)


def play_normal_event(driver: TurnDriver, side: str, card_number: int,
                      choices: Mapping[str, Any] | None = None, *, use: str = "EC") -> EffectReceipt:
    """Commit exactly one actual supported normal EC through TurnDriver.

    Preparation sees the actual pre-payment hand and public board, never the
    future die or opposing identities. The driver checks mandatory precedence,
    reserves the actual card in a cloned work state, and calls the effect below.
    Only then can #116 draw its one d6 from that work state's seeded dice stream.
    Any error leaves the original board, card zones, logs and RNG untouched.

    Success is bounded event execution. In a Campaign it checks the real17.21
    immediate CSA-SW ending. A short1861 scenario retains its actual13.2 end-turn
    scoring; other phase/resource/victory gates remain a complete-runner duty.
    """
    if use != "EC":
        raise RulesBlocked("This adapter has no implemented OC/discard action executor",
                           subsystem="normal_event_adapter", details={"card": card_number, "use": use})
    state = driver.state
    if state.game_over:
        raise RulesBlocked("An ended game cannot play another event", subsystem="ended_game")
    state.validate()
    if state.scenario == "campaign" and state.sw["CSA"]["value"] <= 0:
        raise RulesBlocked("An existing immediate Campaign ending must be adjudicated before another card",
                           subsystem="victory_checkpoint", details={"rule": "17.21", "checkpoint": "instant"})
    # Own hand is captured before TurnDriver moves its paid card to resolving.
    plan = prepare_event(card_number, side, state.public_view(side),
                         tuple(state.hands[side]), choices)
    cards = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
    source_face = cards[card_number]["image_sha256"]

    def effect(work: WorldState) -> EffectReceipt:
        resolved = plan
        if resolved.pending_randomness is not None:
            if work.dice_rng_state is None:
                raise RulesBlocked("The actual event die has no seeded game RNG",
                                   subsystem="event_randomness", details={"card": card_number})
            rng = random.Random()
            rng.setstate(work.dice_rng_state)
            die = rng.randint(1, 6)
            # This happens exclusively inside the driver's uncommitted clone.
            work.dice_rng_state = rng.getstate()
            resolved = resolve_event_roll(resolved, die)
        # The paid card is now resolving, so own_hand is smaller. Requirements
        # bind event inputs/phase/actor, not the pre-payment hand's old length.
        updated = apply_prepared_event(work.public_view(side), resolved)
        work.sw = deepcopy(updated["sw"])
        work.blockade = updated["blockade"]
        work.amphibious = updated["amphibious"]
        sections = list(_sections(resolved))
        if work.scenario == "campaign":
            # The supported effects cannot destroy resources or change port PC;
            # resource/port17.22 is neither guessed nor scored from unknown data.
            score = campaign_checkpoint(work.sw["USA"]["value"], work.sw["CSA"]["value"],
                                        turn=work.turn, checkpoint="instant")
            sections.append("17.21")
            checkpoint_status = "campaign_17.21_instant_sw_checked"
            if score.winner is not None:
                work.game_over = True
                work.result = {"winner": score.winner, "rule": score.source,
                               "checkpoint": "after_effect", "reason": score.reason}
                checkpoint_status = "campaign_17.21_instant_sw_terminal"
        else:
            #13.2 ends the named short scenario only after completed Fall1861.
            checkpoint_status = "1861_13.2_end_turn_scoring_pending"
        return EffectReceipt(
            action_id=f"normal-event-{card_number}",
            rule_sections=tuple(sections),
            details={"adapter": "supported_normal_event_v1", "event_plan": resolved.to_dict(),
                     "source_face_sha256": source_face,
                     "card_disposition": resolved.disposition,
                     "checkpoint_status": checkpoint_status,
                     "terminal_result": deepcopy(work.result) if work.game_over else None,
                     "scope": "One paid normal event and Campaign instant SW check; no OC movement, response, Campaign-card or complete-game claim"},
        )

    return driver.play_normal(
        side, card_number, "EC", effect,
        authorization=CardAuthorization(event_legal=True,
            remove_on_event=plan.disposition == "removed",
            printed_replacement_draws=0,
            source_sections=_sections(plan)),
    )
