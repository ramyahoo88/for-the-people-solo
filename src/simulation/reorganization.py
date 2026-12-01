"""5.65 paid reorganization: real generals, one movement mode per general.

Unlimited friendly-rail travel and multiple independent generals are permitted
by one ordinary OC. No infantry or Cavalry Brigade travels with this operation.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from collections.abc import Sequence
from hashlib import sha256
import json

from .state import RulesBlocked
from .turns import TurnDriver,CardAuthorization,EffectReceipt
from .phases import _sw
from .naval import NavalResolver
from .administration import _instant_sw_checkpoint


@dataclass(frozen=True)
class GeneralTransfer:
    general: str
    route: tuple[str,...]
    edge_ids: tuple[str,...]=()
    mode: str='rail'


@dataclass(frozen=True)
class ReorganizationPlan:
    side: str
    card_number: int
    transfers: tuple[GeneralTransfer,...]
    pre_state_hash: str
    reserved_state_hash: str
    graph_hash: str


def _graph_hash(graph):
    if hasattr(graph, 'content_hash'):
        return graph.content_hash()
    return sha256(json.dumps({'nodes': graph.nodes, 'edges': graph.edges},
                             sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _sp(state,name,side):
    s=state.spaces[name]
    return s.infantry[side]+sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side']==side)


def _protect_command(state,side,origin,name):
    marker=state.spaces[origin].army
    if not marker:return
    army=state.armies[marker]
    if name==army.get('commander'):raise ValueError('5.65 cannot reorganize an Army commanding general')
    candidates=[g for g in state.spaces[origin].generals if g!=army.get('commander') and not state.generals[g]['cavalry']]
    if candidates:
        high=max(state.generals[g]['political'] for g in candidates)
        tied=[g for g in candidates if state.generals[g]['political']==high]
        selected=army.get('second_in_command')
        if selected not in tied:selected=None
        if name==selected or (name in tied and len(tied)==1):
            raise ValueError('5.65 protects the highest non-commanding Army general')
        if name in tied and selected is None:
            #The actual owning choice is to keep another tied leader.
            army['second_in_command']=min(g for g in tied if g!=name)


def _apply(work,graph,side,transfers):
    enemy='CSA' if side=='USA' else 'USA';transactions=[];moves=[]
    records={e['source_record_id']:e for e in graph.edges}
    touched=set()
    for transfer in transfers:
        name=transfer.general
        if name not in work.generals:raise ValueError('Actual general identity required')
        general=work.generals[name]
        if general['side']!=side or general['cavalry'] or general['status']!='map':
            raise ValueError('Only a revealed friendly regular general can reorganize')
        route=tuple(transfer.route)
        if len(route)<2 or len(route)!=len(set(route)) or route[0]!=general['space'] or any(n not in work.spaces for n in route):
            raise ValueError('Reorganization route must name distinct actual connected spaces from the general')
        if transfer.mode not in {'rail','road','naval'}:raise ValueError('Choose one actual reorganization movement mode')
        if transfer.mode=='road' and len(route)-1>10:raise ValueError('Road reorganization is at most10 spaces')
        for n in route[1:]:
            s=work.spaces[n]
            if s.control==enemy or _sp(work,n,enemy) or s.fort==enemy or (s.coastal_fort and s.control==enemy):
                raise ValueError('5.66 independent general may not enter enemy control, SPs or fort')
        if transfer.mode=='rail':
            for n in route:
                s=work.spaces[n]
                if s.control==side:continue
                raise RulesBlocked('Unlimited5.91 friendly-rail reorganization does not certify a neutral-rail branch',subsystem='general_rail_control')
        if transfer.mode=='naval':
            if transfer.edge_ids:raise ValueError('Naval reorganization uses its actual port route, not land edge IDs')
            result=NavalResolver(work,graph).assess_route(side,route[0],route[-1],path=route,allow_run_guns=False)
            if result.status=='unknown':raise RulesBlocked(result.reason,subsystem='general_naval_route')
            if result.status!='allowed':raise ValueError(result.reason)
        else:
            if len(transfer.edge_ids)!=len(route)-1:raise ValueError('One exact source edge per reorganization step required')
            for a,b,eid in zip(route,route[1:],transfer.edge_ids):
                e=records.get(eid)
                if e is None or {a,b}!={e['a'],e['b']} or not e.get('reviewed'):
                    raise ValueError('Actual reviewed reorganization connection required')
                if e.get('ordinary_strategy_movement') is False:
                    raise ValueError('B&O/other restricted connection is not an ordinary reorganization route')
                if e.get('restrictions'):
                    raise RulesBlocked('Special reorganization connection needs its precise permission',subsystem='general_special_route')
                if transfer.mode not in e['modes'] or not graph.available(e,transfer.mode,work.turn):
                    raise ValueError('Requested reorganization mode unavailable at the actual date')
                crossing=NavalResolver(work,graph).crossing_allowed(side,a,b,e)
                if crossing is None:raise RulesBlocked('General river crossing facts are unknown',subsystem='general_crossing')
                if not crossing:raise ValueError('General cannot use this actual prohibited river crossing')
        origin,destination=route[0],route[-1]
        _protect_command(work,side,origin,name)
        work.spaces[origin].generals.remove(name);work.spaces[destination].generals.append(name)
        general['space']=destination;touched.update((origin,destination))
        source_army=work.spaces[origin].army
        if source_army:
            army=work.armies[source_army]
            army['subordinates']=[g for g in army.get('subordinates',[]) if g!=name]
        target_army=work.spaces[destination].army
        if target_army:
            army=work.armies[target_army]
            if army.get('commander') is None:
                #5.22 normal entry is distinct from10.63's arrival exemption.
                army['commander']=name
                if any(g['side']==side and g['status']=='map' and not g['cavalry'] and
                       work.spaces[g['space']].army is None and g['political']>general['political']
                       for g in work.generals.values()):
                    _sw(work,side,-2,'normal entry replaces default Army commander',transactions)
            army['subordinates']=[g for g in work.spaces[destination].generals if g!=army['commander']]
            army.pop('second_in_command',None)
        moves.append(asdict(transfer));_instant_sw_checkpoint(work)
        if work.game_over:break
    #The actual5.29/5.34 end-round support limits are enforced for all affected
    #stacks. A general alone may end at a fort, not an unfortified empty space.
    work.validate()
    return {'transfers':moves,'sw_transactions':transactions,'touched_spaces':sorted(touched)}


def prepare_reorganization(state,graph,side,card_number,transfers):
    if isinstance(transfers,(str,bytes)) or not isinstance(transfers,Sequence):raise ValueError('Ordered general transfer sequence required')
    transfers=tuple(t if isinstance(t,GeneralTransfer) else GeneralTransfer(**t) for t in transfers)
    if not transfers or len({t.general for t in transfers})!=len(transfers):raise ValueError('Move each actual regular general once')
    TurnDriver(state)._check_card_use(side,card_number,'OC',CardAuthorization(minimum_ops=1),kind='normal')
    work=state.clone();work.deck.reserve(side,card_number,'OC',kind='normal');reserved=work.canonical_hash()
    _apply(work,graph,side,transfers)
    return ReorganizationPlan(side,card_number,transfers,state.canonical_hash(),reserved,_graph_hash(graph))


def play_prepared_reorganization(driver,graph,plan):
    state=driver.state
    if not isinstance(plan,ReorganizationPlan) or state.canonical_hash()!=plan.pre_state_hash or _graph_hash(graph)!=plan.graph_hash:
        raise RulesBlocked('Reorganization plan or graph is stale',subsystem='stale_reorganization')
    if prepare_reorganization(state,graph,plan.side,plan.card_number,plan.transfers)!=plan:
        raise RulesBlocked('Reorganization source facts changed',subsystem='stale_reorganization')
    def effect(work):
        if work.canonical_hash()!=plan.reserved_state_hash:raise RulesBlocked('Reorganization payment changed',subsystem='stale_reorganization')
        details=_apply(work,graph,plan.side,plan.transfers)
        return EffectReceipt('general-reorganization',('4.1','5.22','5.65','5.66','5.91'),details=details)
    return driver.play_normal(plan.side,plan.card_number,'OC',effect,authorization=CardAuthorization(minimum_ops=1,source_sections=('5.65',)))


def play_reorganization(driver,graph,side,card_number,transfers):
    return play_prepared_reorganization(driver,graph,prepare_reorganization(driver.state,graph,side,card_number,transfers))
