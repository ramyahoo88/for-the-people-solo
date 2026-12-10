"""Paid normal naval movements with actual routes, guns, responses and battle.

Ordinary Union 3 OC, Confederate 1 SP any OC, Foote/Porter EC, Farragut EC,
Strategy Board EC, one already-paid ordinary Campaign naval activation and the
6.15 Army-size naval move (which consumes a whole Campaign) are supported.
Every response/interception/battle choice remains an explicit live dependency.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import random

from .state import WorldState, RulesBlocked, copy_context
from .graph import MapGraph
from .naval import NavalResolver, NavalRouteResult
from .turns import (TurnDriver, CardAuthorization, EffectReceipt, CARDS, CAMPAIGNS,
                    record_union_battle_victory_while_ep_held)


@dataclass(frozen=True)
class NavalPlan:
    side: str
    card_number: int
    use: str
    origin: str
    destination: str
    infantry: int
    general: str | None
    cavalry: str | None
    route: NavalRouteResult
    requested_path: tuple[str, ...] | None
    pre_state_hash: str
    reserved_state_hash: str
    graph_hash: str
    guns_bonus: int = 0
    assault_bonus: int = 0

    def formation(self):
        generals = (self.general,) if self.general is not None else ()
        if self.cavalry and self.infantry:
            # Ruling: infantry sailing with a Cavalry Brigade (whose general is
            # the force's one general, 6.11) have the default commander (5.28);
            # the Cavalry General commands only his Brigade.
            return {"side": self.side, "kind": "CORPS", "space": self.origin,
                    "infantry": self.infantry, "generals": generals, "cavalry": (self.cavalry,),
                    "army": None, "commander": None, "elite": 0, "leaderless": True}
        return {"side": self.side, "kind": "CAVALRY" if self.cavalry and not self.infantry
                else "CORPS" if self.general else "DIVISION", "space": self.origin,
                "infantry": self.infantry, "generals": generals,
                "cavalry": (self.cavalry,) if self.cavalry else (),
                "army": None, "commander": self.general, "elite": 0}


@dataclass(frozen=True)
class CampaignNavalPlan(NavalPlan):
    """A distinct already-paid plan; normal NavalPlan serialization is stable."""
    campaign_activation: bool = True


# 6.15 Army-size naval movement (Campaign only; consumes the whole Campaign).
PENINSULA = ("Washington, DC", "Acquia Creek", "Urbanna", "Fort Monroe")
PENINSULA_COMMANDERS = frozenset({"McClellan", "Grant", "Sherman"})
RIVERINE_COMMANDERS = frozenset({"Grant", "Sherman"})


@dataclass(frozen=True)
class SpecialArmyNavalPlan(CampaignNavalPlan):
    """6.15: a whole Army moves by sea among the four Peninsula spaces (a), or a
    Grant/Sherman Army of at most 9 SP makes a riverine move (b)."""
    army: str | None = None
    commander: str | None = None
    generals: tuple[str, ...] = ()
    cavalry_units: tuple[str, ...] = ()
    elite: int = 0
    branch: str = ""
    special_army_naval: bool = True

    def formation(self):
        return {"side": self.side, "kind": "ARMY", "space": self.origin, "infantry": self.infantry,
                "generals": tuple(self.generals), "cavalry": tuple(self.cavalry_units),
                "army": self.army, "commander": self.commander, "elite": self.elite}


def _graph_hash(graph):
    if hasattr(graph, 'content_hash'):
        return graph.content_hash()
    return sha256(json.dumps({'nodes': graph.nodes, 'edges': graph.edges},
                             sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _sp(state, side, name):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]["sp"] for c in s.cavalry
                                 if state.cavalry[c]["side"] == side)


def _source_legal(state, side, origin, infantry, general, cavalry):
    s = state.spaces[origin]
    moving_sp = infantry + int(cavalry is not None)
    remaining = _sp(state, side, origin) - moving_sp
    remaining_generals = [g for g in s.generals if state.generals[g]["side"] == side and g != general]
    if s.army:
        a = state.armies[s.army]
        if a["side"] != side:
            raise ValueError("Enemy Army cannot originate the moving force")
        if general:
            #Cavalry generals have no political rating and are not candidates
            #for the regular second-in-command protected by5.36.
            others = [g for g in s.generals if g != a["commander"]
                      and not state.generals[g]['cavalry']]
            highest = max((state.generals[g]["political"] for g in others), default=None)
            protected = [g for g in others if state.generals[g]["political"] == highest]
            # The existing declared second-in-command resolves a tied choice;
            # otherwise any other highest general can remain to satisfy5.36.
            second = a.get("second_in_command")
            if general == a["commander"] or general == second or (general in protected and len(protected) == 1):
                raise ValueError("5.36 forbids detaching the Army commander or required second-in-command")
        if remaining == 0:
            return "eliminate_army"   # 5.36: the move eliminates the Army (executed at activation)
        if len(remaining_generals) > remaining + 3:
            raise ValueError("Naval departure would violate the source Army's actual5.29 support floor")
    else:
        if remaining == 0 and remaining_generals and not (s.fort == side or s.coastal_fort):
            raise ValueError("An inactive source general may not be stranded without SP or fort")
        if len(remaining_generals) > remaining + 1:
            raise ValueError("Naval departure violates actual source general density")


def _prepare_naval_move(state: WorldState, graph: MapGraph, side: str, card_number: int,
                       origin: str, destination: str, infantry: int, *,
                       general: str | None = None, cavalry: str | None = None,
                       use: str = "OC", path=None, _campaign=False) -> NavalPlan:
    state.validate()
    if _campaign:
        if side not in {"USA", "CSA"} or card_number not in CAMPAIGNS or use != "EC":
            raise ValueError("Campaign naval activation requires an actual Campaign EC and faction")
        if state.phase != "strategy" or state.current_side != side or state.game_over:
            raise ValueError("Campaign naval activation needs its real acting side and phase")
        outer = [x for x in state.deck.resolving if x.get("kind") == "normal"]
        if len(outer) != 1 or any(outer[0][key] != value for key, value in
                                  (("card", card_number), ("side", side), ("use", "EC"))):
            raise ValueError("Campaign naval activation requires its unique actual already-reserved outer EC")
        if CARDS[card_number]["event_side"] not in {side, "BOTH"}:
            raise ValueError("This faction cannot play the actual Campaign event")
    else:
        if side not in {"USA", "CSA"} or card_number not in state.hands[side]:
            raise ValueError("Real faction and held Strategy card required")
        if state.phase != "strategy" or state.current_side != side or state.deck.resolving or state.game_over:
            raise ValueError("Naval move requires its actual normal Strategy play")
    if use not in {"OC", "EC"}:
        raise ValueError("Naval activation is an actual OC or supported EC")
    bonus = 0
    if use == "EC" and not _campaign:
        # Strategy Board is four identical cards (#93-96, 2006 card list);
        # Farragut (#59) adds +2 to running the guns and its route exceptions.
        if side != "USA" or card_number not in {57, 58, 59, 93, 94, 95, 96}:
            raise RulesBlocked("Naval event needs its complete actual printed exceptions/effects",
                               subsystem="naval_event", details={"card": card_number})
        bonus = 2 if card_number in {57, 58} else 0
    elif use == "OC" and side == "USA" and CARDS[card_number]["ops"] != 3:
        raise ValueError("Ordinary Union naval movement costs a real3OC")
    if origin not in state.spaces or destination not in state.spaces:
        raise ValueError("Actual named port endpoints required")
    if type(infantry) is not int or infantry < 0:
        raise ValueError("Actual nonnegative infantry quantity required")
    s = state.spaces[origin]
    if s.infantry[side] < infantry:
        raise ValueError("Moving infantry must exist at the actual origin")
    d = state.spaces[destination]
    if side == "CSA" and d.coastal_fort and destination != "Fort Monroe":
        # 6.83: never more than one Confederate SP in a coastal fort.
        present = d.infantry["CSA"] + sum(state.cavalry[c]["side"] == "CSA" for c in d.cavalry)
        if present + infantry + (1 if cavalry is not None else 0) > 1:
            raise ValueError("6.83: a coastal fort holds at most one Confederate SP")
    if cavalry is not None:
        if cavalry not in s.cavalry or state.cavalry[cavalry]["side"] != side:
            raise ValueError("Actual source cavalry identity required")
        if general is None:
            general = state.cavalry[cavalry].get("general", cavalry)
        if general != state.cavalry[cavalry].get("general", cavalry):
            raise ValueError("Naval cavalry consumes the one actual accompanying general slot")
        if infantry and side != "USA":
            raise ValueError("Confederate riverine movement is exactly one infantry and no general")
    if general is not None:
        if general not in s.generals or state.generals[general]["side"] != side:
            raise ValueError("Actual source general identity required")
        if state.generals[general]["cavalry"] and cavalry is None:
            raise ValueError("Cavalry general cannot travel apart from its Brigade")
    total = infantry + int(cavalry is not None)
    if side == "USA":
        if not 1 <= total <= 3:
            raise ValueError("Ordinary Union naval force is1-3SP plus at mostone general")
    elif total != 1 or infantry != 1 or general is not None or cavalry is not None:
        raise ValueError("Confederate riverine movement is exactlyone infantry and no general")
    _source_legal(state, side, origin, infantry, general, cavalry)
    requested = None
    if path is not None:
        if isinstance(path, (str, bytes, set, frozenset)):
            raise ValueError("A route is an ordered actual port sequence")
        requested = tuple(path)
    farragut = use == "EC" and not _campaign and card_number == 59
    route = NavalResolver(state, graph).assess_route(side, origin, destination,
                        path=requested, allow_run_guns=side == "USA", farragut=farragut)
    if route.status == "unknown":
        raise RulesBlocked(route.reason, subsystem="naval_route")
    if route.status != "allowed":
        raise ValueError(route.reason)
    reserved = state.clone()
    if not _campaign:
        reserved.deck.reserve(side, card_number, use)
    plan_type = CampaignNavalPlan if _campaign else NavalPlan
    guns_bonus = 2 if farragut else bonus
    return plan_type(side, card_number, use, origin, destination, infantry, general,
                     cavalry, route, requested, state.canonical_hash(), reserved.canonical_hash(),
                     _graph_hash(graph), guns_bonus, bonus)


def prepare_naval_move(state: WorldState, graph: MapGraph, side: str, card_number: int,
                       origin: str, destination: str, infantry: int, *,
                       general: str | None = None, cavalry: str | None = None,
                       use: str = "OC", path=None) -> NavalPlan:
    """Prepare an ordinary naval OC, Foote/Porter EC or Strategy Board93 EC."""
    return _prepare_naval_move(state, graph, side, card_number, origin, destination,
                              infantry, general=general, cavalry=cavalry, use=use, path=path)


def prepare_campaign_naval_move(state: WorldState, graph: MapGraph, side: str,
                                card_number: int, origin: str, destination: str,
                                infantry: int, *, general: str | None = None,
                                cavalry: str | None = None, path=None) -> CampaignNavalPlan:
    """Prepare ordinary6.11 naval payload inside the real resolving Campaign.

    The caller next reserves its actual Campaign ledger slot/components before
    executing this plan. A Campaign never inherits Foote/Porter bonuses. The
    special6.15 Army move needs a different complete payload/slot adapter.
    """
    return _prepare_naval_move(state, graph, side, card_number, origin, destination,
                infantry, general=general, cavalry=cavalry, use="EC", path=path, _campaign=True)


def prepare_special_army_naval_move(state: WorldState, graph: MapGraph, card_number: int,
                                    army: str, destination: str, infantry: int | None = None, *,
                                    path=None) -> SpecialArmyNavalPlan:
    """Prepare a 6.15 Army-size naval move inside the real resolving Campaign.

    The Army moves with all its generals and cavalry; infantry may be fewer
    than all (the rest stay behind as ordinary SP). Branch (a) needs McClellan,
    Grant or Sherman and both ends among Washington DC, Aquia Creek, Urbanna and
    Fort Monroe; branch (b) needs Grant or Sherman, at most 9 SP, riverine ports
    at both ends and river paths only. At most one running of the guns.
    """
    state.validate()
    side = "USA"
    if card_number not in CAMPAIGNS:
        raise ValueError("6.15 Army naval movement needs a Major or Minor Campaign")
    if state.phase != "strategy" or state.current_side != side or state.game_over:
        raise ValueError("Campaign naval activation needs its real acting side and phase")
    outer = [x for x in state.deck.resolving if x.get("kind") == "normal"]
    if len(outer) != 1 or any(outer[0][key] != value for key, value in
                              (("card", card_number), ("side", side), ("use", "EC"))):
        raise ValueError("Campaign naval activation requires its unique actual already-reserved outer EC")
    record = state.armies.get(army)
    if record is None or record["side"] != side or record.get("transit_with"):
        raise ValueError("An actual Union Army is required")
    commander = record.get("commander")
    if commander not in PENINSULA_COMMANDERS:
        raise ValueError("6.15 Army naval moves need McClellan, Grant or Sherman in command")
    origin = record["space"]
    if destination not in state.spaces:
        raise ValueError("Actual named port destination required")
    s = state.spaces[origin]
    total = s.infantry[side]
    infantry = total if infantry is None else infantry
    if type(infantry) is not int or not 1 <= infantry <= total:
        raise ValueError("The Army carries one or more of its actual infantry SP")
    cavalry = tuple(sorted(c for c in s.cavalry if state.cavalry[c]["side"] == side))
    regulars = tuple(g for g in s.generals if state.generals[g]["side"] == side
                     and not state.generals[g]["cavalry"] and g != commander)
    generals = (commander,) + regulars + tuple(state.cavalry[c].get("general", c) for c in cavalry)
    size = infantry + sum(state.cavalry[c]["sp"] for c in cavalry)
    if size > 15:
        raise ValueError("An Army moves at most 15 SP (5.24); carry fewer infantry")
    if origin in PENINSULA and destination in PENINSULA:
        branch = "peninsula"
    else:
        branch = "riverine"
        if commander not in RIVERINE_COMMANDERS:
            raise ValueError("6.15(b) riverine Army movement needs Grant or Sherman in command")
        if size > 9:
            raise ValueError("6.15(b) riverine Army movement is limited to 9 SP")
    requested = None
    if path is not None:
        if isinstance(path, (str, bytes, set, frozenset)):
            raise ValueError("A route is an ordered actual port sequence")
        requested = tuple(path)
    route = NavalResolver(state, graph).assess_route(side, origin, destination, path=requested,
                                                     allow_run_guns=True, riverine_only=branch == "riverine")
    if route.status == "unknown":
        raise RulesBlocked(route.reason, subsystem="naval_route")
    if route.status != "allowed":
        raise ValueError(route.reason)
    if branch == "peninsula" and any(p not in PENINSULA for p in route.path):
        raise ValueError("6.15(a) moves only among Washington DC, Aquia Creek, Urbanna and Fort Monroe")
    return SpecialArmyNavalPlan(side, card_number, "EC", origin, destination, infantry, commander, None,
                                route, requested, state.canonical_hash(), state.clone().canonical_hash(),
                                _graph_hash(graph), 0, 0, True, army, commander, generals, cavalry,
                                record.get("elite", 0), branch, True)


def _response(provider, work, formation, plan, stage, context):
    if provider is None:
        raise RulesBlocked("Actual naval interrupt/interception/prebattle resolver required",
                           subsystem="naval_responses")
    move_id = f"{plan.side}:{work.turn}:{work.normal_round[plan.side]}:{plan.card_number}"
    if isinstance(plan, CampaignNavalPlan):
        reaction = (context or {}).get("reaction_state")
        activation_id = (context or {}).get("campaign_activation_id")
        if not reaction or activation_id != getattr(reaction, "move_id", None) or getattr(reaction, "actor", None) != plan.side:
            raise RulesBlocked("Campaign naval response needs its actual separately reserved activation identity",
                               subsystem="campaign_naval_reaction")
        move_id = activation_id
    ctx = {**copy_context(context),
           "movement_mode": "special_army_naval" if isinstance(plan, SpecialArmyNavalPlan) else "naval",
           "window": stage,
           "stage": stage, "activation_use": plan.use, "activation_card": plan.card_number,
           "movement_spent": 0, "move_id": move_id,
           "plan": asdict(plan)}
    result = provider(work, deepcopy(formation), plan.origin, plan.destination, None, ctx)
    if not isinstance(result, dict) or result.get("implemented") is not True or not result.get("source_sections"):
        raise RulesBlocked("Naval response result lacks its actual implemented window", subsystem="naval_responses")
    return result


def _play_prepared_naval_move(driver: TurnDriver, graph: MapGraph, plan: NavalPlan, loc=None, *,
                             response=None, battle=None, context=None, _effect_only=False) -> EffectReceipt:
    """Pay once, resolve actual guns/response/battle and preserve card clocks.

    Response signature matches military: (work, formation, origin,destination,
    edge=None,context). It receives activation, entry and battle_start stages.
    The provider must implement real decisions, including public interceptors;
    missing code is never an assumed pass. Battle uses the amphibious adapter.
    """
    if not isinstance(plan, NavalPlan):
        raise TypeError("Use an actual prepared NavalPlan")
    if isinstance(plan, CampaignNavalPlan) != bool(_effect_only):
        raise ValueError("Normal paid naval moves and already-paid Campaign activations use their distinct adapters")
    state = driver.state
    if state.canonical_hash() != plan.pre_state_hash or _graph_hash(graph) != plan.graph_hash:
        raise RulesBlocked("Naval plan/source position is stale", subsystem="stale_naval_action")
    if isinstance(plan, SpecialArmyNavalPlan):
        actual = prepare_special_army_naval_move(state, graph, plan.card_number, plan.army,
                 plan.destination, plan.infantry, path=plan.requested_path)
    elif isinstance(plan, CampaignNavalPlan):
        actual = prepare_campaign_naval_move(state, graph, plan.side, plan.card_number, plan.origin,
                 plan.destination, plan.infantry, general=plan.general, cavalry=plan.cavalry,
                 path=plan.requested_path)
    else:
        actual = prepare_naval_move(state, graph, plan.side, plan.card_number, plan.origin,
                 plan.destination, plan.infantry, general=plan.general, cavalry=plan.cavalry,
                 use=plan.use, path=plan.requested_path)
    if actual != plan:
        raise RulesBlocked("Naval plan no longer matches actual pieces/route", subsystem="stale_naval_action")

    def effect(work):
        if work.canonical_hash() != plan.reserved_state_hash:
            raise RulesBlocked("Reserved naval payment differs from preparation", subsystem="stale_naval_action")
        from .battle import _formation, _repair_density, resolve_amphibious_battle
        from .military import (relocate_formation, _final_membership, _capture_entry,
                               _displace_enemy_generals, _checkpoint)
        f = _formation(work, plan.formation())
        responses, rolls, entries, transactions = [], [], [], []
        endpoint, result = plan.origin, None
        reason = "completed"
        initial = _response(response, work, f, plan, "activation", context)
        responses.append(initial)
        if initial.get("cancelled") or initial.get("stop"):
            reason = "response_cancelled"
        else:
            source = work.spaces[plan.origin]
            if source.army is not None and work.armies[source.army]["side"] == plan.side \
                    and _sp(work, plan.side, plan.origin) - f["infantry"] - len(f["cavalry"]) == 0:
                # 5.36: a Corps taking the Army's last SP eliminates it at once;
                # its other generals return next turn (Confederate cavalry in three).
                from .battle import _remove_army, _track_general
                marker = source.army
                staying = [g for g in source.generals if work.generals[g]["side"] == plan.side
                           and g not in f["generals"]]
                _remove_army(work, marker, transactions, "5.36 last-SP naval Corps detachment")
                for general in staying:
                    _track_general(work, general)
                entries.append({"kind": "last_sp_army_detachment", "space": plan.origin, "army": marker,
                                "generals_returning": tuple(staying)})
                _checkpoint(work)
            farragut = plan.use == "EC" and plan.card_number == 59 and not isinstance(plan, CampaignNavalPlan)
            route = NavalResolver(work, graph).assess_route(plan.side, plan.origin,
                   plan.destination, path=plan.route.path, allow_run_guns=plan.side == "USA", farragut=farragut,
                   riverine_only=getattr(plan, "branch", "") == "riverine")
            torpedo_ignored = False
            if route != plan.route:
                raise RulesBlocked("Actual naval route changed during response", subsystem="naval_route_changed")
            guns_succeeded = True
            if route.running_guns:
                fort = route.running_guns[0]
                rng = random.Random()
                rng.setstate(work.dice_rng_state)
                die = rng.randint(1, 6)
                work.dice_rng_state = rng.getstate()
                torpedo = any(str(k).lower().replace("_", " ") in {"torpedo", "torpedoes"}
                               and v == "CSA" for k, v in work.spaces[fort].naval_weapons.items())
                if torpedo and farragut:
                    torpedo, torpedo_ignored = False, True   # Farragut ignores the first torpedo
                modifier = plan.guns_bonus - int(torpedo)
                guns_succeeded = die + modifier >= 4
                rolls.append({"purpose": "running_guns", "space": fort, "die": die,
                              "modifier": modifier, "succeeded": guns_succeeded})
            if not guns_succeeded:
                reason = "running_guns_failed"
            else:
                entry = _response(response, work, f, plan, "entry", context)
                responses.append(entry)
                if entry.get("cancelled") or entry.get("stop"):
                    reason = "response_cancelled"
                else:
                    target = work.spaces[plan.destination]
                    enemy = "CSA" if plan.side == "USA" else "USA"
                    hostile_fort = target.fort == enemy or (target.coastal_fort and target.control == enemy)
                    if hostile_fort and _sp(work, plan.side, plan.destination):
                        raise RulesBlocked("Reinforcing an occupied but unconverted enemy-PC fort needs its actual assault ruling",
                                           subsystem="occupied_coastal_fort_entry")
                    battle_needed = bool(_sp(work, enemy, plan.destination) or hostile_fort)
                    if battle_needed:
                        if plan.side != "USA":
                            raise RulesBlocked("Intercepted Confederate naval assault needs its actual battle profile",
                                               subsystem="confederate_amphibious_battle")
                        start = _response(response, work, f, plan, "battle_start", context)
                        responses.append(start)
                        if start.get("cancelled") or start.get("stop"):
                            raise RulesBlocked("Battle-start response cannot silently cancel resolved naval movement",
                                               subsystem="naval_battle_response")
                        ctx = {**copy_context(context), "naval": True,
                               "admiral_bonus": plan.assault_bonus, "ran_guns": bool(route.running_guns)}
                        if farragut and not torpedo_ignored:
                            ctx["ignore_one_torpedo"] = True
                        for rr in responses:
                            addition = rr.get("battle_context", {})
                            if addition.get("responses"):
                                ctx["responses"] = tuple(ctx.get("responses", ())) + tuple(addition["responses"])
                            ctx.update({k: v for k, v in addition.items() if k != "responses"})
                        if loc is not None:
                            #8.12 naval attacker carries its actual origin LOC
                            #to this battle; enemy defender cannot trace through
                            #the attacker's approach port.
                            def battle_loc(w, side, space, excluded_space=None):
                                point = plan.origin if side == plan.side else space
                                return loc(w, side, point, excluded_space=excluded_space)
                            ctx["loc"] = battle_loc
                        result = (battle or resolve_amphibious_battle)(work, deepcopy(f),
                                                    plan.origin, plan.destination, ctx)
                        if not isinstance(result, dict) or not all(k in result for k in
                                   ("location", "surviving_formation", "continue_allowed", "entry_consumed", "details")):
                            raise RulesBlocked("Amphibious battle did not return complete consequences", subsystem="naval_battle")
                        if isinstance(plan, CampaignNavalPlan):
                            hook = (context or {}).get("after_battle") or getattr(response, "after_battle", None)
                            if hook is not None:
                                hook(work, deepcopy(result), ctx)
                        f = deepcopy(result["surviving_formation"])
                        endpoint = result["location"]
                        entries.append({"kind": "amphibious_battle", "details": result["details"]})
                    else:
                        _displace_enemy_generals(work, plan.side, plan.destination, entries)
                        relocate_formation(work, f, plan.origin, plan.destination)
                        f["space"] = plan.destination
                        endpoint = plan.destination
                    if f is not None and endpoint == plan.destination:
                        #The battle adapter atomically replaces its work state;
                        #refresh this reference before any capture consequence.
                        target = work.spaces[plan.destination]
                        #A non-coastal fort is removed after actual conquest.
                        #A coastal fort retains its PC until the actual separate
                        #conversion/card event; landing never grants a free PC.
                        if target.fort == enemy:
                            target.fort = None
                            work.fort_return_track.append({"side": enemy, "return_turn": work.turn + 1})
                            if enemy == "CSA":
                                from .phases import _sw
                                _sw(work, "USA", 1, "remove " + plan.destination + " fort", transactions)
                                _sw(work, "CSA", -1, "remove " + plan.destination + " fort", transactions)
                                record_union_battle_victory_while_ep_held(work,
                                    total_prebattle_sp=6, winner="USA")
                        winner = result["details"].get("winner") if result else None
                        _capture_entry(work, f, endpoint, transactions, entries,
                                       formal_battle_winner=winner, battle_occurred=bool(result))
                        if farragut and work.spaces[endpoint].control != "USA":
                            # Farragut: a captured port immediately receives a Union PC.
                            from .phases import _capture_coastal
                            target = work.spaces[endpoint]
                            if target.coastal_fort:
                                _capture_coastal(work, endpoint, "USA", transactions, [])
                            else:
                                target.pc = None if target.home_side == "USA" else "USA"
                            entries.append({"kind": "farragut_pc", "space": endpoint})
                        _final_membership(work, f, endpoint, transactions)
                    _repair_density(work, plan.origin, plan.side, context or {})
                    _checkpoint(work)
        work.validate()
        receipt = EffectReceipt(f"naval-{plan.origin}-{endpoint}",
            ("4.1A", "5.34", "5.36", "6.11-6.16", "6.2", "6.3", "6.4", "6.5", "6.7", "6.81", "8.12", "12.11") +
            (("4.31", "4.32") if isinstance(plan, CampaignNavalPlan) else ()),
            details={"plan": asdict(plan), "endpoint": endpoint, "formation": f,
                     "stopped": reason, "responses": responses, "rolls": rolls,
                     "entries": entries, "sw_transactions": transactions,
                     "source_faces": [plan.card_number] if plan.use == "EC" else [],
                     "scope": "One actual paid normal naval move with explicit responses/battle; no complete-game claim"})
        if isinstance(plan, CampaignNavalPlan):
            receipt.details.update(steps_executed=[],
                scope="One actual naval activation inside an already-paid Campaign EC; no second card or normal action")
        return receipt

    auth = CardAuthorization(minimum_ops=3 if plan.side == "USA" and plan.use == "OC" else 1,
                             event_legal=plan.use == "EC",
                             source_sections=("6.11", "6.12", "6.51") +
                                  ((f"actual card {plan.card_number}",) if plan.use == "EC" else ()))
    if _effect_only:
        return effect(state)
    return driver.play_normal(plan.side, plan.card_number, plan.use, effect, authorization=auth)


def play_prepared_naval_move(driver: TurnDriver, graph: MapGraph, plan: NavalPlan,
                             loc=None, *, response=None, battle=None, context=None) -> EffectReceipt:
    """Pay and execute one normal naval move; Campaign plans use their own API."""
    return _play_prepared_naval_move(driver, graph, plan, loc,
                                    response=response, battle=battle, context=context)


def execute_prepared_naval_activation(state: WorldState, graph: MapGraph,
                                      plan: CampaignNavalPlan, loc=None, *,
                                      campaign_ledger=None, campaign_activation=None,
                                      response=None, battle=None, context=None) -> EffectReceipt:
    """Execute exactly the outer ledger's already-reserved ordinary naval slot.

    This does not reserve/finish either the Campaign card or its activation.
    The facade owns subsequent token consequences and remaining adaptive slots.
    A bare boolean in context cannot authorize an unreserved extra activation.
    """
    from .campaign import CampaignActivation, CampaignLedger
    if not isinstance(plan, CampaignNavalPlan):
        raise ValueError("Use a prepared already-paid CampaignNavalPlan")
    ledger, activation = campaign_ledger, campaign_activation
    if not isinstance(ledger, CampaignLedger) or not isinstance(activation, CampaignActivation):
        raise RulesBlocked("Campaign naval activation requires its actual reserved ledger and activation",
                           subsystem="campaign_naval_authority")
    pending = ledger._pending
    expected = {**plan.formation(), "origin": plan.origin}
    special = isinstance(plan, SpecialArmyNavalPlan)
    mode = "special_army_naval" if special else "naval"
    if (ledger.side != plan.side or ledger.card_number != plan.card_number
            or pending is None or pending.get("id") != activation.id
            or pending.get("origin") != plan.origin or pending.get("movement_mode") != mode
            or activation.movement_mode != mode or bool(activation.special_army_naval) != special
            or ledger.naval_moves != 1
            or any(activation.formation.get(k) != value for k, value in expected.items())
            or tuple(pending.get("infantry_tokens", ())) != activation.infantry_tokens):
        raise RulesBlocked("Campaign naval plan does not match the actual reserved ordinary naval slot/components",
                           subsystem="campaign_naval_authority")
    components = set(activation.infantry_tokens)
    components.update("general:" + g for g in expected["generals"])
    components.update("cavalry:" + c for c in expected["cavalry"])
    if special:
        components.add("army:" + plan.army)
    if components != set(pending.get("components", ())) or not components <= ledger.used_components:
        raise RulesBlocked("Campaign naval components were not reserved exactly once by the outer ledger",
                           subsystem="campaign_naval_authority")
    ledger.assert_infantry_positions(state)
    runtime = dict(context or {})
    reaction = runtime.get("reaction_state")
    if not reaction or getattr(reaction, "move_id", None) != activation.id or getattr(reaction, "actor", None) != plan.side:
        raise RulesBlocked("Campaign naval activation needs its actual new reaction ledger",
                           subsystem="campaign_naval_reaction")
    declared_id = runtime.get("campaign_activation_id", activation.id)
    if declared_id != activation.id:
        raise ValueError("Campaign naval reaction id cannot differ from its actual reserved activation")
    runtime["campaign_activation_id"] = activation.id
    work = state.clone()
    receipt = _play_prepared_naval_move(TurnDriver(work), graph, plan, loc,
                    response=response, battle=battle, context=runtime, _effect_only=True)
    work.validate()
    state.replace_with(work)
    return receipt
