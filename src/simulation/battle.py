"""Source-derived land battle contracts and atomic board resolution.

The moving formation remains in its approach space until this adapter resolves
the encounter.  Movement legality, interception/retreat-before-battle and paid
response selection are supplied by their real operation adapters.  Unknown
supply, retreat topology or a consequential missing choice stops the transaction.
No route, opposing hand or future die is inferred by this module.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import random

from ..combat import Battle, forecast, resolve_roll
from ..phase_math import StrategicWill, apply_gain, apply_loss
from .state import RulesBlocked, WorldState
from .turns import record_union_battle_victory_while_ep_held


def _enemy(side):
    if side not in {"USA", "CSA"}:
        raise ValueError("An actual faction is required")
    return "CSA" if side == "USA" else "USA"


def _sp(force):
    return force["infantry"] + len(force["cavalry"])


def _sw(state, side, amount, cause, transactions):
    before = StrategicWill(**state.sw[side])
    after = apply_gain(before, amount) if amount >= 0 else apply_loss(before, -amount)
    state.sw[side] = asdict(after)
    transactions.append({"side": side, "base": amount, "cause": cause,
                         "before": asdict(before), "after": asdict(after)})


def _track_general(state, name, *, killed=False):
    general = state.generals[name]
    side = general["side"]
    cavalry = general["cavalry"]
    space = general.get("space")
    if space is not None and name in state.spaces[space].generals:
        state.spaces[space].generals.remove(name)
    if killed and not cavalry:
        general.update(status="killed", space=None, return_turn=None)
    else:
        due = state.turn + (3 if cavalry and side == "CSA" else 1)
        general.update(status="returning", space=None, return_turn=due, arrival_turn=due)
    for army in state.armies.values():
        if name == army.get("commander"):
            army["commander"] = None
        if name in army.get("subordinates", []):
            army["subordinates"].remove(name)


def _remove_cavalry(state, unit_name, *, killed=False):
    unit = state.cavalry.pop(unit_name)
    space = state.spaces[unit["space"]]
    if unit_name in space.cavalry:
        space.cavalry.remove(unit_name)
    for army in state.armies.values():
        if unit_name in army.get("cavalry", []):
            army["cavalry"].remove(unit_name)
    name = unit.get("general", unit_name)
    _track_general(state, name, killed=killed)
    if killed:
        track = getattr(state, "cavalry_sp_return_track", None)
        if track is None:
            raise RulesBlocked("Killed cavalry's actual replacement SP needs a return track",
                               subsystem="cavalry_sp_return")
        track.append({"side": unit["side"], "return_turn": state.turn + 1,
                      "general": name, "cause": "5.54 cavalry-general casualty", "sp": 1})
    return name


def _remove_army(state, name, transactions, cause):
    army = state.armies.pop(name)
    if state.spaces[army["space"]].army == name:   # not a host Army's marker (5.24 transit)
        state.spaces[army["space"]].army = None
    track = getattr(state, "army_return_track", None)
    if track is None:
        raise RulesBlocked("An eliminated Army's actual marker needs a return track",
                           subsystem="army_return")
    track.append({"name": name, "side": army["side"], "return_turn": state.turn + 1,
                  "cause": cause})
    _sw(state, army["side"], -10 if army["side"] == "USA" else -5,
        "12.7 Army elimination: " + cause, transactions)
    return army


def _formation(state, raw, *, defending=False, zero_fort=False):
    """Validate real participating pieces; movement itself belongs to its adapter."""
    force = deepcopy(raw)
    needed = {"kind", "side", "infantry", "generals", "cavalry", "army", "commander"}
    if not needed <= force.keys():
        raise ValueError("Formation omits its actual pieces or commander")
    side = force["side"]
    _enemy(side)
    force["kind"] = force["kind"].upper()
    if force["kind"] not in {"ARMY", "CORPS", "DIVISION", "CAVALRY"}:
        raise ValueError("Unknown actual formation kind")
    origin = force.get("space")
    if origin not in state.spaces:
        raise ValueError("Formation needs its current physical space")
    space = state.spaces[origin]
    if type(force["infantry"]) is not int or not 0 <= force["infantry"] <= space.infantry[side]:
        raise ValueError("Moving infantry must exist at the actual source")
    for key in ("generals", "cavalry"):
        if isinstance(force[key], (str, bytes, set, frozenset)):
            raise ValueError("Formation identities need an ordered sequence")
        force[key] = tuple(force[key])
        if len(force[key]) != len(set(force[key])):
            raise ValueError("A piece cannot participate twice")
    if any(g not in space.generals or state.generals[g]["side"] != side
           for g in force["generals"]):
        raise ValueError("Participating general is not physically present")
    if any(c not in space.cavalry or state.cavalry[c]["side"] != side
           for c in force["cavalry"]):
        raise ValueError("Participating cavalry is not physically present")
    if any(state.cavalry[c].get("general", c) not in force["generals"]
           for c in force["cavalry"]):
        raise ValueError("Each cavalry SP needs its actual general")
    if any(state.generals[g]["cavalry"] and not any(
        state.cavalry[c].get("general", c) == g for c in force["cavalry"])
        for g in force["generals"]):
        raise ValueError("A selected cavalry general cannot leave his actual cavalry SP behind")
    commander = force["commander"]
    if commander is not None and commander not in force["generals"]:
        raise ValueError("Commanding general must be present")
    if force["kind"] == "ARMY":
        name = force["army"]
        army = state.armies.get(name)
        in_transit = bool(army) and army.get("transit_with") == space.army   # 5.24 passing through
        mark = state.__dict__.get("_in_transit") or {}
        # Mid-move (military._mark_transit): the generals of the space it passes
        # are not this Army's, so its detachment checks do not apply there.
        in_transit = in_transit or (mark.get("space") == origin and mark.get("army") == name)
        if not army or (space.army != name and not in_transit) or army["side"] != side or army["space"] != origin:
            raise ValueError("Army marker and real location must agree")
        if commander != army.get("commander"):
            raise ValueError("Army battle commander is its existing commander")
        if not defending and _sp(force) > 15:
            raise ValueError("An Army may move no more than 15 actual SP")
        if not defending and not in_transit:
            #5.66 permits leaving subordinate generals with real support. It
            #does not permit shedding the commander/second-in-command.
            noncommanders = [g for g in space.generals if g != commander
                             and state.generals[g]["side"] == side and not state.generals[g]["cavalry"]]
            second = army.get("second_in_command")
            if noncommanders:
                best = max(state.generals[g]["political"] for g in noncommanders)
                tied = [g for g in noncommanders if state.generals[g]["political"] == best]
                required = [second] if second in tied else tied
                if any(g not in force["generals"] for g in required):
                    raise RulesBlocked("Army detachment must preserve the actual second-in-command",
                                       subsystem="battle_formation", details={"protected_choices": required})
            left = [g for g in space.generals if state.generals[g]["side"] == side and g not in force["generals"]]
            remaining = space.infantry[side] - force["infantry"] + sum(c not in force["cavalry"] for c in space.cavalry if state.cavalry[c]["side"] == side)
            if left and (len(left) > remaining + 1 or (remaining == 0 and not (space.fort == side or space.coastal_fort))):
                raise ValueError("Stationary generals need real support after Army detachment")
    elif force["army"] is not None:
        raise ValueError("Non-Army formation cannot carry an Army marker")
    if force["kind"] == "DIVISION" and (force["generals"] or force["cavalry"]):
        raise ValueError("A Division cannot carry generals or cavalry brigades")
    if force["kind"] == "CAVALRY" and (force["infantry"] or len(force["cavalry"]) != 1):
        raise ValueError("Independent cavalry is one actual brigade")
    if _sp(force) < 1 and not (defending and zero_fort and _sp(force) == 0):
        raise ValueError("A participating force requires actual SP")
    regulars = [g for g in force["generals"] if not state.generals[g]["cavalry"]]
    if regulars and commander is None:
        raise ValueError("A real regular general must command this nondefault force")
    if force["kind"] == "CORPS" and not regulars and not force.get("leaderless") and \
            not (defending and force["cavalry"] and (len(force["generals"]) == 1 or commander is None)):
        raise ValueError("An ordinary Corps requires a regular general")
    if regulars and state.generals[commander]["cavalry"]:
        raise ValueError("A cavalry general cannot command alongside a regular general")
    if defending and force["kind"] != "ARMY" and regulars:
        best = max(state.generals[g]["political"] for g in regulars)
        if state.generals[commander]["political"] != best:
            raise ValueError("Inactive Corps uses a highest-political general")
    if not defending and force["kind"] == "CORPS" and _sp(force) > 6:
        raise ValueError("An ordinary moving Corps carries at most six SP")
    if not defending and force["kind"] == "DIVISION" and _sp(force) > 3:
        raise ValueError("An ordinary moving Division carries at most three SP")
    force["elite"] = force.get("elite", 0)
    if type(force["elite"]) is not int or force["elite"] < 0:
        raise ValueError("Elite commitment must be a nonnegative integer")
    available = state.armies[force["army"]].get("elite", 0) if force["army"] else 0
    if force["elite"] > available:
        raise ValueError("Cannot commit an absent elite unit")
    return force


def defending_formation(state, side, space, *, commander=None, elite=0):
    """Name the entire defending stack; ties are an explicit owning choice."""
    s = state.spaces[space]
    generals = tuple(g for g in s.generals if state.generals[g]["side"] == side)
    cavalry = tuple(c for c in s.cavalry if state.cavalry[c]["side"] == side)
    army = s.army if s.army and state.armies[s.army]["side"] == side else None
    if army:
        commander = state.armies[army].get("commander")
        kind = "ARMY"
    else:
        regulars = [g for g in generals if not state.generals[g]["cavalry"]]
        if regulars:
            best = max(state.generals[g]["political"] for g in regulars)
            tied = [g for g in regulars if state.generals[g]["political"] == best]
            if commander is None:
                if len(tied) != 1:
                    raise RulesBlocked("Defending Corps commander tie needs its owning choice",
                                       subsystem="battle_commander", details={"choices": tied})
                commander = tied[0]
            kind = "CORPS"
        elif cavalry:
            if len(generals) == 1:
                commander = generals[0]
                kind = "CAVALRY" if s.infantry[side] == 0 else "CORPS"
            else:
                # 7.44: a Cavalry Brigade's rating applies only if its general
                # is the sole general in the space. Several brigades with no
                # regular general defend with no commander rating.
                commander, kind = None, "CORPS"
        else:
            commander, kind = None, "DIVISION"
    return {"kind": kind, "side": side, "space": space,
            "infantry": s.infantry[side], "generals": generals,
            "cavalry": cavalry, "army": army, "commander": commander, "elite": elite}


def _supply(state, side, destination, origin, role, context, force):
    #8.3 grants immunity from the effects of being OOS. It does not create a
    #LOC for conversions, arrivals or strategic movement. Here only battle
    #DRM/casualty effects need the answer, so an otherwise unknown LOC is
    #immaterial for SPs in a coastal fort or a lone independent cavalry brigade.
    coastal = role == "defender" and state.spaces[destination].coastal_fort
    exempt = coastal or (
        force["kind"] == "CAVALRY" and force["infantry"] == 0 and len(force["cavalry"]) == 1)
    if exempt:
        return True, {"actual_loc": "not inferred", "battle_oos_effects_exempt": True,
                      "rule": "8.3", "reason": "SPs in coastal fort" if coastal else "lone independent Cavalry Brigade"}
    if role == "attacker" and not context.get("naval", False) and state.spaces[origin].control not in {None, side}:
        return False, {"rule": "8.3", "actual_loc": "blocked for battle",
                       "reason": "The mandatory approach space is enemy controlled",
                       "approach": origin, "control": state.spaces[origin].control}
    provider = context.get("loc")
    if provider is not None:
        #8.3 attacker supply must pass through the approach. Merely discovering
        #some other LOC from the battle space is insufficient.8.12 uses the
        #naval origination port's LOC, independently of the invasion target.
        query = origin if role == "attacker" else destination
        raw = provider(state, side, query, excluded_space=origin if role == "defender" else None)
        if hasattr(raw, "to_dict"):
            raw = raw.to_dict()
        if isinstance(raw, dict):
            status = raw.get("status")
            value = {"supplied": True, "out_of_supply": False, "unknown": None}.get(status)
            if value is True and role == "defender" and origin in raw.get("path", ()):
                raise RulesBlocked("Defender's battle LOC cannot pass through the attacker's approach",
                                   subsystem="battle_supply", details=raw)
            evidence = raw
        else:
            value, evidence = raw, {"provider_value": raw}
    else:
        value = context.get("battle_supply", {}).get(side)
        evidence = context.get("supply_evidence", {}).get(side)
        if not evidence:
            raise RulesBlocked("Battle supply needs actual source/path evidence",
                               subsystem="battle_supply", details={"side": side})
    if type(value) is not bool:
        raise RulesBlocked("Battle supply is unknown", subsystem="battle_supply",
                           details={"side": side, "evidence": evidence})
    return value, {"actual_query_space": origin if role == "attacker" else destination,
                   "battle_approach": origin, "result": evidence}


def _response_modifiers(context, side):
    result = {"extra_drm": 0, "commander_penalty": 0,
              "exclude_cavalry": False, "casualty_cavalry_immune": False,
              "suppress_fort": False,
              # Concentration events (#75, #100-#103): in the battle they cause,
              # the commanding general is eligible for a general casualty.
              "commander_casualty_eligible": side in context.get("commander_casualty_eligible_sides", ())}
    for raw in context.get("responses", ()):
        effect = asdict(raw) if hasattr(raw, "__dataclass_fields__") else raw
        if effect.get("side") == side:
            result["extra_drm"] += effect.get("extra_drm", 0)
        else:
            result["commander_penalty"] += effect.get("enemy_commander_penalty", 0)
            result["exclude_cavalry"] |= effect.get("exclude_enemy_cavalry_ratings", False)
            result["casualty_cavalry_immune"] |= effect.get("enemy_cavalry_casualty_immune", False)
            result["suppress_fort"] |= effect.get("suppress_enemy_fort", False)
    return result


def _rating(state, force, role, opponent, mods, subordinates=None):
    key = "offense" if role == "attacker" else "defense"
    commander = force["commander"]
    rating = state.generals[commander][key] if commander is not None else 0
    if force["kind"] == "ARMY" and opponent["kind"] == "ARMY" and not force["cavalry"]:
        rating = max(0, rating - 2)
    # Settled ruling (Detached Cavalry #105): its -2 to the commanding
    # general's rating never takes the rating below zero, the floor 7.52
    # prints for the same -2 when an Army lacks cavalry.
    rating = max(0, rating - mods["commander_penalty"])
    return rating


@dataclass(frozen=True)
class PreparedBattle:
    state_hash: str
    attacker: dict
    defender: dict
    origin: str
    destination: str
    inputs: Battle
    drm: dict
    supplied: dict
    supply_evidence: dict
    response_effects: dict

    def forecast(self):
        return forecast(self.inputs)


def prepare_land_battle(state, formation, origin, destination, context=None):
    """Prepare actual DRM/CRT inputs before either battle die is generated."""
    context = context or {}
    # The attacker stands in its approach space mid-move: its pieces do not
    # count toward that space's stationary general limits (5.29/5.34).
    state.validate(in_transit={"space": origin, "generals": tuple(formation.get("generals", ())),
                               "sp": formation.get("infantry", 0) + len(formation.get("cavalry", ())),
                               "army": formation.get("army")})
    if origin == destination or origin not in state.spaces or destination not in state.spaces:
        raise ValueError("Land battle requires distinct actual approach and battle spaces")
    attacker_raw = {**formation, "space": origin}
    attacker = _formation(state, attacker_raw)
    side, enemy = attacker["side"], _enemy(attacker["side"])
    naval = context.get("naval", False)
    if type(naval) is not bool:
        raise ValueError("Naval encounter mode must be explicit boolean")
    if type(context.get("intercepted", False)) is not bool:
        raise ValueError("Interception bonus needs an explicit actual outcome")
    # 6.52: an intercepted Confederate riverine move is fought as an
    # Amphibious Assault (ruling 29: the Confederacy has no amphibious level,
    # so no amphibious DRM applies to either side; the failed force returns
    # to its origin and the move ends on arrival).
    defender_raw = context.get("defender") or defending_formation(
        state, enemy, destination, commander=context.get("defender_commander"),
        elite=context.get("defender_elite", 0))
    target = state.spaces[destination]
    actual_fort = target.fort == enemy or target.coastal_fort
    defender = _formation(state, defender_raw, defending=True, zero_fort=naval and actual_fort)
    if defender["side"] != enemy or defender["space"] != destination:
        raise ValueError("Defender must be the actual opposing battle-space force")
    if defender["infantry"] != state.spaces[destination].infantry[enemy] or set(defender["generals"]) != {
        g for g in state.spaces[destination].generals if state.generals[g]["side"] == enemy} or set(defender["cavalry"]) != {
        c for c in state.spaces[destination].cavalry if state.cavalry[c]["side"] == enemy}:
        raise ValueError("Defending force is the whole actual stack")
    supplied, evidence, effects = {}, {}, {}
    for role, force in (("attacker", attacker), ("defender", defender)):
        supplied[force["side"]], evidence[force["side"]] = _supply(
            state, force["side"], destination, origin, role, context, force)
        effects[force["side"]] = _response_modifiers(context, force["side"])
    ratings = {
        side: _rating(state, attacker, "attacker", defender, effects[side]),
        enemy: _rating(state, defender, "defender", attacker, effects[enemy]),
    }
    traces = {}
    for role, force, other in (("attacker", attacker, defender), ("defender", defender, attacker)):
        owner = force["side"]
        permitted = 0
        if force["kind"] == "ARMY":
            permitted = 2
            if owner == "USA" and other["kind"] == "ARMY" and ratings[owner] < ratings[other["side"]]:
                permitted = 1
        eligible = [g for g in force["generals"] if g != force["commander"]
                    and not (effects[owner]["exclude_cavalry"] and state.generals[g]["cavalry"])]
        key = "offense" if role == "attacker" else "defense"
        supplied_choices = context.get("subordinates", {}).get(owner)
        if supplied_choices is None:
            eligible.sort(key=lambda g: (-state.generals[g][key], g.casefold()))
            chosen, cav_count = [], 0
            for g in eligible:
                if len(chosen) == permitted:
                    break
                if state.generals[g]["cavalry"] and cav_count:
                    continue
                chosen.append(g)
                cav_count += state.generals[g]["cavalry"]
        else:
            chosen = list(supplied_choices)
            if len(chosen) != len(set(chosen)) or any(g not in eligible for g in chosen) or len(chosen) > permitted:
                raise ValueError("Chosen subordinate contribution exceeds actual Army permission")
            if sum(state.generals[g]["cavalry"] for g in chosen) > 1:
                raise ValueError("Only one cavalry subordinate battle rating may contribute")
        bigger, smaller = _sp(force), _sp(other)
        ratio = 4 if bigger >= 5 * smaller else 3 if bigger >= 4 * smaller else 2 if bigger >= 3 * smaller else 0
        if bigger == 0:
            ratio = 0
        fort = role == "defender" and (state.spaces[destination].fort == owner or state.spaces[destination].coastal_fort)
        fort = fort and not effects[owner]["suppress_fort"]
        pieces = {"commander": ratings[owner], "subordinates": sum(state.generals[g][key] for g in chosen),
                  "elite": force["elite"], "ratio": ratio,
                  "fort": 2 if fort and not naval else 0,
                  "interception": 2 if role == "defender" and context.get("intercepted", False) else 0,
                  "opponent_out_of_supply": 2 if not supplied[other["side"]] else 0,
                  "event": effects[owner]["extra_drm"]}
        traces[owner] = {"parts": pieces, "total": sum(pieces.values()),
                         "subordinates": chosen, "commander": force["commander"]}
    if naval:
        #6.41 the amphibious category is a difference capped at three. General,
        #ratio/supply/elite contributions remain outside this category.
        admiral = context.get("admiral_bonus", 0)
        if admiral not in {0, 2}:
            raise ValueError("Only actual Foote/Porter +2 amphibious bonus is supported")
        offensive = state.amphibious + admiral if side == "USA" else 0
        defensive = 0 if effects[enemy]["suppress_fort"] else (2 if actual_fort else 0)
        ignore_torpedo = bool(context.get("ignore_one_torpedo"))   # Farragut (#59)
        for kind, owner in target.naval_weapons.items():
            if owner != enemy:
                continue
            key = str(kind).lower().replace("css ", "").replace("_", " ")
            if "ironclad" in key or key in {"virginia", "tennessee", "arkansas"}:
                defensive += 2
            elif key in {"torpedo", "torpedoes"} and ignore_torpedo:
                ignore_torpedo = False
            elif key in {"torpedo", "torpedoes", "hunley", "submarine"}:
                defensive += 1
            else:
                raise RulesBlocked("Unknown defensive naval weapon", subsystem="amphibious_drm")
        net = max(-3, min(3, offensive - defensive))
        traces[side]["parts"]["amphibious"] = max(0, net)
        traces[enemy]["parts"]["amphibious"] = max(0, -net)
        for owner in (side, enemy):
            traces[owner]["total"] = sum(traces[owner]["parts"].values())
        traces["amphibious_category"] = {"attacker": offensive, "defender": defensive, "net_capped": net}
    space = state.spaces[destination]
    if space.home_side == "CSA" and not space.coastal_fort and space.resource_value is None:
        raise RulesBlocked("Unknown printed resource identity can change the CRT tie",
                           subsystem="battle_resource", details={"space": destination})
    protected = bool(space.resource_value and space.resource_value > 0) or destination in {
        "Washington, DC", "Harrisburg", "Trenton", "Dover, DE", "Annapolis", "Columbus, OH",
        "Indianapolis", "Springfield, IL"} or destination in state.capitals.values()
    battle = Battle(_sp(attacker), _sp(defender), traces[side]["total"], traces[enemy]["total"],
                    resource_or_capital=protected,
                    defender_fort=space.fort == enemy or space.coastal_fort,
                    defender_general=bool(defender["generals"]),
                    naval=naval,
                    attacker_force=attacker["kind"].lower(),
                    land_fort_mutual_elimination_profile=context.get("land_fort_profile", "fort_survives"))
    return PreparedBattle(state.canonical_hash(), attacker, defender, origin, destination,
                          battle, traces, supplied, evidence, effects)


def _reconcile_command(state, force, context):
    if not force.get("army") or force["army"] not in state.armies:
        return
    army = state.armies[force["army"]]
    if army.get("commander") is None:
        regulars = [g for g in force["generals"] if not state.generals[g]["cavalry"]]
        if regulars:
            top = max(state.generals[g]["political"] for g in regulars)
            tied = [g for g in regulars if state.generals[g]["political"] == top]
            selected = context.get("new_commander", {}).get(force["side"])
            if selected is None and len(tied) == 1:
                selected = tied[0]
            if selected not in tied:
                raise RulesBlocked("Army replacement commander tie needs the owning choice",
                                   subsystem="battle_command", details={"choices": tied})
            army["commander"] = selected
        # No regular general means the actual 5.28 default commander (None).
    force["commander"] = army.get("commander")
    army["subordinates"] = [g for g in force["generals"] if g != army["commander"]]


def _casualty_candidates(state, force, effects):
    names = list(force["generals"])
    if force["army"] and len(names) > 1 and force["commander"] in names and \
            not effects.get("commander_casualty_eligible"):
        names.remove(force["commander"])
    if effects["casualty_cavalry_immune"]:
        names = [g for g in names if not state.generals[g]["cavalry"]]
    return sorted(names)


def _casualty(state, force, opponent, outcome, role, prepared, rng, rolls):
    owner = force["side"]
    if not outcome["possible_general_casualty_window"]:
        return None
    if role == "attacker" and (_sp(force) >= 3 * _sp(opponent) or not prepared.supplied[opponent["side"]]):
        return None
    if role == "defender" and (_sp(opponent) * 3 <= _sp(force) or not prepared.supplied[opponent["side"]]):
        return None
    candidates = _casualty_candidates(state, force, prepared.response_effects[owner])
    if not candidates:
        return None
    modified = outcome["attacker_modified" if role == "attacker" else "defender_modified"]
    threshold = 3 if modified >= 10 else 1
    die = rng.randint(1, 6)
    row = {"purpose": "general_casualty", "side": owner, "die": die,
           "threshold": threshold, "candidates": candidates}
    victim = None
    if die <= threshold:
        # Random selection is a separate die-stream operation after a casualty
        # is established. Sorting makes exact seeded replay independent of sets.
        index = rng.randrange(len(candidates))
        victim = candidates[index]
        row.update(victim_index=index, victim=victim)
    rolls.append(row)
    return victim


def _selected_loss(state, force, count, victim, context, transactions):
    owner = force["side"]
    killed_cav = None
    if victim is not None:
        if state.generals[victim]["cavalry"]:
            killed_cav = next((c for c in force["cavalry"] if state.cavalry[c].get("general", c) == victim), None)
            if killed_cav is None:
                raise ValueError("Killed cavalry general lacks his real participating brigade")
        else:
            _track_general(state, victim, killed=True)
            force["generals"] = tuple(g for g in force["generals"] if g != victim)
        if force["commander"] == victim:
            force["commander"] = None
    removed_cavalry = []
    if killed_cav:
        _remove_cavalry(state, killed_cav, killed=True)
        force["cavalry"] = tuple(c for c in force["cavalry"] if c != killed_cav)
        force["generals"] = tuple(g for g in force["generals"] if g != victim)
        removed_cavalry.append(killed_cav)
        use = context.get("use_killed_cavalry_for_loss", {}).get(owner, True)
        if type(use) is not bool:
            raise ValueError("Killed cavalry loss allocation must be a real boolean choice")
        if use:
            count = max(0, count - 1)
    selected = context.get("cavalry_losses", {}).get(owner)
    if selected is None:
        # Explicit deterministic owning default: retain surviving cavalry when
        # infantry can take the loss; this spends no resource or hidden fact.
        selected = tuple(force["cavalry"][:max(0, count - force["infantry"])])
    selected = tuple(selected)
    if len(set(selected)) != len(selected) or any(c not in force["cavalry"] for c in selected) or len(selected) > count:
        raise ValueError("Cavalry casualty choice must use distinct surviving participating SPs")
    infantry_loss = count - len(selected)
    if infantry_loss > force["infantry"]:
        raise ValueError("Selected casualty allocation cannot satisfy actual losses")
    state.spaces[force["space"]].infantry[owner] -= infantry_loss
    force["infantry"] -= infantry_loss
    for cavalry in selected:
        general = _remove_cavalry(state, cavalry)
        force["generals"] = tuple(g for g in force["generals"] if g != general)
        force["cavalry"] = tuple(c for c in force["cavalry"] if c != cavalry)
        removed_cavalry.append(cavalry)
    if force["army"] and force["army"] in state.armies:
        army = state.armies[force["army"]]
        actual_losses = infantry_loss + len(removed_cavalry)
        if force["elite"] and actual_losses >= 2:
            army["elite"] -= 1
        if _sp(force) == 0:
            _remove_army(state, force["army"], transactions, "zero SP after battle casualties")
            for general in list(force["generals"]):
                _track_general(state, general)
            force["generals"] = ()
            force["commander"] = None
            force["army"] = None
    if _sp(force) == 0:
        for general in list(force["generals"]):
            _track_general(state, general)
        force["generals"] = ()
        force["commander"] = None
    return {"infantry_losses": infantry_loss, "cavalry_losses": removed_cavalry,
            "general_casualty": victim}


def merge_armies(state, location, side, arriving, transactions, context=None):
    """5.24: two friendly Armies end a move or retreat in one space; one is removed.

    Settled ruling for the owner's choice: the Army whose commander has the
    lower political rating is removed (the smaller 5.24 penalty), the arriving
    Army on a tie. The removed Army costs its 12.7 SW (Union 10, Confederacy 5)
    plus its commander's political rating (5.24). Its generals leave play
    until next turn (Confederate cavalry generals for three turns) and its
    elite units go with it (Q&A 7/2013); only its SP join the remaining Army,
    which then meets 5.29: the opponent removes any excess generals.
    """
    space = state.spaces[location]
    stationary = space.army
    if stationary is None or stationary == arriving:
        state.armies[arriving].pop("transit_with", None)
        return None
    a, b = state.armies[arriving], state.armies[stationary]
    if a["side"] != side or b["side"] != side:
        raise ValueError("Only two friendly Armies merge under 5.24")

    def rating(army):
        commander = army.get("commander")
        return (state.generals[commander]["political"] or 0) if commander else 0

    removed = arriving if rating(a) <= rating(b) else stationary
    kept = stationary if removed == arriving else arriving
    penalty = rating(state.armies[removed])
    gone = state.armies.pop(removed)
    # 5.24 (and Q&A 7/2013): the removed Army's generals leave play and
    # return next turn (Confederate cavalry generals in three turns); its
    # elite units go with it; only its SP join the remaining Army. A Cavalry
    # Brigade's general leaves and its SP stays as an infantry SP, the inverse
    # of a cavalry general's arrival on an infantry SP (10.6).
    converted = 0
    for unit in list(gone.get("cavalry", ())):
        if unit in state.cavalry and state.cavalry[unit]["space"] == location:
            converted += state.cavalry[unit].get("sp", 1)
            space.infantry[side] += state.cavalry[unit].get("sp", 1)
            _remove_cavalry(state, unit)
    for name in [gone.get("commander"), *gone.get("subordinates", ())]:
        if name and name in space.generals and not state.generals[name]["cavalry"]:
            _track_general(state, name)
    keep = state.armies[kept]
    keep.pop("transit_with", None)
    keep["space"] = location
    space.army = kept
    # The space and converted SP are public record; a Campaign ledger audits
    # each infantry SP and gives the converted ones identities (campaign.py).
    state.army_return_track.append({"name": removed, "side": side, "return_turn": state.turn + 1,
                                    "cause": "5.24 two Armies in one space", "space": location,
                                    "brigade_sp_to_infantry": converted})
    _sw(state, side, -10 if side == "USA" else -5, "12.7 Army removed: 5.24 two Armies in " + location, transactions)
    if penalty:
        _sw(state, side, -penalty, "5.24 removed Army commander's political rating", transactions)
    own = [g for g in space.generals if state.generals[g]["side"] == side]
    if keep.get("commander") is None:
        regulars = [g for g in own if not state.generals[g]["cavalry"]]
        if regulars:
            best = max(state.generals[g]["political"] or 0 for g in regulars)
            keep["commander"] = sorted(g for g in regulars if (state.generals[g]["political"] or 0) == best)[0]
    keep["subordinates"] = [g for g in own if g != keep.get("commander")]
    keep["cavalry"] = [c for c in space.cavalry if state.cavalry[c]["side"] == side]
    ctx = dict(context or {})
    if not ctx.get("choose_excess_generals"):
        from .phase_actions import choose_excess_generals
        ctx["choose_excess_generals"] = choose_excess_generals
    others = [g for g in own if g != keep.get("commander") and not state.generals[g]["cavalry"]]
    if others:
        top = max(state.generals[g]["political"] or 0 for g in others)
        tied = sorted(g for g in others if (state.generals[g]["political"] or 0) == top)
        second = keep.get("second_in_command") if keep.get("second_in_command") in tied else tied[0]
        ctx["second_in_command"] = {**ctx.get("second_in_command", {}), kept: second}
    _repair_density(state, location, side, ctx)
    return {"removed": removed, "kept": kept, "penalty": penalty}


def _relocate(state, force, destination, transactions=None, context=None):
    origin, owner = force["space"], force["side"]
    if origin == destination:
        return
    mark = state.__dict__.get("_in_transit")
    if mark and mark.get("space") == origin and set(mark.get("generals", ())) == set(force["generals"]):
        # The moving force (military._mark_transit) goes on with its move.
        state.__dict__["_in_transit"] = {**mark, "space": destination, "generals": tuple(force["generals"]),
                                         "sp": force["infantry"] + len(force["cavalry"]), "army": force["army"]}
    merge_into = None
    if force["army"] and state.spaces[destination].army is not None:
        if state.armies[state.spaces[destination].army]["side"] != owner:
            raise ValueError("A surviving enemy Army still occupies this battle destination")
        merge_into = state.spaces[destination].army
    state.spaces[origin].infantry[owner] -= force["infantry"]
    state.spaces[destination].infantry[owner] += force["infantry"]
    for general in force["generals"]:
        state.spaces[origin].generals.remove(general)
        state.spaces[destination].generals.append(general)
        state.generals[general]["space"] = destination
    for cavalry in force["cavalry"]:
        state.spaces[origin].cavalry.remove(cavalry)
        state.spaces[destination].cavalry.append(cavalry)
        state.cavalry[cavalry]["space"] = destination
    if force["army"]:
        # Leave the origin: an Army passing through a friendly Army's space
        # (5.24 transit) leaves the host's marker in place.
        if state.spaces[origin].army == force["army"]:
            state.spaces[origin].army = None
        state.armies[force["army"]].pop("transit_with", None)
    if force["army"] and merge_into is not None:
        state.armies[force["army"]]["space"] = destination
        state.armies[force["army"]]["transit_with"] = merge_into
        result = merge_armies(state, destination, owner, force["army"],
                              transactions if transactions is not None else [], context)
        if result and result["removed"] == force["army"]:
            force["army"] = None
            force["kind"] = "CORPS" if any(not state.generals[g]["cavalry"] for g in force["generals"]) else force["kind"]
    elif force["army"]:
        state.spaces[destination].army = force["army"]
        state.armies[force["army"]]["space"] = destination
    elif state.spaces[destination].army is not None:
        army = state.armies[state.spaces[destination].army]
        if army["side"] != owner:
            raise ValueError("A surviving enemy Army still occupies this battle destination")
        for general in force["generals"]:
            if general != army["commander"] and general not in army["subordinates"]:
                army["subordinates"].append(general)
        for cavalry in force["cavalry"]:
            if cavalry not in army["cavalry"]:
                army["cavalry"].append(cavalry)
    if state.spaces[origin].army is not None:
        source_army = state.armies[state.spaces[origin].army]
        source_army["subordinates"] = [g for g in source_army.get("subordinates", [])
                                       if g in state.spaces[origin].generals]
        source_army["cavalry"] = [c for c in source_army.get("cavalry", [])
                                  if c in state.spaces[origin].cavalry]
    force["space"] = destination


def _repair_density(state, space_name, side, context):
    space = state.spaces[space_name]
    generals = [g for g in space.generals if state.generals[g]["side"] == side]
    actual_sp = space.infantry[side] + sum(state.cavalry[c]["side"] == side for c in space.cavalry)
    army = state.armies.get(space.army)
    limit = actual_sp + (3 if army else 1)
    if actual_sp == 0 and not army and not (space.fort == side or space.coastal_fort):
        for name in generals:
            _track_general(state, name)
        return
    excess = max(0, len(generals) - limit)
    if not excess:
        return
    protected = {army.get("commander")} if army else set()
    if army:
        noncommanders = [g for g in generals if g != army.get("commander") and not state.generals[g]["cavalry"]]
        if noncommanders:
            top = max(state.generals[g]["political"] for g in noncommanders)
            tied = [g for g in noncommanders if state.generals[g]["political"] == top]
            second = context.get("second_in_command", {}).get(space.army, army.get("second_in_command"))
            if second is None and len(tied) == 1:
                second = tied[0]
            if second not in tied:
                raise RulesBlocked("The owning second-in-command tie must be bound before enemy excess removal",
                                   subsystem="battle_organization", details={"army": space.army, "choices": tied})
            protected.add(second)
    eligible = [g for g in generals if not state.generals[g]["cavalry"]
                and g not in protected]
    if len(eligible) < excess:
        raise RulesBlocked("Insufficient removable generals for actual postbattle density",
                           subsystem="battle_organization")
    selector = context.get("choose_excess_generals")
    if selector is None:
        if len(eligible) != excess:
            raise RulesBlocked("Enemy must choose the actual excess generals",
                               subsystem="battle_organization", details={"eligible": eligible, "count": excess})
        selected = eligible
    else:
        selected = selector(state.public_view(_enemy(side)), side, tuple(eligible), excess)
    if len(selected) != excess or len(set(selected)) != excess or any(g not in eligible for g in selected):
        raise ValueError("Excess-general choice violates actual owner/eligibility/count")
    for name in selected:
        _track_general(state, name)


def _follow_transit_mark(state, forces):
    """Keep the mid-move mark (military._mark_transit) on its force's survivors."""
    mark = state.__dict__.get("_in_transit")
    if not mark or not mark.get("generals"):
        return
    marked = set(mark["generals"])
    for force in forces:
        if force.get("army") and force["army"] == mark.get("army") or \
                (force["generals"] and set(force["generals"]) <= marked):
            if _sp(force):
                state.__dict__["_in_transit"] = {"space": force["space"], "generals": tuple(force["generals"]),
                                                 "sp": _sp(force), "army": force.get("army")}
            else:
                state.__dict__.pop("_in_transit", None)
            return


def _refresh_force(state, force):
    """Do not return casualties/reassigned leaders as surviving components."""
    place = force["space"]
    force["generals"] = tuple(g for g in force["generals"] if state.generals[g].get("space") == place)
    force["cavalry"] = tuple(c for c in force["cavalry"] if c in state.cavalry and state.cavalry[c]["space"] == place)
    if force["commander"] not in force["generals"]:
        force["commander"] = None
    if force.get("army") not in state.armies:
        force["army"] = None
    if not force["army"] and not force["generals"]:
        force["kind"] = "DIVISION"


def _retreat(state, force, battle_space, attacker_origin, context, transactions):
    owner = force["side"]
    attacking_retreat = force["space"] == attacker_origin
    naval_execution = None
    if attacking_retreat:
        # Attacker already remains at its actual approach. No route choice or
        # defender priorities can grant a different land destination.
        destination = attacker_origin
    else:
        provider = context.get("retreat_provider")
        choices = provider(state, owner, battle_space, attacker_origin) if provider else context.get("retreat_choices", {}).get(owner)
        if choices is None or not hasattr(choices, "validate_for"):
            raise RulesBlocked("Required defender retreat has no complete actual route assessment",
                               subsystem="battle_retreat")
        choices.validate_for(state, owner, battle_space, attacker_origin)
        best = choices.highest_priority()
        if not best:
            removed = remove_destroyed_force(state, owner, force["space"], formation=force,
                                             cause="7.63 no legal retreat; surrender")
            transactions.extend(removed["sw_transactions"])
            force.update(infantry=0, generals=(), cavalry=(), army=None, commander=None)
            return {"surrendered": True, "destination": None, "additional_loss": 0}
        selector = context.get("choose_retreat")
        if len(best) == 1:
            selected = best[0]
        elif selector:
            selected = selector(state.public_view(best[0].chooser), choices)
        else:
            raise RulesBlocked("Retreat destination requires the legal chooser's decision",
                               subsystem="battle_retreat_choice", details={"choices": [asdict(x) for x in best]})
        if selected not in best:
            raise ValueError("Retreat must use a highest-priority legal choice")
        if selected.naval:
            executor = context.get("naval_retreat_executor")
            if executor is None:
                raise RulesBlocked("Selected naval retreat needs its actual naval displacement executor",
                                   subsystem="naval_retreat")
            naval_execution = executor(state, force, battle_space, attacker_origin, selected)
            if not isinstance(naval_execution, dict) or naval_execution.get("destination") != selected.destination:
                raise RulesBlocked("Naval retreat executor did not return its actual destination",
                                   subsystem="naval_retreat")
            transactions.extend(naval_execution.get("sw_transactions", ()))
            if force.get("space") != selected.destination:
                raise RulesBlocked("Naval retreat did not update the surviving whole force",
                                   subsystem="naval_retreat")
        destination = selected.destination
        if not selected.naval:
            _relocate(state, force, destination, transactions, context)
    # 7.61: retreating "onto an enemy PC" costs one SP. A space that began the
    # game under enemy control counts as holding an enemy PC (glossary, PC
    # markers), so the test is control, for the defender as for the attacker.
    penalty = state.spaces[destination].control == _enemy(owner) and not context.get("naval", False)
    if penalty:
        before = state.spaces[destination].infantry[owner]
        chosen = context.get("retreat_cavalry_losses", {}).get(owner, ())
        if not chosen and not force["infantry"] and force["cavalry"]:
            # A cavalry-only force takes its own 7.61 loss too (its Brigade SP).
            chosen = (force["cavalry"][0],)
        losses = apply_force_loss(state, owner, destination, 1, cavalry_losses=chosen,
                                  cause="7.61 retreat onto enemy PC", context=context)
        transactions.extend(losses["sw_transactions"])
        #7.61 consolidates first; the owner takes an infantry loss from the
        #retreating force itself when it has infantry, so a Campaign's other
        #components keep their SP (a merged stack absorbs it otherwise).
        lost = before - state.spaces[destination].infantry[owner]
        force["infantry"] = max(0, min(force["infantry"] - lost, state.spaces[destination].infantry[owner]))
        force["generals"] = tuple(g for g in force["generals"] if state.generals[g].get("space") == destination)
        force["cavalry"] = tuple(c for c in force["cavalry"] if c in state.cavalry)
        if force["army"] not in state.armies:
            force["army"] = None
    _repair_density(state, destination, owner, context)
    result = {"surrendered": False, "destination": destination, "additional_loss": int(penalty)}
    if naval_execution is not None:
        result["naval_execution"] = deepcopy(naval_execution)
    return result


def remove_destroyed_force(state, side, space, *, formation=None, cause="battle"):
    """Remove actual selected pieces and schedule normal general/Army returns.

    This mutating helper is intended inside the caller's uncommitted work clone.
    It provides no permission to attack or surrender a force.
    """
    force = deepcopy(formation) if formation else defending_formation(state, side, space)
    force["space"] = space
    transactions = []
    state.spaces[space].infantry[side] -= force["infantry"]
    for cavalry in tuple(force["cavalry"]):
        _remove_cavalry(state, cavalry)
    if force["army"]:
        _remove_army(state, force["army"], transactions, cause)
    for general in tuple(force["generals"]):
        if state.generals[general].get("space") is not None:
            _track_general(state, general)
    return {"side": side, "space": space, "infantry": force["infantry"],
            "cavalry": list(force["cavalry"]), "generals": list(force["generals"]),
            "army": force["army"], "cause": cause, "sw_transactions": transactions}


def apply_force_loss(state, side, space, count, *, cavalry_losses=(), cause="event", context=None):
    """Apply real selected SP losses, Army elimination and general support.

    Mutates only the supplied work state.  The caller owns atomicity and the
    rule/card that authorized this loss; no event or battle is fabricated here.
    """
    context = context or {}
    if type(count) is not int or count < 0:
        raise ValueError("Actual losses must be a nonnegative integer")
    # These losses use actual SP identities, not a combat rating/commander.
    # A tied Corps command must still be chosen when a battle needs it.
    stack = state.spaces[space]
    infantry = stack.infantry[side]
    cavalry = tuple(c for c in stack.cavalry if state.cavalry[c]["side"] == side)
    if count > infantry + len(cavalry):
        raise ValueError("Cannot lose more actual SP than present")
    cav = tuple(cavalry_losses)
    if len(set(cav)) != len(cav) or any(c not in cavalry for c in cav) or len(cav) > count:
        raise ValueError("Selected cavalry losses must be present distinct SPs")
    infantry_loss = count - len(cav)
    if infantry_loss > infantry:
        raise RulesBlocked("Actual loss requires the owning cavalry-SP choice", subsystem="casualty_choice")
    transactions = []
    state.spaces[space].infantry[side] -= infantry_loss
    for name in cav:
        _remove_cavalry(state, name)
    total = state.spaces[space].infantry[side] + sum(state.cavalry[c]["side"] == side for c in state.spaces[space].cavalry)
    if total == 0 and state.spaces[space].army:
        army = state.spaces[space].army
        _remove_army(state, army, transactions, cause)
        for general in list(state.spaces[space].generals):
            if state.generals[general]["side"] == side:
                _track_general(state, general)
    _repair_density(state, space, side, context)
    return {"side": side, "space": space, "infantry_losses": infantry_loss,
            "cavalry_losses": list(cav), "cause": cause, "sw_transactions": transactions}


def resolve_land_battle(state, formation, origin, destination, context=None):
    """Resolve one real land encounter atomically using its actual seeded dice."""
    context = context or {}
    prepared = prepare_land_battle(state, formation, origin, destination, context)
    work = state.clone()
    attacker, defender = deepcopy(prepared.attacker), deepcopy(prepared.defender)
    rng = random.Random()
    rng.setstate(work.dice_rng_state)
    a_die, d_die = rng.randint(1, 6), rng.randint(1, 6)
    outcome = resolve_roll(prepared.inputs, a_die, d_die)
    rolls = [{"purpose": "battle", "attacker_die": a_die, "defender_die": d_die}]
    victims = {}
    for role, force, other in (("attacker", attacker, defender), ("defender", defender, attacker)):
        victims[force["side"]] = _casualty(work, force, other, outcome, role, prepared, rng, rolls)
    transactions, casualties = [], {}
    for role, force in (("attacker", attacker), ("defender", defender)):
        loss = _sp(force) - outcome[role + "_sp_before_retreat"]
        casualties[force["side"]] = _selected_loss(work, force, loss, victims[force["side"]], context, transactions)
        _reconcile_command(work, force, context)
    # A force mid-move keeps its mark on its survivors through the casualties
    # (a retreat menu reads the state before the battle ends).
    _follow_transit_mark(work, (attacker, defender))
    winner = attacker["side"] if outcome["battle_winner"] == "attacker" else defender["side"]
    if prepared.inputs.size == "large":
        _sw(work, winner, 3, "12.3 large battle victory", transactions)
        _sw(work, _enemy(winner), -5, "12.3 large battle defeat", transactions)
    record_union_battle_victory_while_ep_held(work,
        total_prebattle_sp=prepared.inputs.attacker_sp + prepared.inputs.defender_sp, winner=winner)
    retreats = {}
    occupied = outcome["occupation"]
    continue_allowed = outcome["may_continue_before_other_checks"]
    # General casualties can remove a last cavalry SP after CRT survival was
    # determined. Re-evaluate7.33 occupancy without creating a second7.34 rescue.
    if _sp(attacker) == 0:
        occupied, continue_allowed = ("defender" if _sp(defender) or prepared.inputs.defender_fort else "none"), False
    elif _sp(defender) == 0:
        if outcome["battle_winner"] == "defender" and prepared.inputs.defender_fort:
            occupied, continue_allowed = "defender", False
        else:
            occupied = "attacker"
            if outcome["battle_winner"] == "defender":
                continue_allowed = not prepared.inputs.defender_general and prepared.inputs.attacker_sp > 2 * prepared.inputs.defender_sp and attacker["kind"] in {"ARMY", "CORPS"}
    if prepared.inputs.naval:
        continue_allowed = False
        if outcome["battle_winner"] == "defender":
            occupied = "defender" if _sp(defender) or prepared.inputs.defender_fort else "none"
    if occupied == "attacker" and _sp(defender):
        retreats[defender["side"]] = _retreat(work, defender, destination, origin, context, transactions)
    elif occupied in {"defender", "none"} and _sp(attacker):
        retreats[attacker["side"]] = _retreat(work, attacker, destination, origin, context, transactions)
        if prepared.inputs.naval and context.get("ran_guns", False):
            losses = apply_force_loss(work, attacker["side"], origin, 1,
                cavalry_losses=context.get("retreat_cavalry_losses", {}).get(attacker["side"], ()),
                cause="6.32 failed assault after passing Confederate fort", context=context)
            transactions.extend(losses["sw_transactions"])
            attacker["infantry"] = min(attacker["infantry"], work.spaces[origin].infantry[attacker["side"]])
            attacker["cavalry"] = tuple(c for c in attacker["cavalry"] if c in work.cavalry)
            attacker["generals"] = tuple(g for g in attacker["generals"] if work.generals[g].get("space") == origin)
            if attacker["army"] not in work.armies:
                attacker["army"] = None
            retreats[attacker["side"]]["running_guns_additional_loss"] = 1
    if occupied == "attacker" and _sp(attacker):
        _relocate(work, attacker, destination)
    if prepared.inputs.naval:
        #6.7 Hunley is spent by this use even when the invasion fails.
        work.spaces[destination].naval_weapons = {
            k: v for k, v in work.spaces[destination].naval_weapons.items()
            if str(k).lower().replace("_", " ") not in {"hunley", "submarine"}}
    if occupied == "attacker" and _sp(attacker) and attacker["side"] == "USA":
        #6.7 actual surviving Union occupation removes local CSA weapons.
        work.spaces[destination].naval_weapons = {
            k: v for k, v in work.spaces[destination].naval_weapons.items() if v != "CSA"}
    # Eliminated defending generals have left; a surviving zero-SP fort remains.
    for force in (attacker, defender):
        if _sp(force):
            _repair_density(work, force["space"], force["side"], context)
        _refresh_force(work, force)
    _follow_transit_mark(work, (attacker, defender))
    if victims.get(attacker["side"]) == prepared.attacker["commander"]:
        continue_allowed = False
    if attacker["kind"] not in {"ARMY", "CORPS"} or _sp(attacker) == 0 or attacker["space"] != destination:
        continue_allowed = False
    mark = work.__dict__.get("_in_transit")
    if not continue_allowed and mark and set(mark.get("generals", ())) <= set(attacker["generals"]) \
            and mark.get("generals"):
        # The battle ends the move: the survivors are now part of whatever
        # stack they stand in (after a 7.61 retreat that stack has already
        # shared the loss), so the full 5.29/5.34 checks apply to it again.
        work.__dict__.pop("_in_transit", None)
    work.dice_rng_state = rng.getstate()
    sections = ["7.3", "7.4", "7.5", "7.6", "7.7", "7.8", "12.3", "12.7"]
    if prepared.inputs.naval:
        sections.extend(("6.32", "6.41", "6.42", "6.7", "6.81", "8.12"))
    details = {"source_sections": sections,
               "inputs": asdict(prepared.inputs), "drm": prepared.drm,
               "supply_evidence": prepared.supply_evidence, "rolls": rolls,
               "outcome": outcome, "casualties": casualties, "retreats": retreats,
               "sw_transactions": transactions, "winner": winner,
               "occupation": occupied, "continue_allowed": continue_allowed,
               "operation_capture_dependencies": ["actual counter-fort removal/return and12.11SW",
                    "actual11.22capital consequences at the correct battle-win condition",
                    "later separate Army/OC/phase PC conversion; occupation does not flip PC"]}
    work.logs.append({"kind": "battle", "side": attacker["side"], "attacker_side": attacker["side"], "winner": winner,
                      "size": prepared.inputs.size, "turn": work.turn,
                      "strategy_round": work.strategy_round,
                      "own_round_serial": work.normal_round[attacker["side"]] + 1,
                      "armies": {prepared.attacker["side"]: prepared.attacker["army"],
                                 prepared.defender["side"]: prepared.defender["army"]},
                      "owning_normal_round": {s: work.normal_round[s] + int(s == attacker["side"])
                                              for s in ("USA", "CSA")},
                      "normal_round": deepcopy(work.normal_round), "details": details})
    # Known17.21 is an actual immediate checkpoint. Other victory dependencies
    # are untouched by battles until physical captures/conversions occur.
    if work.scenario == "campaign" and work.sw["CSA"]["value"] <= 0:
        work.game_over = True
        work.result = {"winner": "USA", "rule": "17.21", "checkpoint": "after_effect",
                       "reason": "Confederate SW is at or below zero after actual battle effects"}
    work.validate()
    state.replace_with(work)
    # The mid-move mark is not a saved field: carry the battle's update of it.
    if "_in_transit" in work.__dict__:
        state.__dict__["_in_transit"] = work.__dict__["_in_transit"]
    else:
        state.__dict__.pop("_in_transit", None)
    return {"location": attacker["space"] if _sp(attacker) else None,
            "surviving_formation": attacker if _sp(attacker) else None,
            "continue_allowed": continue_allowed, "entry_consumed": True, "details": details}


def resolve_amphibious_battle(state, formation, origin, destination, context=None):
    """Union assault counterpart; payment/route/running-guns belong to naval actions."""
    return resolve_land_battle(state, formation, origin, destination, {**(context or {}), "naval": True})
