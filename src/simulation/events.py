"""Fail-closed event-effect preparation for a developing full-game simulator.

This module does NOT make a complete For the People rules engine. It prepares
only listed normal-round event effects, without consuming a card, advancing a
round, or deciding victory. TurnDriver must authorize the real card/timing and
commit the returned effect atomically with its real discard/removal. Unsupported
cards/branches stop the run; they never silently become OC or a no-op.

Inputs can be WorldState.public_view(side). The other hand and future Strategy
order are neither required nor read. #116 randomness is deferred until after the
choice: preparing its event never takes a die result as strategic information.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Mapping, Sequence
import hashlib
import json

from src.phase_math import StrategicWill, apply_gain, apply_loss

ROOT = Path(__file__).resolve().parents[2]


class EventError(ValueError):
    """A supplied card/use or event-specific state is invalid."""


class UnsupportedEvent(EventError):
    """Required effect/branch is not implemented or its ruling is unresolved."""


@dataclass(frozen=True)
class EffectPlan:
    card_number: int
    side: str
    disposition: str
    effects: tuple[dict[str, Any], ...]
    requirements: tuple[dict[str, Any], ...]
    pending_randomness: dict[str, Any] | None = None
    resolution: dict[str, Any] | None = None
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# These are original executable descriptions, not copied card prose.
# Each tuple is (affected faction, ordinary SW delta).
FIXED_SW = {
    12: ("USA", -3), 18: ("CSA", -2), 32: ("CSA", 3),
    48: ("CSA", 3), 49: ("USA", -2), 50: ("USA", -1),
    52: ("CSA", 5), 62: ("USA", -2), 64: ("USA", 1),
    77: ("USA", -5), 90: ("USA", -2), 91: ("CSA", 1),
    97: ("CSA", 3), 108: ("CSA", -2), 110: ("USA", 3),
}
BLOCKADE_PLUS = frozenset({63, 68, 98, 127})
AMPHIBIOUS_PLUS = frozenset({67, 70, 72})
CHOICE_NAVAL = frozenset({69, 71})
PARTIAL_IDS = frozenset({2, 26, 116, 123, 129})
PREPARED_IDS = frozenset(FIXED_SW) | BLOCKADE_PLUS | AMPHIBIOUS_PLUS | CHOICE_NAVAL | PARTIAL_IDS | {45, 120, 128}


def _cards() -> dict[int, dict[str, Any]]:
    return {x["number"]: x for x in json.loads((ROOT / "data/module_cards.json").read_text())}


def _integer(value: Any, name: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise EventError(f"{name} must be an integer >= {minimum}")
    return value


def _card(card_number: int, side: str, own_hand: Sequence[int], *, event: bool) -> dict[str, Any]:
    _integer(card_number, "card number", minimum=1)
    if side not in {"USA", "CSA"}:
        raise EventError("Unknown faction")
    if len(set(own_hand)) != len(own_hand):
        raise EventError("A real Strategy identity cannot occur twice in one hand")
    cards = _cards()
    for number in own_hand:
        if isinstance(number, bool) or number not in cards:
            raise EventError("Own hand contains an unknown real Strategy card")
    if card_number not in cards or card_number not in own_hand:
        raise EventError("Event card is not actually held")
    card = cards[card_number]
    if event and card["event_side"].upper() not in {side, "BOTH"}:
        raise EventError("The faction cannot use this enemy event")
    return card


def ordinary_oc_event_effects(card_number: int, side: str, own_hand: Sequence[int]) -> tuple:
    """Ordinary OC use fires no event. This is not OC-action authorization.

    Union #14 and either faction's #81/#82 require special card/timing handling
    in the turn driver and are refused here. Confederate #14 is ordinary enemy OC.
    """
    _card(card_number, side, own_hand, event=False)
    if card_number in {81, 82} or (card_number == 14 and side == "USA"):
        raise UnsupportedEvent("Special/Union Red River OC consequences require the turn driver")
    return ()


def _value(state: Mapping[str, Any], path: Sequence[str]) -> Any:
    value: Any = state
    for key in path:
        if not isinstance(value, Mapping) or key not in value:
            raise EventError("Required public field is absent: " + ".".join(path))
        value = value[key]
    return value


def prepare_event(card_number: int, side: str, public_state: Mapping[str, Any],
                  own_hand: Sequence[int], choices: Mapping[str, Any] | None = None) -> EffectPlan:
    """Prepare a supported event-specific effect; mutate nothing.

    Public phase/current_side are checked here. Mandatory competing events,
    paid-card reservation, event removal, round accounting and victory remain
    TurnDriver responsibilities. A plan is not permission to bypass those.
    #2 requires explicit branch='sw'; #69/#71 branch='blockade'/'amphibious'.
    Unsupported alternative branches always raise instead of being ignored.
    """
    card = _card(card_number, side, own_hand, event=True)
    if "own_hand" in public_state and set(public_state["own_hand"]) != set(own_hand):
        raise EventError("Supplied hand disagrees with the actor's public-view own hand")
    choices = {} if choices is None else dict(choices)
    if any(k in choices for k in ("die", "roll", "die_result")):
        raise EventError("Do not reveal an event die result before choosing the event")
    allowed_choices = {"branch"} if card_number in {2, 69, 71} else set()
    if set(choices) - allowed_choices:
        raise EventError("Unknown or unsupported event choice; no requested branch may be silently ignored")
    if _value(public_state, ("phase",)) != "strategy":
        raise EventError("This handler is only for a normal Strategy round")
    if _value(public_state, ("current_side",)) != side:
        raise EventError("Event is not in this faction's normal Strategy round")
    if card_number not in PREPARED_IDS:
        raise UnsupportedEvent(f"Card {card_number} event has no complete effect builder")
    requirements: list[dict[str, Any]] = []
    effects: list[dict[str, Any]] = []
    notes: list[str] = ["TurnDriver must authorize mandatory timing, consume the real card and apply disposition; no free action or replacement is granted."]
    pending = None

    def read(path: tuple[str, ...]) -> Any:
        value = deepcopy(_value(public_state, path))
        if not any(r["path"] == list(path) for r in requirements):
            requirements.append({"path": list(path), "equals": value})
        return value

    read(("phase",)); read(("current_side",))

    def sw(affected: str, delta: int) -> None:
        before = read(("sw", affected))
        if not isinstance(before, Mapping) or set(before) != {"value", "direction"}:
            raise EventError("SW state requires exact value/direction fields")
        original = StrategicWill(**before)
        after = apply_gain(original, delta) if delta >= 0 else apply_loss(original, -delta)
        effects.append({"kind": "set_sw", "side": affected, "before": before,
                        "after": asdict(after), "ordinary_delta": delta})

    def track(name: str, delta: int) -> None:
        before = _integer(read((name,)), name)
        after = before + delta
        if name == "blockade":
            fi = read(("foreign_intervention",))
            if not isinstance(fi, bool):
                raise EventError("Foreign Intervention status must be known")
            cap = 4 if fi else 5
            if before > cap:
                raise EventError("Existing blockade violates its actual cap")
            after = max(0, min(cap, after))
        elif name == "amphibious" and after < 0:
            # Settled ruling: the Amphibious Assault modifier starts at zero
            # (6.41) and has no negative values, so a reduction at zero has no
            # effect.
            after = 0
        effects.append({"kind": "set_track", "track": name, "before": before,
                        "after": after, "requested_delta": delta})

    if card_number in FIXED_SW:
        sw(*FIXED_SW[card_number])
    elif card_number == 2:
        if choices.get("branch") != "sw":
            raise UnsupportedEvent("Copperheads Ohio-PC branch requires complete PC legality/effects")
        sw("USA", -2)
    elif card_number == 26:
        if side != "USA":
            raise UnsupportedEvent("Cotton is King Confederate port reinforcements are not implemented")
        sw("CSA", -2)
    elif card_number == 45:
        blockade = _integer(read(("blockade",)), "blockade")
        fi = read(("foreign_intervention",))
        if not isinstance(fi, bool) or blockade > (4 if fi else 5):
            raise EventError("Existing blockade violates its actual cap")
        sw("CSA", -blockade)
    elif card_number == 120:
        sw("USA", 1 if side == "USA" else -1)
    elif card_number == 123:
        if side != "USA":
            raise UnsupportedEvent("Quantrill Confederate Missouri-PC branch is not implemented")
        sw("USA", 1)
    elif card_number in BLOCKADE_PLUS:
        track("blockade", 1)
    elif card_number == 128:
        track("blockade", -1)
    elif card_number in AMPHIBIOUS_PLUS:
        track("amphibious", 2)
    elif card_number in CHOICE_NAVAL:
        branch = choices.get("branch")
        if branch == "blockade":
            track("blockade", 1)
        elif branch == "amphibious":
            track("amphibious", 2)
        else:
            raise EventError("Choose exactly one printed naval-program alternative")
    elif card_number == 129:
        track("amphibious", -1)
    elif card_number == 116:
        before = _integer(read(("amphibious",)), "amphibious")
        if before == 0:
            # Same ruling: no reduction below zero, so no die is needed.
            notes.append("Amphibious modifier already zero: no effect (settled ruling, 6.41).")
        else:
            pending = {"kind": "d6_gt_amphibious", "track_before": before}
            notes.append("Generate the one die only after committing to this event; use resolve_event_roll.")
    disposition = "removed" if card["event_disposition_prototype"] == "Card Removed" else "discard"
    return EffectPlan(card_number, side, disposition, tuple(effects), tuple(requirements), pending,
                      notes=tuple(notes))


def resolve_event_roll(plan: EffectPlan, die: int) -> EffectPlan:
    """Resolve #116's one real d6 after event selection, without state mutation."""
    _integer(die, "event die", minimum=1)
    if die > 6:
        raise EventError("Event die must be 1..6")
    if plan.card_number != 116 or plan.pending_randomness is None:
        raise EventError("This plan has no unresolved event die")
    before = plan.pending_randomness["track_before"]
    after = before - 1 if die > before else before
    effects = plan.effects + ({"kind": "set_track", "track": "amphibious",
                             "before": before, "after": after,
                             "requested_delta": -1 if die > before else 0},)
    return replace(plan, effects=effects, pending_randomness=None,
                   resolution={"die": die, "test": "greater_than_current_amphibious",
                               "threshold": before, "reduced": die > before})


def apply_prepared_event(public_state: Mapping[str, Any], plan: EffectPlan) -> dict[str, Any]:
    """Return an atomic copied state for supported prepared effects only.

    This helper never consumes a card, awards an activation or declares victory.
    WorldState/TurnDriver integration must commit it with correct bookkeeping.
    All touched inputs are checked against the prepared values before any write.
    """
    if plan.pending_randomness is not None:
        raise EventError("Resolve event randomness after selection before applying effects")
    for requirement in plan.requirements:
        if _value(public_state, requirement["path"]) != requirement["equals"]:
            raise EventError("Prepared event is stale; recompute from the actual state")
    result = deepcopy(dict(public_state))
    for effect in plan.effects:
        if effect["kind"] == "set_sw":
            result["sw"][effect["side"]] = deepcopy(effect["after"])
        elif effect["kind"] == "set_track":
            result[effect["track"]] = effect["after"]
        else:
            raise UnsupportedEvent("Unknown effect operation; atomic application refused")
    return result


BLOCKED_FAMILIES = {
    "attrition_or_cancel": "Needs real activation-window interrupt OR complete attrition/forage/Army-removal effects.",
    "forced_march": "Needs compelled Army movement, opponent blind discard and special next-round accounting.",
    "enemy_leader_loss": "Needs eligible subordinate selection, blind identity/d6 casualty, leader return and Army hierarchy.",
    "enemy_sp_loss": "Needs exact legal infantry victims, geographic rules and general/Army removal consequences.",
    "cavalry_loss": "Needs brigade identity, casualty d6, SP removal and general/Army consequences.",
    "movement_limit": "Needs active movement-window/cost accounting and Campaign component state.",
    "automatic_interception": "Needs graph/range/whole-force interception and resulting battle timing.",
    "reinforcement": "Needs event-specific state/LOC/geography/caps and enemy-occupation validation.",
    "pc": "Needs full target metadata, actual event geography, protected-space limits and immediate effects.",
    "remove_pc": "Needs actual target ownership/occupation/range and resulting LOC/state effects.",
    "forced_oc": "Union compulsory OC, Grand Ecore end-movement test and unique removal need action driver.",
    "cavalry_pc": "Needs real brigade/range route and event-PC exclusions; no free PC placement.",
    "reinforcement_ports": "Needs open-port and geographic/capacity eligibility plus excess-loss accounting.",
    "leaderless_corps_move": "Needs event-granted Corps movement without invented general and all normal responses.",
    "reinforcement_states": "Needs LOC, controlled-state, Pro-Union and per-state destination checks.",
    "forts": "Needs real fort pool, LOC, space eligibility and deferred counter return accounting.",
    "random_hand_loss": "Needs blind real-hand removal and immediate Special Event discard triggers.",
    "reinforcement_or_battle": "Needs branch-specific legal St Louis placement or Confederate battle-start modifier.",
    "elite": "Needs real elite counter pool, eligible Army and later battle loss effects.",
    "enemy_sp_loss_opponent_selects": "Needs the affected faction's legal infantry choices and Army/general consequences.",
    "remove_pc_both": "Needs Kentucky enemy removals plus compulsory own marker removal and state/LOC effects.",
    "naval_defense": "Needs actual naval weapon inventory, friendly port target and future battle/guns effects.",
    "ironclad": "Needs real ironclad capacity, port eligibility and graph naval-control effects.",
    "naval_move": "Needs complete sea/river/guns/force/action/battle/control movement engine.",
    "remove_ironclad": "Needs actual ironclad selection/removal and recalculated naval control/LOC.",
    "blockade_and_optional_pc": "Must execute both track increase and actual St Philip-Jackson SP/ironclad/PC exception.",
    "own_command": "Needs exact relief/promotion costs and general eligibility; #78 scope also remains unresolved.",
    "own_command_or_concentration": "Needs complete command alternative or compulsory concentration-attack sequence.",
    "reinforcement_with_sw_cost": "Needs actual single legal SP placement plus ordinary SW loss in same event.",
    "special_emancipation": "Needs held-card qualifying battle history, first-opportunity timing, SP/SW and reshuffle effects.",
    "special_foreign_intervention": "Needs threshold/late-slot timing, permanent reinforcement/blockade changes and reshuffle.",
    "major_campaign": "Needs distinct real-component activations, cancellation history and special Army-naval costs.",
    "minor_campaign": "Needs distinct real-component activations, cancellation history and special Army-naval costs.",
    "activation_cancel": "Needs actual enemy activation window, strategy-rating eligibility and preserved next normal round.",
    "pc_baltimore": "Needs exact vacant Baltimore and event-PC legality definition.",
    "concentration_attack": "Needs real rail transfers, receiving general and compulsory attempted attack/casualty exception.",
    "concentration_or_interception": "Needs complete concentration/attack OR two-space actual interception branch.",
    "battle_or_cavalry_pc": "Needs branch-specific Army cavalry battle restrictions or actual cavalry-PC range.",
    "special_cavalry_pc": "Needs Wilson range/NE Alabama exception and real resource/port destruction effects.",
    "naval_cancel": "Needs current 3OC naval initiation and interrupt timing; cannot cancel event naval move.",
    "forts_two_modes": "Needs actual Union capital/range, optional counts and real fort counter availability.",
    "coastal_fort_retake": "Needs actual associated-port SP transfer, empty enemy fort and immediate control/SW.",
    "special_port_reinforcement": "Needs Florida/St Marks control, permanent new port, actual SP and optional fort placement.",
    "enemy_army_relocation": "Needs two real Virginia Armies, Confederate-owned choice and legal western relocation.",
    "attrition": "Needs complete selected-force attrition/forage and resulting Army/general/SW effects.",
    "permanent_supply_denial": "Needs all three actual Union infantry occupations and durable special supply markers.",
    "siege_battle_card": "Needs battle-start fort condition, DRM cancellation and exactly one actual Strategy replacement draw.",
}


def event_coverage() -> dict[str, Any]:
    """Which adapter executes each card's normal-round event, across the engine."""
    from .board_events import BOARD_EVENT_IDS
    from .events_more import RESPONSE_ONLY_IDS, PARTIAL_BRANCHES
    from .events_moves import CONCENTRATION
    from .military import LEADERLESS_CORPS_EVENTS
    from .turns import CAMPAIGNS
    from .autoplay_functions import NAVAL_EC_CARDS
    cards = _cards()
    policies = {x["number"]: x for x in json.loads((ROOT / "data/event_policy.json").read_text())["cards"]}
    rows = []
    for number, card in sorted(cards.items()):
        family = policies[number]["event_family"]
        if number in CAMPAIGNS:
            status, reason = "campaign_adapter", "campaign_live plays the Campaign's land and naval activations."
        elif number in NAVAL_EC_CARDS:
            status, reason = "naval_event_adapter", "naval_actions plays the naval move this event buys."
        elif number in RESPONSE_ONLY_IDS:
            status, reason = "response_only", "No normal-round event; responses.py plays it in its window."
        elif number in CONCENTRATION and number not in BOARD_EVENT_IDS:
            status, reason = "normal_event_adapter", "events_moves plays the rail concentration and its compulsory attack; responses.py the interception branch."
        elif number == 14:
            status, reason = "normal_event_adapter", "turns.py: the Union must play it as OC; red_river_consequence applies the Grand Ecore test (-5 SW) and the card is removed."
        elif number == 3:
            status, reason = "normal_event_adapter", "events_richmond plays the Union Army move; events_more the Confederate random discard and the forced Union play (4.26)."
        elif number in LEADERLESS_CORPS_EVENTS:
            status, reason = "normal_event_adapter", "military.prepare_event_corps_move plays the leaderless Corps move."
        elif number in PARTIAL_BRANCHES:
            status, reason = "partial", "Not yet executable: " + PARTIAL_BRANCHES[number]
        elif number in BOARD_EVENT_IDS or number in PREPARED_IDS:
            status, reason = "normal_event_adapter", "events.py, board_events.py or events_more.py prepares and plays every printed branch."
        else:
            status = "blocked"
            reason = BLOCKED_FAMILIES.get(family, "No complete event-specific execution path is implemented.")
        rows.append({"number": number, "title": card["title"], "family": family,
                     "status": status, "reason": reason,
                     "source_face_sha256": card["image_sha256"],
                     "event_disposition": "removed" if card["event_disposition_prototype"] == "Card Removed" else "discard"})
    statuses = ("normal_event_adapter", "naval_event_adapter", "campaign_adapter", "response_only", "partial", "blocked")
    return {"schema": 2, "scope": "Normal-round event coverage across the engine's adapters",
            "normal_phase": "strategy",
            "counts": {status: sum(r["status"] == status for r in rows) for status in statuses},
            "source_card_list": "GMT 2006 card list (FtPcards2006), as read for this engine",
            "source_rules_url": "https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf",
            "events": rows}


if __name__ == "__main__":
    path = ROOT / "data/simulation/event_coverage.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    result = event_coverage()
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"path": str(path), "counts": result["counts"], "full_games": 0}))
