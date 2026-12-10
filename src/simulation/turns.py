"""Fail-closed Strategy-card and phase sequencing for simulator development.

This is the orchestration layer, not a claim that all phases/actions exist.
Unregistered game phases and unimplemented action effects raise RulesBlocked.
The actual legal-effect adapters must supply route, full event, response and
victory rules. Payment/alternation/hand conservation remain enforced here.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Any
import json
from pathlib import Path

from .state import WorldState, RulesBlocked, SIDES, _side

ROOT = Path(__file__).resolve().parents[2]
CARDS = {c["number"]: c for c in json.loads((ROOT / "data/module_cards.json").read_text())}
CAMPAIGNS = {n for n, c in CARDS.items() if "campaign" in c["title"].lower() and n in {83,84,85,86,87,88,99,121}}


def hand_size(turn: int) -> int:
    if isinstance(turn, bool) or not isinstance(turn, int) or not 1 <= turn <= 13:
        raise ValueError("Turn must be1..13")
    return min(7, turn + 3)  # Official3.2:4,5,6,then7.


def reinforcement_schedule(turn: int, scenario="1861") -> tuple[str, ...]:
    if scenario not in {"1861", "campaign"}:
        raise ValueError("Only declared1861/Campaign initial setups are supported")
    hand_size(turn)
    if turn == 1:
        return ()
    steps = ("B", "C") if turn == 3 else ("A", "B", "C")
    return tuple(f"reinforcement_{step}_{side}" for step in steps for side in SIDES) + ("general_reveal",)


POLITICAL_PHASES = ("capital_relocation", "political_pc", "political_state", "political_weariness", "attrition", "turn_end")


@dataclass(frozen=True)
class EffectReceipt:
    """Implemented effect adapter's declared scope; no permission is invented."""
    action_id: str
    rule_sections: tuple[str, ...]
    implemented: bool = True
    details: dict[str, Any] = field(default_factory=dict)

    def validate(self):
        if not self.implemented or not self.action_id or not self.rule_sections:
            raise RulesBlocked("Action/phase effects have not been implemented", subsystem="effect_handler")


@dataclass(frozen=True)
class CardAuthorization:
    """Checks that still require full game-specific legal-action code."""
    minimum_ops: int = 1
    event_legal: bool = False
    remove_on_event: bool = False
    printed_replacement_draws: int = 0
    response_window_legal: bool = False
    red_river_consequence_resolved: bool = False
    source_sections: tuple[str, ...] = ()


class TurnDriver:
    def __init__(self, state: WorldState):
        self.state = state
        self.phase_handlers: dict[str, Callable[[WorldState], EffectReceipt]] = {}

    def deal(self):
        s = self.state
        if s.game_over or s.phase != "deal":
            raise ValueError("Strategy deal occurs only at its actual phase")
        if any(s.hands.values()) or s.deck.resolving:
            raise ValueError("Previous hands/resolutions must be empty before a new turn deal")
        work = s.clone()
        work.deck.prepare_next_turn()
        dealt = {side: [] for side in SIDES}
        # Explicit reproducibility convention: alternatingUSA/CSA,USAfirst.
        for _ in range(hand_size(work.turn)):
            for side in SIDES:
                dealt[side].append(work.deck.draw_one(side))
        work.normal_round = {side: 0 for side in SIDES}
        work.strategy_round = 0
        work.current_side = None
        work.initiative_campaign = None
        work.phase = "initiative"
        work.ep_qualified_while_held = False
        work.logs.append({"kind": "strategy_deal", "turn": work.turn,
                          "hand_size": hand_size(work.turn),
                          "convention": "alternatingUSA-first; identities private to each policy"})
        work.validate()
        s.replace_with(work)
        return dealt  # Private game record, never both hands to a policy.

    def choose_first(self, side="USA", *, campaign_card: int | None = None):
        s = self.state
        _side(side)
        if s.phase != "initiative":
            raise ValueError("Initiative choice follows the Strategy deal")
        if side == "CSA":
            if campaign_card not in s.hands["CSA"] or campaign_card not in CAMPAIGNS:
                raise ValueError("Confederate first play commits an actual held CampaignEC under3.31")
        elif campaign_card is not None:
            raise ValueError("Union default initiative makes no Campaign commitment")
        s.current_side = side
        s.initiative_campaign = campaign_card if side == "CSA" else None
        s.phase = "strategy"
        s.logs.append({"kind": "initiative", "turn": s.turn, "side": side,
                       "committed_campaign": s.initiative_campaign})
        s.validate()

    def _special_eligible(self, number):
        if number == 81:
            return self.state.ep_qualified_while_held
        if number == 82:
            return self.state.sw["CSA"]["value"] >= 110 and not self.state.foreign_intervention
        return False

    def _check_card_use(self, side, number, use, auth, *, kind):
        s = self.state
        _side(side)
        if s.game_over:
            raise ValueError("An ended game receives no further card play")
        if number not in s.hands[side]:
            raise ValueError("Real Strategy card is not held by this faction")
        if number not in CARDS or use not in {"OC", "EC", "DISCARD"}:
            raise ValueError("Unknown Strategy identity/use")
        if kind == "normal":
            if s.scenario == "campaign" and not s.deck.resolving and s.sw["CSA"]["value"] <= 0:
                raise RulesBlocked("A known Campaign zero-SW ending needs its actual victory checkpoint before another normal card", subsystem="victory_checkpoint")
            if s.phase != "strategy" or s.current_side != side or s.deck.resolving:
                raise ValueError("Normal play must wait for its legal round and all response resolution")
            if s.initiative_campaign is not None and (number != s.initiative_campaign or use != "EC"):
                raise ValueError("Confederate initiative must spend its committed Campaign asEC")
            forced_richmond = side == "USA" and bool(s.event_flags.get(FORWARD_TO_RICHMOND_DUE))
            if forced_richmond and (number != 3 or use != "EC"):
                raise ValueError("4.26: the Union uses Forward to Richmond as its card play for this round")
            if not forced_richmond and 81 in s.hands[side] and self._special_eligible(81) and (number != 81 or use != "EC"):
                raise ValueError("Qualified Emancipation must be the first eligible own round")
        else:
            if s.phase != "strategy" or not s.deck.resolving:
                raise ValueError("A response requires an actual ongoing Strategy play")
            if use != "EC" or not auth.response_window_legal:
                raise ValueError("Response needs an actual legal event window")
        card = CARDS[number]
        if use == "OC" and (isinstance(auth.minimum_ops, bool) or auth.minimum_ops < 1 or card["ops"] < auth.minimum_ops):
            raise ValueError("Insufficient actual OC payment")
        if use == "EC":
            if not auth.event_legal:
                raise RulesBlocked("Full event conditions/window were not certified", subsystem="event_legality")
            if card["event_side"] not in {side, "BOTH", "Both", "Both sides", "USA/CSA"}:
                raise ValueError("Wrong faction for event")
        if use == "DISCARD" and (number in {81, 82} or (side == "USA" and number == 14)):
            raise ValueError("Official card restriction forbids voluntary discard")
        if number == 14 and side == "USA":
            if use != "OC":
                raise ValueError("Union Red River must beOC")
        if number == 81:
            eligible = self._special_eligible(81)
            if use == "EC" and not eligible:
                raise ValueError("Emancipation conditions have not qualified while held")
            if use == "OC" and (eligible or len(s.hands[side]) != 1):
                raise ValueError("Unqualified EmancipationOC is last-card-only")
        if number == 82:
            eligible = self._special_eligible(82)
            late = len(s.hands[side]) == 1 or (len(s.hands[side]) == 2 and 81 in s.hands[side])
            if use == "EC" and not eligible:
                raise ValueError("Foreign Intervention conditions have not qualified")
            if use == "OC" and (eligible or not late):
                raise ValueError("Unqualified Foreign InterventionOC uses its late-hand slot")
        if kind == "normal" and 82 in s.hands[side] and self._special_eligible(82) and \
                not (side == "USA" and s.event_flags.get(FORWARD_TO_RICHMOND_DUE)):
            late = len(s.hands[side]) == 1 or (len(s.hands[side]) == 2 and 81 in s.hands[side])
            if late and not (number == 82 and use == "EC") and not (number == 81 and self._special_eligible(81)):
                raise ValueError("Qualified Foreign Intervention cannot be deferred beyond its last legal slot")
        if auth.printed_replacement_draws:
            if kind != "response" or use != "EC" or number != 130 or side != "USA" or auth.printed_replacement_draws != 1:
                raise ValueError("Only the explicitly modeled#130 printed replacement draw is supported")

    def _apply(self, side, number, use, auth, effect, *, kind):
        self._check_card_use(side, number, use, auth, kind=kind)
        if use != "DISCARD" and effect is None:
            raise RulesBlocked("Card effects/operation have no implemented handler", subsystem="action_effect", details={"card": number, "use": use})
        before = self.state.canonical_hash()
        work = self.state.clone()
        work.deck.reserve(side, number, use, kind=kind)
        if use == "DISCARD":
            receipt = EffectReceipt(f"discard-{number}", ("4.23",))
        else:
            receipt = effect(work)
            if not isinstance(receipt, EffectReceipt):
                raise RulesBlocked("Effect handler did not return an implemented-effect receipt", subsystem="effect_handler")
            receipt.validate()
            if number == 14 and side == "USA" and use == "OC" and not auth.red_river_consequence_resolved:
                receipt.details["red_river"] = red_river_consequence(work)
        work.deck.finish(number, remove_from_game=(use == "EC" and auth.remove_on_event))
        if kind == "normal" and number == 3 and use == "EC":
            if side == "CSA" and work.event_flags.get(FORWARD_TO_RICHMOND_DUE):
                if work.game_over:
                    work.event_flags.pop(FORWARD_TO_RICHMOND_DUE)
                else:
                    # 4.26: the Union uses Forward to Richmond as its next card play.
                    work.deck.discard.remove(3)
                    work.deck.hands["USA"].append(3)
            elif side == "USA":
                work.event_flags.pop(FORWARD_TO_RICHMOND_DUE, None)
        for _ in range(auth.printed_replacement_draws):
            work.deck.draw_one(side)
        if kind == "normal":
            objective = work.objectives[side]
            remaining = objective.get("plays_remaining", 0)
            if isinstance(remaining, bool) or not isinstance(remaining, int) or not 0 <= remaining <= 2:
                raise ValueError("Stored objective clock must have0,1or2 normalplays remaining")
            if objective.get("target") and remaining > 0:
                objective["plays_remaining"] = remaining - 1
                if objective["plays_remaining"] == 0:
                    objective["target"] = None
            else:
                #An alreadyachieved/cleared/expiredobjectiveaddsnoextraeffect.
                objective["target"] = None
                objective["plays_remaining"] = 0
            work.normal_round[side] += 1
            work.strategy_round += 1
            work.initiative_campaign = None
            enemy = "CSA" if side == "USA" else "USA"
            if work.game_over:
                work.validate_terminal()
                work.current_side = None
                work.phase = "game_over"
            elif work.hands[enemy]:
                work.current_side = enemy
            elif work.hands[side]:
                work.current_side = side
            else:
                work.current_side = None
                work.phase = "capital_relocation"
        work.logs.append({"kind": kind, "side": side, "card": number, "use": use,
                          "turn": work.turn, "normal_round": work.normal_round[side],
                          "action_id": receipt.action_id, "rule_sections": list(receipt.rule_sections),
                          "effect_details": receipt.details, "before_hash": before})
        work.validate()
        self.state.replace_with(work)
        return receipt

    def play_normal(self, side, number, use, effect=None, *, authorization=None):
        return self._apply(side, number, use, authorization or CardAuthorization(), effect, kind="normal")

    def play_response(self, side, number, effect=None, *, authorization=None):
        return self._apply(side, number, "EC", authorization or CardAuthorization(), effect, kind="response")

    def register_phase(self, phase, handler):
        if phase in {"deal", "initiative", "strategy"}:
            raise ValueError("Use actual Strategy functions for that phase")
        self.phase_handlers[phase] = handler

    def advance_phase(self):
        s = self.state
        if s.game_over:
            raise ValueError("An ended game receives no further phase")
        if s.phase in {"deal", "initiative", "strategy"}:
            raise RulesBlocked("Strategy procedure needs its actual card/initiative action", subsystem="phase_driver", details={"phase": s.phase})
        handler = self.phase_handlers.get(s.phase)
        if handler is None:
            raise RulesBlocked("Required phase handler is not implemented", subsystem="phase_driver", details={"phase": s.phase, "turn": s.turn})
        work = s.clone()
        phase = s.phase
        receipt = handler(work)
        if not isinstance(receipt, EffectReceipt):
            raise RulesBlocked("Phase needs an implemented-effect receipt", subsystem="phase_driver")
        receipt.validate()
        if not work.game_over:
            if phase in POLITICAL_PHASES:
                index = POLITICAL_PHASES.index(phase)
                if index < len(POLITICAL_PHASES) - 1:
                    work.phase = POLITICAL_PHASES[index + 1]
                else:
                    if work.scenario == "1861" and work.turn == 3:
                        raise RulesBlocked("1861 final victory adjudication has not ended the scenario", subsystem="victory")
                    if work.turn == 13:
                        raise RulesBlocked("Campaign final victory adjudication has not ended the game", subsystem="victory")
                    work.turn += 1
                    work.phase = reinforcement_schedule(work.turn, work.scenario)[0]
            elif phase in reinforcement_schedule(work.turn, work.scenario):
                order = reinforcement_schedule(work.turn, work.scenario)
                index = order.index(phase)
                work.phase = order[index + 1] if index < len(order) - 1 else "deal"
            else:
                raise RulesBlocked("Unknown required phase", subsystem="phase_driver", details={"phase": phase})
        if work.game_over:
            work.validate_terminal()
            work.current_side = None
            work.phase = "game_over"
        work.logs.append({"kind": "phase_complete", "turn": work.turn, "phase": phase,
                          "rule_sections": list(receipt.rule_sections), "effect_details": receipt.details})
        work.validate()
        s.replace_with(work)
        return receipt


FORWARD_TO_RICHMOND_DUE = "forward_to_richmond_due"   # events_richmond.DUE
GRAND_ECORE = "Grand Ecore"
_GRAND_ECORE_AREA = None


def red_river_area():
    """Grand Ecore and every space connected to it (land or river)."""
    global _GRAND_ECORE_AREA
    if _GRAND_ECORE_AREA is None:
        from .graph import MapGraph
        graph = MapGraph.load()
        names = {GRAND_ECORE}
        for mode in ("land", "river"):
            names |= {n for n, _e in graph.structural_neighbors(GRAND_ECORE, mode=mode, turn=13,
                                                                ordinary_strategy_round=False)}
        _GRAND_ECORE_AREA = frozenset(names)
    return _GRAND_ECORE_AREA


def red_river_consequence(work):
    """#14 at the conclusion of the card play.

    A Union SP on or adjacent to Grand Ecore: each such space holding a Union
    SP is converted, no LOC needed (ruling 28: the card's "objective spaces"
    are Grand Ecore and its adjacent spaces). Otherwise the Union loses 5 SW.
    """
    def union_sp(n):
        return work.spaces[n].infantry["USA"] or any(work.cavalry[c]["side"] == "USA" for c in work.spaces[n].cavalry)
    occupied = sorted(n for n in red_river_area() if n in work.spaces and union_sp(n))
    transactions, converted = [], []
    if not occupied:
        from .phases import _sw
        _sw(work, "USA", -5, "Red River Campaign: no Union SP on or adjacent to Grand Ecore", transactions)
    for n in occupied:
        s = work.spaces[n]
        if s.control == "USA" or s.infantry["CSA"] or s.fort == "CSA" or s.coastal_fort:
            continue
        s.pc = None if s.home_side == "USA" else "USA"
        converted.append(n)
    return {"union_sp_on_or_adjacent": bool(occupied), "converted": converted, "sw_transactions": transactions}


def record_union_battle_victory_while_ep_held(state: WorldState, *, total_prebattle_sp: int, winner: str):
    """Only an actual resolved qualifying victory may call this hook (4.41)."""
    if winner not in SIDES or isinstance(total_prebattle_sp, bool) or total_prebattle_sp < 0:
        raise ValueError("Supply actual winner and total prebattle SP")
    if winner == "USA" and total_prebattle_sp >= 6 and any(81 in h for h in state.hands.values()):
        state.ep_qualified_while_held = True
