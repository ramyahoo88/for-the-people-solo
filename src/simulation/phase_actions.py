"""Physical attrition with actual SP identities and the one-force Valley rule.

Choice providers receive the legal chooser's public view. No hidden hand,
future die or additional resource is used by the default paper preferences.
"""
from __future__ import annotations

from .state import RulesBlocked, SIDES
from .turns import EffectReceipt
from .phases import VALLEY, _query_loc
from ..phase_math import compute_attrition


def choose_excess_generals(view, affected_side, eligible, count):
    """Opponent's forced-removal preference: strongest actual combat leader."""
    def key(name):
        g=view['generals'][name]
        return (-g['offense']-g['defense'], -g['defense'], g['strategy'], name.casefold())
    return tuple(sorted(eligible,key=key)[:count])


def default_sp_losses(view, side, space, count):
    """Preserve useful cavalry while available infantry can pay actual losses."""
    row=view['spaces'][space]
    cavalry=[c for c in row['cavalry'] if view['cavalry'][c]['side']==side]
    required=max(0,count-row['infantry'][side])
    def key(name):
        general=view['generals'][view['cavalry'][name].get('general',name)]
        return (general['offense']+general['defense'],general['defense'],name.casefold())
    return tuple(sorted(cavalry,key=key)[:required])


def resolve_attrition_with_choices(state, loc, *, cavalry_selector=default_sp_losses,
                                   excess_selector=choose_excess_generals,
                                   valley_space=None, valley_loc=None,
                                   coastal_forage_exempt=None):
    """9.1 then9.2 at new strength, with real cavalry/leader consequences.

    ``valley_space`` selects the sole8.42 force. ``valley_loc`` must witness
    its real8.1 path to one of the three controlled Valley spaces. Unproved
    negative Valley eligibility remains an explicit blocker when material.
    """
    from .battle import apply_force_loss
    if state.phase!='attrition' or state.game_over:
        raise ValueError('Use the actual Attrition Phase')
    if coastal_forage_exempt is not None and type(coastal_forage_exempt) is not bool:
        raise ValueError('Coastal forage interpretation is true,false or unknown')
    if valley_space is not None and valley_space not in state.spaces:
        raise ValueError('Actual Valley-supplied force location required')
    work=state.clone(); records=[]; checks=[]
    valley_available=(all(work.control_of(n)=='CSA' for n in VALLEY)
                      and not work.event_flags.get('shenandoah_devastated',False))
    if valley_space is not None:
        chosen=work.spaces[valley_space]
        regular=any(not work.generals[g]['cavalry'] and work.generals[g]['side']=='CSA' for g in chosen.generals)
        if not valley_available or not (chosen.army or regular):
            raise ValueError('8.42 chooses one Confederate Army or Corps with an available Valley')
        if _query_loc(valley_loc,work,'CSA',valley_space,checks) is not True:
            raise RulesBlocked('Chosen8.42 force needs a positive actual Valley LOC',subsystem='shenandoah_supply')
    used_valley=False
    context={'choose_excess_generals':excess_selector}
    for name in sorted(work.spaces):
        for side in SIDES:
            space=work.spaces[name]
            total=space.infantry[side]+sum(work.cavalry[c]['sp'] for c in space.cavalry if work.cavalry[c]['side']==side)
            if total<=2:continue
            normal=compute_attrition(total,True)
            losses=[]
            if normal.normal_loss:
                cav=cavalry_selector(work.public_view(side),side,name,normal.normal_loss)
                losses.append(apply_force_loss(work,side,name,normal.normal_loss,cavalry_losses=cav,
                                               cause='normal attrition9.1',context=context))
            remaining=space.infantry[side]+sum(work.cavalry[c]['sp'] for c in space.cavalry if work.cavalry[c]['side']==side)
            forage=compute_attrition(remaining,True).normal_loss
            supply_note='immaterial: new strength at most2'
            forage_paid=0
            if forage:
                supplied=_query_loc(loc,work,side,name,checks)
                if supplied is None:
                    raise RulesBlocked('Material forage requires an actual LOC result',subsystem='supply',details={'side':side,'space':name})
                supply_note='ordinary LOC' if supplied else 'out of supply'
                if not supplied and side=='CSA' and valley_available:
                    regular=any(not work.generals[g]['cavalry'] and work.generals[g]['side']=='CSA' for g in space.generals)
                    if name==valley_space:
                        supplied=True;used_valley=True;supply_note='one actual8.42 Valley source'
                    elif valley_space is None and (space.army or regular):
                        if valley_loc is None:
                            raise RulesBlocked('Potential material8.42 supply choice needs its destination LOC assessment',subsystem='shenandoah_supply')
                        status=_query_loc(valley_loc,work,'CSA',name,checks)
                        if status is not False:
                            raise RulesBlocked('Available/unknown8.42 force needs the actual one-force choice',subsystem='shenandoah_supply',details={'space':name})
                exempt=False
                if not supplied and space.coastal_fort:
                    if coastal_forage_exempt is None:
                        raise RulesBlocked('8.3/9.2 coastal forage ruling changes actual loss',subsystem='coastal_forage')
                    exempt=coastal_forage_exempt
                if not supplied and not exempt:
                    cav=cavalry_selector(work.public_view(side),side,name,forage)
                    losses.append(apply_force_loss(work,side,name,forage,cavalry_losses=cav,
                                                   cause='forage9.2',context=context))
                    forage_paid=forage
            final=space.infantry[side]+sum(work.cavalry[c]['sp'] for c in space.cavalry if work.cavalry[c]['side']==side)
            records.append({'side':side,'space':name,'initial_sp':total,'normal_loss':normal.normal_loss,
                            'after_normal':remaining,'forage_loss':forage_paid,'final_sp':final,
                            'loss_choices':losses,'supply':supply_note})
    work.validate();state.replace_with(work)
    return EffectReceipt('attrition-with-physical-casualties',('9.1','9.2','5.54','5.29','5.34','8.42'),details={
        'losses':records,'supply_checks':checks,'valley_space':valley_space,'valley_used':used_valley,
        'coastal_forage_exempt':coastal_forage_exempt})
