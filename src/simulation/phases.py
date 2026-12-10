"""Atomic political occupation, weariness and attrition phase components.

Legal LOC/source queries are explicit dependencies, never an all-in-supply
assumption. These components do not implement state-control/Mississippi scoring,
capital replacement choices, or all attrition casualty/organizational choices.
A required unresolved consequence raises RulesBlocked and rolls back the phase.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Callable, Any

from .state import WorldState, RulesBlocked, SIDES
from .turns import EffectReceipt, TurnDriver, record_union_battle_victory_while_ep_held
from ..phase_math import StrategicWill, apply_gain, apply_loss, compute_attrition

#2024 6.62.4/6.84, exact supplied physical-space identifiers.
COASTAL_PORTS = {
    "Fort Morgan": "Mobile",
    "Forts St. Philip/Jackson": "New Orleans",
    "Fort Pickens": "Pensacola",
    "Fort Gadson": "Columbus, GA",
    "Fort Pulaski": "Savannah",
    "Fort Sumter": "Charleston, SC",
    "Fort Fisher": "Wilmington, NC",
    "Fort Monroe": "Norfolk",
}
VALLEY = ("Winchester, VA", "Staunton", "Strasburg")


def _loc_status(value):
    """Accept explicit tri-state or SupplyResolver.loc's evidence result."""
    if value is True:
        return True
    if value is False:
        return False
    if value is None:
        return None
    status = value.get("status") if isinstance(value, dict) else getattr(value, "status", None)
    if status == "supplied":
        return True
    if status == "out_of_supply":
        return False
    if status == "unknown":
        return None
    raise ValueError("LOC provider must return true,false,unknown or a SupplyResult")


def _query_loc(provider, state, side, name, checks):
    if provider is None:
        raise RulesBlocked("Required actual LOC resolver is unavailable", subsystem="supply", details={"side":side,"space":name})
    raw = provider(state, side, name)
    status = _loc_status(raw)
    evidence = raw.to_dict() if hasattr(raw, "to_dict") else raw if isinstance(raw, dict) else {"status":status}
    checks.append({"side":side,"space":name,"result":evidence})
    return status


def _sw(state, side, amount, cause, transactions):
    old = StrategicWill(**state.sw[side])
    new = apply_gain(old, amount) if amount >= 0 else apply_loss(old, -amount)
    state.sw[side] = asdict(new)
    transactions.append({"side":side,"base":amount,"cause":cause,"before":asdict(old),"after":asdict(new)})


def _checkpoint(state, phase, *, resource_victory_status=None):
    if state.scenario != "campaign":
        return
    if state.sw["CSA"]["value"] <= 0:
        state.game_over = True
        state.result = {"winner":"USA","rule":"17.21","checkpoint":phase,
                        "reason":"Confederate SW is at or belowzero at the actual completed Political Control step"}
        return
    #A known surviving resource proves17.22 false, irrespective of other unknowns.
    if any(s.resource_value is not None and s.resource_value > 0 and not s.resource_destroyed for s in state.spaces.values()):
        return
    #Every Confederate resource is destroyed. 10.52 opens a Blockade Runner
    #port only through a LOC to an undestroyed resource (or to another open
    #port, itself so traced), so every port is now closed: 17.22 is met.
    result = True if resource_victory_status is None else resource_victory_status(state)
    if result is None:
        raise RulesBlocked("17.22 resource/port ending remains unknown",subsystem="victory")
    if type(result) is not bool:
        raise ValueError("Resource-victory predicate must return true,false orunknown")
    if result:
        state.game_over = True
        state.result = {"winner":"USA","rule":"17.22","checkpoint":phase,
                        "reason":"All Confederate resource spaces destroyed, so every Blockade Runner port is closed (10.52)"}


def _resource_value(state, name, provider):
    space = state.spaces[name]
    #Only originalConfederate spaces have printed Confederate resources.
    if space.home_side != "CSA" or space.coastal_fort:
        return 0
    value = provider(state, name) if provider is not None else space.resource_value
    if provider is not None and space.resource_value is not None and value is not None and value != space.resource_value:
        raise RulesBlocked("Resource provider conflicts with the declared component profile",subsystem="component_metadata",details={"space":name,"declared":space.resource_value,"provided":value})
    if value is None:
        raise RulesBlocked("Resource/non-resource identity is not certified",subsystem="component_metadata",details={"space":name})
    if isinstance(value,bool) or not isinstance(value,int) or value < 0:
        raise ValueError("Printed resource value must be nonnegative integer orunknown")
    return value


def _capture_coastal(state, name, side, transactions, captures):
    space = state.spaces[name]
    previous = space.control
    if previous == side:
        return
    if side != "USA":
        # Settled ruling: 6.82 lets the Confederacy regain a coastal fort only
        # at Fort Monroe (by land) or with Galveston (#115). 12.11 prints SW
        # only for a Confederate loss, so a Confederate capture changes control
        # and no SW.
        if previous != "USA":
            raise RulesBlocked("Coastalfort previouscontrol is unresolved",subsystem="coastal_control",details={"space":name})
        space.pc = None if space.home_side == "CSA" else "CSA"
        captures.append(name)
        return
    #2024 12.11 applied once onactualConfederatecoastalcontrolchange.
    if previous != "CSA":
        raise RulesBlocked("Coastalfort previouscontrol is unresolved",subsystem="coastal_control",details={"space":name})
    space.pc = "USA"
    captures.append(name)
    _sw(state,"USA",1,"capture "+name,transactions)
    _sw(state,"CSA",-1,"capture "+name,transactions)
    #5.72 explicitly treats actual fort capture as a qualifying medium battle
    #for Emancipation, irrespective of the force's physical SP count.
    record_union_battle_victory_while_ep_held(state,total_prebattle_sp=6,winner='USA')


def resolve_political_pc(state: WorldState, loc: Callable, *, resource_values=None,
                         resource_victory_status=None) -> EffectReceipt:
    """2024 3.42step1/11.1 occupation, resource and empty-associated-fort effects.

    Infantry conversions reach a dynamicLOC fixed point; false means actually
    OOS, unknown blocks. Each provider sees the currently changed clone. All
    step1SW effects modeled here areUnion gains/CSA losses, so their same-sign
    order does not change the actual12.4 final result.
    """
    if state.phase != "political_pc" or state.game_over:
        raise ValueError("Occupation conversion occurs only in its actual PC step")
    work=state.clone();checks=[];conversions=[];resources=[];captures=[];removals=[];transactions=[]
    #AlegalcavalryPCremovalcanopenaLOCforlatermandatoryinfantryconversion
    #(5.53/11.1). Resolveitbeforeaskingtheinfantryfixedpoint, notafteritends.
    for name,space in sorted(work.spaces.items()):
        for side in SIDES:
            enemy="CSA" if side == "USA" else "USA"
            present=any(work.cavalry[c]["side"] == side for c in space.cavalry)
            if present and space.pc == enemy and space.home_side in {None,side}:
                space.pc=None
                removals.append({"space":name,"side":side})
    pending={(name,side) for name,s in work.spaces.items() for side in SIDES
             if s.infantry[side] > 0 and s.control != side}
    while pending:
        progress=False;unknown=[]
        for name,side in sorted(pending):
            space=work.spaces[name]
            supplied=_query_loc(loc,work,side,name,checks)
            if supplied is None:
                unknown.append((name,side));continue
            if not supplied:
                continue
            if space.fort is not None and space.fort != side:
                raise RulesBlocked("Prior fort battle/capture has unresolved counter/SW effects",subsystem="fort_capture",details={"space":name})
            value=_resource_value(work,name,resource_values) if side == "USA" else 0
            if space.coastal_fort:
                _capture_coastal(work,name,side,transactions,captures)
            else:
                #Native-side recovery removes enemyPC rather than installinga redundant marker.
                space.pc=None if space.home_side == side else side
            conversions.append({"space":name,"side":side})
            if side == "USA" and value and not space.resource_destroyed:
                space.resource_value=value;space.resource_destroyed=True
                if name not in work.destroyed_resources:work.destroyed_resources.append(name)
                resources.append({"space":name,"value":value})
                _sw(work,"USA",value,"destroy "+name,transactions)
                _sw(work,"CSA",-value,"destroy "+name,transactions)
            pending.remove((name,side));progress=True
            #6.84 a newlyUnioncontrolled port also flipsitsactuallyungarrisonedCSAcoastalfort.
            if side == "USA":
                for fort,port in COASTAL_PORTS.items():
                    if port != name:continue
                    f=work.spaces[fort]
                    total=sum(f.infantry.values())+sum(work.cavalry[c]["sp"] for c in f.cavalry)
                    if f.control == "CSA" and total == 0:
                        if f.generals:
                            raise RulesBlocked("Associated emptyfort has unhandled general consequences",subsystem="coastal_capture",details={"space":fort})
                        _capture_coastal(work,fort,"USA",transactions,captures)
        if not progress:
            if unknown:
                raise RulesBlocked("Required infantryPC eligibility has unknownLOC",subsystem="supply",details={"pending":[{"space":n,"side":s} for n,s in unknown]})
            break
    _checkpoint(work,"political_pc",resource_victory_status=resource_victory_status)
    work.validate()
    state.replace_with(work)
    return EffectReceipt("political-occupation-conversion",("3.42.1","11.1","5.53","6.84","12.2","12.4","12.11"),
        details={"conversions":conversions,"resources_destroyed":resources,"coastal_captures":captures,
                 "cavalry_pc_removals":removals,"sw_transactions":transactions,"supply_checks":checks,
                 "not_resolved_here":["state control and Mississippi step2","capital replacement choices"]})


def resolve_capital_presence_only(state: WorldState) -> EffectReceipt:
    """Pass the segment only when no capital needs replacement; otherwiseblock."""
    if state.phase != "capital_relocation" or state.game_over:
        raise ValueError("Capital segment is not current")
    for side,name in state.capitals.items():
        if name is None:
            raise RulesBlocked("Actual capital-replacement choice/effects are not implemented",subsystem="capital_relocation",details={"side":side})
        enemy="CSA" if side == "USA" else "USA"
        space=state.spaces[name]
        if space.control != side or space.infantry[enemy] or any(state.cavalry[c]["side"] == enemy for c in space.cavalry):
            raise RulesBlocked("Unresolved capital flight from previous action",subsystem="capital_relocation",details={"side":side,"space":name})
    return EffectReceipt("no-capital-replacement-needed",("3.41","11.22"))


def resolve_weariness(state: WorldState, *, resource_victory_status=None) -> EffectReceipt:
    """ActualFall12.9 penalties; unresolved fort-return timing blocks explicitly."""
    if state.phase != "political_weariness" or state.game_over:
        raise ValueError("Weariness occurs inactualPC step3")
    work=state.clone();transactions=[]
    for entry in work.fort_return_track:
        due=entry.get('return_turn')
        if type(due) is not int or due<=work.turn:
            raise RulesBlocked("Due/undated fort return needs its actual Reinforcement Phase adapter",subsystem="fort_returns")
        #6.86 keeps a fort destroyed this turn on the track until the end of
        #the next Reinforcement Phase; that pending counter does not prevent
        #this turn's actual weariness/attrition phases from being completed.
    if work.turn % 3 == 0:
        _sw(work,"USA",-5,"Fall war weariness",transactions)
        if work.emancipation:
            _sw(work,"CSA",-5,"Fall war guilt afterEP",transactions)
    _checkpoint(work,"political_weariness",resource_victory_status=resource_victory_status)
    work.validate();state.replace_with(work)
    return EffectReceipt("Fall-weariness-and-guilt",("3.42.3","12.9","12.4"),details={"transactions":transactions})


def resolve_attrition(state: WorldState, loc: Callable, *, coastal_forage_exempt: bool | None = None,
                      shenandoah_resolved: bool = False) -> EffectReceipt:
    """9.1 then9.2 atactualnewstrength; only fullyresolved infantry lossescommit.

    If a loss presents cavalry-removal or excess-general consequences, this
    milestone blocks until the actual choice/return-track handler exists.
    Coastal8.3/9.2 ambiguity is required only when it changes losses. Thecaller
    must separatelyresolve8.42's one-force supply choice whenmaterial.
    """
    if state.phase != "attrition" or state.game_over:
        raise ValueError("Attrition occurs only initsactualphase")
    if coastal_forage_exempt is not None and type(coastal_forage_exempt) is not bool:
        raise ValueError("Coastal forage ruling must be true,false orunknown")
    work=state.clone();losses=[];checks=[]
    valley_controlled=all(work.control_of(n) == "CSA" for n in VALLEY)
    for name,space in sorted(work.spaces.items()):
        for side in SIDES:
            cav=[c for c in space.cavalry if work.cavalry[c]["side"] == side]
            total=space.infantry[side]+sum(work.cavalry[c]["sp"] for c in cav)
            if total <= 2:
                continue #Normalandforagebothzero; unknownsupplycannotchangeoutcome.
            normal=compute_attrition(total,True)
            extra=compute_attrition(normal.final_sp,True).normal_loss
            if extra == 0:
                #9.2 cannotaddalossatthisnewsize. This is NOTasupplycertificate.
                result=normal
                supply_note="not_queried: normalattritionleavesatmost2; forageoutcomeidentical"
            else:
                supplied=_query_loc(loc,work,side,name,checks)
                if supplied is None:
                    raise RulesBlocked("MaterialattritionneedsactualLOC",subsystem="supply",details={"side":side,"space":name})
                if not supplied and side == "CSA" and valley_controlled and not shenandoah_resolved:
                    regular=any(not work.generals[g]["cavalry"] and work.generals[g]["side"] == side for g in space.generals)
                    if space.army is not None or regular:
                        raise RulesBlocked("Potential8.42 one-force Shenandoah supply choice unresolved",subsystem="shenandoah_supply",details={"space":name})
                if not supplied and space.coastal_fort and coastal_forage_exempt is None:
                    raise RulesBlocked("Coastalforage8.3/9.2 rulingismaterial",subsystem="coastal_forage",details={"space":name,"after_normal":normal.final_sp})
                exempt=bool(not supplied and space.coastal_fort and coastal_forage_exempt)
                result=compute_attrition(total,supplied,forage_exempt=exempt)
                supply_note="supplied" if supplied else "out_of_supply"
            required=result.normal_loss+result.forage_loss
            if required and cav:
                raise RulesBlocked("Attritioncavalry/infantry losschoiceandbrigadereturneffectsneedactualhandler",subsystem="attrition_casualties",details={"space":name,"side":side,"losses":required})
            remaining=space.infantry[side]-required
            generals=[g for g in space.generals if work.generals[g]["side"] == side]
            if space.army is not None:
                if remaining <= 0:
                    raise RulesBlocked("ArmyeliminationgeneralreturnsandSWmustresolve",subsystem="army_elimination",details={"space":name})
                if len(generals) > remaining+3:
                    raise RulesBlocked("PostattritionexcessArmygeneralsrequiretheactualopponentchoice/timing",subsystem="general_reassignment",details={"space":name})
            elif generals and (len(generals) > remaining+1 or (remaining == 0 and not(space.fort == side or space.coastal_fort))):
                raise RulesBlocked("Postattritionstationarygeneralconsequencesrequireactualhandler",subsystem="general_reassignment",details={"space":name})
            space.infantry[side]=remaining
            losses.append({"side":side,"space":name,**asdict(result),"removed_infantry":required,"supply_evaluation":supply_note})
    work.validate();state.replace_with(work)
    return EffectReceipt("normal-then-forage-attrition",("9.1","9.2","8.3","8.42"),details={"losses":losses,"supply_checks":checks,
        "coastal_forage_exempt":coastal_forage_exempt,"shenandoah_choice_resolved":shenandoah_resolved})


def register_phase_components(driver: TurnDriver, loc: Callable, *, resource_values=None,
                              resource_victory_status=None, coastal_forage_exempt=None,
                              shenandoah_resolved=False):
    """Registeronlyimplementedcomponents; state-controlstep2remainsmandatoryblock."""
    driver.register_phase("capital_relocation",resolve_capital_presence_only)
    driver.register_phase("political_pc",lambda work:resolve_political_pc(work,loc,
        resource_values=resource_values,resource_victory_status=resource_victory_status))
    driver.register_phase("political_weariness",lambda work:resolve_weariness(work,
        resource_victory_status=resource_victory_status))
    driver.register_phase("attrition",lambda work:resolve_attrition(work,loc,
        coastal_forage_exempt=coastal_forage_exempt,shenandoah_resolved=shenandoah_resolved))
