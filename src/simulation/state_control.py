"""Atomic2024 Political Control step2, with explicit history and predicates.

All placement history and resource/port/naval conditions must be real. Unknown
required facts block; scoring a supplied phase position is not a complete game.
"""
from __future__ import annotations

from dataclasses import asdict
from .state import WorldState, RulesBlocked, SIDES
from .turns import EffectReceipt, TurnDriver
from ..phase_math import StrategicWill, apply_transactions

#2024 printed12.1.4 table; coastals are physical spaces in their printedstate.
STATE_PARAMETERS={
    'Missouri':{'threshold':7,'sw':10},'Kentucky':{'threshold':7,'sw':10},
    'West Virginia':{'threshold':4,'sw':5},'Tennessee':{'threshold':13,'sw':10},
    'Arkansas':{'threshold':6,'sw':5},'Texas':{'threshold':3,'sw':7},
    'Louisiana':{'threshold':6,'sw':7},'Mississippi':{'threshold':10,'sw':7},
    'Alabama':{'threshold':9,'sw':7},'Georgia':{'threshold':12,'sw':15},
    'Florida':{'threshold':5,'sw':5},'North Carolina':{'threshold':10,'sw':7},
    'South Carolina':{'threshold':9,'sw':7},'Virginia':{'threshold':14,'sw':15},
}
BORDERS=('Missouri','Kentucky','West Virginia')
ORIGINAL_UNION=('Illinois','Indiana','Ohio','Maryland','Pennsylvania','New Jersey','Delaware')
VALLEY={'Winchester, VA','Staunton','Strasburg'}
MISSISSIPPI_PORTS=(
    'Wheeling','Parkersburg','Cincinnati','Evansville','Louisville','Paducah','Columbus, KY',
    'Cairo','Alton','Memphis','Clarksville, TN','Dover, TN','Nashville','Pittsburg Landing',
    'Vicksburg','Grand Gulf','Port Hudson','New Orleans','Forts St. Philip/Jackson','Baton Rouge',
    'Tuscumbia','Decatur, AL','New Madrid','St. Louis',
)


def _predicate(provider,state,name,subsystem):
    if provider is None:return None
    value=provider(state,name)
    if value is not None and type(value) is not bool:
        raise ValueError(f'{subsystem} predicate must return true,false orunknown')
    return value


def _count(state,name,side):
    return sum((2 if name=='Virginia' and side=='USA' and space.name in VALLEY else 1)
               for space in state.spaces.values() if space.state==name and space.control==side)


def _total_sp(state,space,side=None):
    return sum(space.infantry.values())+sum(state.cavalry[c]['sp'] for c in space.cavalry) if side is None else (
        space.infantry[side]+sum(state.cavalry[c]['sp'] for c in space.cavalry if state.cavalry[c]['side']==side))


def _first_border_fill(state,name,winner):
    enemy='CSA' if winner=='USA' else'USA';changes=[]
    for space in sorted((s for s in state.spaces.values() if s.state==name),key=lambda x:x.name):
        enemy_fort=space.fort==enemy or (space.coastal_fort and space.control==enemy)
        if _total_sp(state,space,enemy)>0 or enemy_fort:
            continue
        old=space.pc
        if old==enemy:space.pc=None
        #Literal12.1.3 empty-spacefill. Friendlyoccupiedspacesarenotempty;
        #in-supplyinfantryalreadyconvertedinstep1,cavalrydoesnotplacePC.
        if _total_sp(state,space)==0:
            if any(state.generals[g]['side']==enemy for g in space.generals):
                raise RulesBlocked('Border fill has unresolved enemy-general consequences',subsystem='state_control_fill',details={'space':space.name})
            space.pc=winner
        if space.pc != old:changes.append({'space':space.name,'before':old,'after':space.pc})
    return changes


def _mississippi(state,oracle):
    if state.mississippi_bonus_awarded:
        return False,{'status':'already_awarded'}
    for name in MISSISSIPPI_PORTS:
        space=state.spaces[name]
        ironclad=any(str(k).lower()=='ironclad' and bool(v) for k,v in space.naval_weapons.items())
        if space.fort=='CSA' or (space.coastal_fort and space.control=='CSA') or ironclad:
            return False,{'status':'denied','witness':name,'source':'12.8 actualfort/ironclad'}
    if oracle is None:
        raise RulesBlocked('Mississippi bonus needs actual24-port naval control status',subsystem='mississippi_control')
    value=oracle(state)
    if value is None:
        raise RulesBlocked('Mississippi naval control remainsunknown',subsystem='mississippi_control')
    if type(value) is not bool:raise ValueError('Mississippi control oracle must return true,false orunknown')
    return value,{'status':'all_controlled' if value else'not_all_controlled','source':'explicitactualnavalpredicate'}


def _ordered_step_sw(state,side,events):
    """Main bot12.4 preference: two legal sign-groups throughknownFalltail."""
    positive=sorted((e for e in events if e['delta']>0),key=lambda e:e['cause'])
    negative=sorted((e for e in events if e['delta']<0),key=lambda e:e['cause'])
    first=positive+negative;second=negative+positive
    tail=(-5,) if state.turn%3==0 and (side=='USA' or state.emancipation) else()
    start=StrategicWill(**state.sw[side])
    def rank(order):
        step=apply_transactions(start,[e['delta'] for e in order])[-1]
        final=apply_transactions(step,tail)[-1]
        avoids=not(side=='CSA' and state.scenario=='campaign' and (step.value<=0 or final.value<=0))
        return (avoids,final.value,final.direction=='+')
    chosen=second if rank(second)>rank(first) else first
    states=apply_transactions(start,[e['delta'] for e in chosen])
    state.sw[side]=asdict(states[-1])
    return [{'cause':e['cause'],'base':e['delta'],'before':asdict(states[i]),'after':asdict(states[i+1])}
            for i,e in enumerate(chosen)],list(tail)


def resolve_state_control(state:WorldState,*,resources_clear=None,ports_closed=None,
                          mississippi_control=None,resource_victory_status=None)->EffectReceipt:
    """12.1/12.8 step2; all actual phase facts or explicit blockers."""
    if state.phase!='political_state' or state.game_over:
        raise ValueError('State control occurs onlyinactualPC step2')
    work=state.clone();events={s:[] for s in SIDES};changes=[];fills=[];proofs=[]
    for name in BORDERS:
        current=work.state_control[name];first=work.border_first_control[name];p=STATE_PARAMETERS[name]
        usa=_count(work,name,'USA');csa=_count(work,name,'CSA')
        if first is None:
            winner='USA' if usa>=p['threshold'] else'CSA' if csa>=p['threshold'] else None
            if winner:
                work.border_first_control[name]=winner;work.state_control[name]=winner
                events[winner].append({'delta':p['sw'],'cause':'first control '+name})
                fills.extend(_first_border_fill(work,name,winner))
                changes.append({'state':name,'before':current,'after':winner,'first':winner})
        elif first=='CSA' and current=='CSA' and usa>=p['threshold']:
            work.state_control[name]='USA'
            events['USA'].append({'delta':p['sw'],'cause':'convert CSA-first '+name})
            events['CSA'].append({'delta':-p['sw'],'cause':'lose CSA-first '+name})
            changes.append({'state':name,'before':'CSA','after':'USA','first':'CSA'})
        #Union-firstandlaterUnionconversionsarepermanent; donotrevert.
    for name,p in STATE_PARAMETERS.items():
        if name in BORDERS or work.state_control[name]=='USA':continue
        if _count(work,name,'USA')<p['threshold']:continue
        resource_ok=_predicate(resources_clear,work,name,'resources_clear')
        alive=[space.name for space in work.spaces.values() if space.state==name and
               space.resource_value is not None and space.resource_value>0 and not space.resource_destroyed]
        if alive:
            if resource_ok is True:
                raise RulesBlocked('Resource predicate conflicts with actual undestroyed resources',subsystem='state_control',details={'state':name,'undestroyed':alive})
            resource_ok=False #Aknownundestroyedresourceprovestheconditionfalse.
        port_ok=_predicate(ports_closed,work,name,'ports_closed')
        proofs.append({'state':name,'resources_clear':resource_ok,'ports_closed':port_ok})
        if resource_ok is False or port_ok is False:continue
        if resource_ok is None or port_ok is None:
            raise RulesBlocked('State conversion hasunknownresource/portprerequisite',subsystem='state_control',details=proofs[-1])
        old=work.state_control[name];work.state_control[name]='USA'
        events['CSA'].append({'delta':-p['sw'],'cause':'lose originalCSA '+name})
        changes.append({'state':name,'before':old,'after':'USA','first':None})
    for name in ORIGINAL_UNION:
        if _count(work,name,'CSA')>=3:
            events['USA'].append({'delta':-5,'cause':'ConfederatePC in '+name})
            events['CSA'].append({'delta':5,'cause':'ConfederatePC in '+name})
    river,river_proof=_mississippi(work,mississippi_control)
    if river:
        work.mississippi_bonus_awarded=True
        events['USA'].append({'delta':10,'cause':'Mississippi naval control'})
    transactions={};tails={}
    for side in SIDES:transactions[side],tails[side]=_ordered_step_sw(work,side,events[side])
    #Importlocalavoidsacircularregistrationdependency.
    from .phases import _checkpoint
    _checkpoint(work,'political_state',resource_victory_status=resource_victory_status)
    work.validate();state.replace_with(work)
    return EffectReceipt('state-control-and-Mississippi',('3.42.2','8.43','12.1.1-12.1.4','12.4','12.8'),details={
        'state_changes':changes,'border_pc_changes':fills,'conditions':proofs,'mississippi':river_proof,
        'sw_transactions':transactions,'known_later_weariness_tail':tails,
        'ordering_policy':'legal same-step groupedorders throughactualknownFalltail; notextraSW'})


def register_state_control(driver:TurnDriver,**conditions):
    driver.register_phase('political_state',lambda work:resolve_state_control(work,**conditions))
