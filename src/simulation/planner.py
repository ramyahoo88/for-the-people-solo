"""Public-information construction and ranking of actual A House Divided plays.

This is an explicit developing policy, not a ready full-game flag. Proposals
are generated without private WorldState, other hands, future cards or RNG.
Live rule services must certify routes, effects, prospects and public crises.
An unresolved candidate is retained as a frontier and blocks when it could
precede the selected candidate; execution support never filters preferences.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict, dataclass, field, fields, replace
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from src.policy import Candidate, PublicContext, choose, load_cards, rank_key
from .graph import MapGraph, GraphNotReady
from .state import RulesBlocked
from .board_events import PRO_UNION_SPACES
from .supply import BR_PORTS
from .military import LEADERLESS_CORPS_EVENTS

ROOT=Path(__file__).resolve().parents[2]
CARDS=load_cards()
EVENTS={x['number']:x for x in json.loads((ROOT/'data/event_policy.json').read_text())['cards']}
EAST={'Virginia','West Virginia','North Carolina','South Carolina','Maryland','Pennsylvania','DC','Delaware','New Jersey'}
CENTER={'Kentucky','Tennessee','Georgia','Alabama','Florida','Ohio','Indiana'}
BORDERS={'Missouri':7,'Kentucky':7,'West Virginia':4}
ARMIES={'USA':('Army of the Potomac','Army of the Tennessee','Army of the Cumberland','Army of the Missouri'),
        'CSA':('Army of Northern Virginia','Army of Tennessee','Army of Mississippi','Army of the West')}
MANDATORY_FIELDS={'id','purpose','card_number','use','target','legal'}


@dataclass(frozen=True)
class ActionProposal:
    kind:str
    side:str
    card_number:int
    use:str
    purpose:str
    target:str
    payload:dict
    id:str=''
    target_tier:int=6
    plays_to_benefit:int=1
    known_sw_benefit:int=0
    exposed_infantry:int=0
    package:str=''


@dataclass(frozen=True)
class Assessment:
    legal:bool|None
    reason:str=''
    candidate_fields:dict=field(default_factory=dict)
    execution_supported:bool|None=True
    details:dict=field(default_factory=dict)


@dataclass(frozen=True)
class ActionDecision:
    proposal:ActionProposal|None
    candidate:Candidate|None
    diagnostics:dict
    blocked:bool=False
    reason:str=''


def _hash(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _side(view):
    side=view.get('current_side')
    if side not in {'USA','CSA'}:raise ValueError('A real acting faction is required')
    return side


def _enemy(side):return 'CSA' if side=='USA' else 'USA'


def _control(space):return space['pc'] if space['pc'] is not None else space['home_side']


def _sp(view,side,name):
    s=view['spaces'][name]
    return s['infantry'][side]+sum(view['cavalry'][c]['sp'] for c in s['cavalry'] if view['cavalry'][c]['side']==side)


def _theatre(view,name):
    state=view['spaces'][name]['state'] if name in view['spaces'] else ''
    return 'EAST' if state in EAST else 'CENTER' if state in CENTER else 'WEST'


def _name(name,descending=False):
    key=tuple(ord(x) for x in name.casefold())+(0,)
    return tuple(-x for x in key) if descending else key


def _props(graph,name):return graph.nodes.get(name,{}).get('properties',{})


def _objective(view,side):
    value=view.get('objectives',{}).get(side,{})
    return value.get('target') if value.get('plays_remaining',0)>0 else None


ORIGINAL_UNION=('Illinois','Indiana','Ohio','Maryland','Pennsylvania','New Jersey','Delaware')


def cancellation_states(view):
    """States where three Confederate PCs cancel a Union state at the 17.3 count."""
    first=view.get('border_first_control',{})
    return ORIGINAL_UNION+tuple(b for b in BORDERS if first.get(b)=='USA')


def union_state_pressure(view,state_name):
    """Confederate-controlled spaces in an original Union state (12.1.2 charges 5 SW at three)."""
    return sum(1 for x in view['spaces'].values() if x['state']==state_name and _control(x)=='CSA')


_FOCUS_CACHE={}


def conversion_focus(view,graph):
    """The Confederate state the Union bot works to convert (Design Specification 4, tier 3).

    12.1.1 needs the threshold of Union-controlled spaces, no undestroyed
    resource space and no open blockade-runner port. The focus is the
    Confederate state with the fewest outstanding requirements (spaces short
    of the threshold, plus undestroyed resources, plus Confederate-held
    blockade-runner ports or guarding forts), then the higher SW value, then
    name. Returns {'state', 'guards'} or None.
    """
    spaces=view['spaces']
    cached=_FOCUS_CACHE.get('key')
    if cached is not None and cached[0] is spaces:
        return cached[1]
    from .state_control import STATE_PARAMETERS,VALLEY
    from .supply import COASTAL_GUARDS
    best=None
    for state,p in sorted(STATE_PARAMETERS.items()):
        if state in BORDERS or view['state_control'].get(state)=='USA':continue
        names=[n for n,x in spaces.items() if x['state']==state]
        union=sum((2 if state=='Virginia' and n in VALLEY else 1) for n in names if _control(spaces[n])=='USA')
        short=max(0,p['threshold']-union)
        resources=sum(1 for n in names if (_props(graph,n).get('resource_value') or 0)>0 and not spaces[n]['resource_destroyed'])
        ports=sum(1 for n in names if n in BR_PORTS and (_control(spaces[n])=='CSA' or
                  (COASTAL_GUARDS.get(n) in spaces and _control(spaces[COASTAL_GUARDS[n]])=='CSA')))
        key=(short+resources+ports,-p['sw'],state)
        if best is None or key<best[0]:
            guards=tuple(COASTAL_GUARDS[n] for n in names if n in BR_PORTS and n in COASTAL_GUARDS)
            best=(key,{'state':state,'guards':guards})
    focus=best[1] if best else None
    _FOCUS_CACHE['key']=(spaces,focus)
    return focus


def _tier(view,graph,side,name,*,political=False):
    s=view['spaces'][name];enemy=_enemy(side);control=_control(s)
    if name==_objective(view,side):return 3
    # Union conversion focus (Design Specification 4, tier 3): the Confederate
    # state closest to meeting all three 12.1.1 conditions.
    if side=='USA' and view.get('scenario')=='campaign' and control!='USA':
        focus=conversion_focus(view,graph)
        if focus and (s['state']==focus['state'] or name in focus['guards']):return 3
    # Border State race (Design Specification 4, tier 3): until a Border State
    # has its first controller (12.1.3), its spaces are a known SW effect.
    if s['state'] in BORDERS and control!=side and \
            view.get('border_first_control',{}).get(s['state']) is None:return 3
    # Confederate pressure on Union states: a third Confederate PC in an
    # original Union state costs the Union 5 SW a turn (12.1.2), and in a
    # Union-first Border State it cancels a Union state at the 17.3 count.
    if side=='CSA' and s['state'] in cancellation_states(view) and control!='CSA' and \
            union_state_pressure(view,s['state'])>=2:return 3
    # Union-state pressure: two Confederate PCs in an original Union state are
    # one short of the 12.1.2 penalty of 5 SW every Political Phase. A
    # Union-first Border State with two is one short of cancelling a Union
    # state at the 17.3 count.
    if side=='USA' and s['state'] in cancellation_states(view) and control=='CSA' and \
            union_state_pressure(view,s['state'])>=2:return 3
    if political and s['state'] in BORDERS:
        own=sum(_control(x)==side for x in view['spaces'].values() if x['state']==s['state'])
        if own+max((CARDS[n]['ops'] for n in view['own_hand']),default=0)>=BORDERS[s['state']]:return 3
    if side=='USA' and not s['resource_destroyed'] and (_props(graph,name).get('resource_value') or 0)>0 and control!=side:return 4
    if name in BR_PORTS and control!=side:return 4
    if _sp(view,enemy,name)>0:return 5
    return 6


def _target_key(view,graph,dispatch,side,name,*,political=False):
    return (_tier(view,graph,side,name,political=political),int(name!=_objective(view,side)),
            dispatch['theatres'].index(_theatre(view,name)),_name(name,dispatch['tie_direction']=='descending'))


def _proposal(view,graph,kind,card,use,purpose,target,payload,*,package='',plays=1):
    side=_side(view)
    core={'kind':kind,'side':side,'card_number':card,'use':use,'purpose':purpose,'target':target,'payload':payload,'package':package}
    ident=kind+'-'+str(card)+'-'+_hash(core)[:18]
    return ActionProposal(**core,id=ident,target_tier=_tier(view,graph,side,target) if target in view['spaces'] else 6,
                          plays_to_benefit=plays,exposed_infantry=int(payload.get('infantry',0)))


def _query(services,method,view,*args):
    fn=getattr(services,method,None)
    if fn is None:return None
    before=_hash(view);answer=fn(deepcopy(view),*args)
    if before!=_hash(view):raise ValueError('Rule service mutated policy view')
    return answer


def _loc_status(services,view,side,name):
    value=_query(services,'loc_status',view,side,name)
    if isinstance(value,str):return value
    if hasattr(value,'status'):return value.status
    if isinstance(value,Mapping):return value.get('status')
    return 'supplied' if value is True else 'out_of_supply' if value is False else 'unknown'


def _floor(view,graph,side,name,leaving):
    s=view['spaces'][name];left=[g for g in s['generals'] if g not in leaving and view['generals'][g]['side']==side]
    cav=sum(view['cavalry'][c]['side']==side and view['cavalry'][c]['general'] not in leaving for c in s['cavalry'])
    if s['army'] and view['armies'][s['army']]['commander'] not in leaving:
        floor=max(1-cav,len(left)-cav-3,0)
    else:
        fort=s['fort']==side or s['coastal_fort']
        floor=max((0 if fort else 1) if left else 0,len(left)-cav-1,0)
    if name==view['capitals'].get(side):
        adjacent=False
        for mode in ('land',):
            for n,edge in graph.structural_neighbors(name,mode=mode,turn=view['turn']):
                #6.24 forbids entering a river-crossed enemy fort from that
                #end. The opening Manassas-Washington edge is the concrete
                #counterexample to calling every structural neighbor a threat.
                bars=edge.get('blue_bar_at_endpoints',{})
                if bars.get(name) is True and (s['fort']==side or s['coastal_fort']):continue
                if _sp(view,_enemy(side),n):adjacent=True
        # Exact crossing/threat legality remains a service check. Retaining two
        # for an actually prohibited neighbor cannot silently certify safety.
        floor=max(floor,2 if adjacent else 1)
    return min(s['infantry'][side],floor)


def _second(view,dispatch,army):
    s=view['spaces'][army['space']];names=[g for g in s['generals'] if g!=army['commander']]
    if not names:return None
    highest=max((view['generals'][g]['political'] or 0) for g in names)
    return sorted((g for g in names if (view['generals'][g]['political'] or 0)==highest),key=lambda n:_name(n,dispatch['tie_direction']=='descending'))[0]


def _formations(view,graph,dispatch,card):
    """Source packages; actual legality/safety is still independently assessed."""
    side=_side(view);ops=CARDS[card]['ops'];forms=[]
    for origin,s in sorted(view['spaces'].items()):
        own_regular=[g for g in s['generals'] if view['generals'][g]['side']==side and not view['generals'][g]['cavalry']]
        own_cav=[c for c in s['cavalry'] if view['cavalry'][c]['side']==side]
        army=view['armies'].get(s['army'])
        protected={army['commander'],_second(view,dispatch,army)} if army and army['side']==side else set()
        for g in own_regular:
            general=view['generals'][g]
            if general['strategy']>ops:continue
            if army and army['commander']==g:
                companions=tuple(n for n in own_regular if n!=g)
                cavalry=tuple(own_cav);cap=15-len(cavalry)
                floor=_floor(view,graph,side,origin,set(companions)|{g}|{view['cavalry'][c]['general'] for c in cavalry})
                full=min(cap,s['infantry'][side]-floor)
                if full+len(cavalry)>0:
                    forms.append({'kind':'ARMY','origin':origin,'commander':g,'army':s['army'],'companions':companions,'cavalry':cavalry,'infantry':full,'second_in_command':_second(view,dispatch,army),'package':'field','range':6,'offense':general['offense']})
                    if full>1:forms.append({**forms[-1],'infantry':1,'package':'light'})
            elif g not in protected:
                others=[n for n in own_regular if n!=g and n not in protected and view['generals'][n]['political']<=general['political']]
                optional_cav=[c for c in own_cav if view['cavalry'][c]['general'] not in protected and (view['generals'][view['cavalry'][c]['general']]['political'] or 0)<=(general['political'] or 0)]
                cavalry=tuple(optional_cav[:1]);companions=()
                if not cavalry and others:
                    companions=(sorted(others,key=lambda n:(-view['generals'][n]['offense'],-view['generals'][n]['defense'],-view['generals'][n]['political'],_name(n,dispatch['tie_direction']=='descending')))[0],)
                leaving={g,*companions,*[view['cavalry'][c]['general'] for c in cavalry]}
                floor=_floor(view,graph,side,origin,leaving);full=min(6-len(cavalry),s['infantry'][side]-floor)
                if full+len(cavalry)>0:
                    forms.append({'kind':'CORPS','origin':origin,'commander':g,'army':None,'companions':companions,'cavalry':cavalry,'infantry':full,'second_in_command':_second(view,dispatch,army) if army else None,'package':'field','range':10,'offense':general['offense']})
                    if full>1:forms.append({**forms[-1],'infantry':1,'cavalry':(),'package':'light'})
        for c in own_cav:
            g=view['cavalry'][c]['general']
            if g in protected or view['generals'][g]['strategy']>ops:continue
            forms.append({'kind':'CAVALRY','origin':origin,'commander':g,'army':None,'companions':(),'cavalry':(c,),'infantry':0,'second_in_command':_second(view,dispatch,army) if army else None,'package':'field','range':12,'offense':view['generals'][g]['offense']})
        floor=_floor(view,graph,side,origin,set());full=min(3,ops,s['infantry'][side]-floor)
        if full>0:
            forms.append({'kind':'DIVISION','origin':origin,'commander':None,'army':None,'companions':(),'cavalry':(),'infantry':full,'package':'field','range':7,'offense':0})
            if full>1:forms.append({**forms[-1],'infantry':1,'package':'light'})
        # Belmont / Wilson's Creek / Big Bethel (event): up to two infantry
        # from one space move as a Corps with no general.
        if card in LEADERLESS_CORPS_EVENTS and CARDS[card]['event_side'].upper() in {side,'BOTH'}:
            event_sp=min(2,s['infantry'][side]-floor)
            if event_sp>0:
                forms.append({'kind':'CORPS','origin':origin,'commander':None,'army':None,'companions':(),'cavalry':(),
                              'infantry':event_sp,'package':'field','range':8,'offense':0,'leaderless':True})
    return forms


def _pc_targets(view,graph,dispatch,services):
    side=_side(view);pool=[];unknown=[]
    for n,s in view['spaces'].items():
        if _control(s)==side or _sp(view,_enemy(side),n) or s['fort']==_enemy(side) or s['coastal_fort']:continue
        neutral=s['state'] in BORDERS and s['pc'] is None and _control(s) is None and not s['fort']
        if neutral:pool.append(n)
        elif s['infantry'][side]>0:
            status=_loc_status(services,view,side,n)
            if status=='supplied':pool.append(n)
            elif status=='unknown':unknown.append(n)
    return sorted(pool,key=lambda n:_target_key(view,graph,dispatch,side,n,political=True)),unknown


def _reinforce_order(view,graph,dispatch,side,pool):
    objective=_objective(view,side)
    def key(n):
        s=view['spaces'][n];army=view['armies'].get(s['army'])
        deficit=(15-len(s['cavalry'])-s['infantry'][side]) if army and army['side']==side else 0
        return (int(n!=view['capitals'].get(side)),int(n!=objective),int(not army),-deficit,
                _target_key(view,graph,dispatch,side,n))
    return sorted(pool,key=key)


def _event_choices(view,graph,dispatch,services,number):
    """Concrete common card choices plus explicit unresolved selector frontier.

    This function never silently calls an unimplemented selector unhelpful.
    Remaining selectors yield a proposal marked selector_unresolved.
    """
    side=_side(view);enemy=_enemy(side);event=EVENTS[number];family=event['event_family'];spaces=view['spaces']
    from .events_more import RESPONSE_ONLY_IDS,EXTRA_EVENT_IDS
    if number in RESPONSE_ONLY_IDS:return []
    if number==3:return _forward_to_richmond_choices(view,graph)
    if number==14:return []   # Red River: the Union plays it only as OC (its event is that OC)
    from .events_moves import CONCENTRATION
    if number in CONCENTRATION:
        out=_concentration_choices(view,graph,dispatch,number)
        if number in EXTRA_EVENT_IDS:out+=_extra_event_choices(view,graph,dispatch,number)
        return out
    if number in EXTRA_EVENT_IDS:return _extra_event_choices(view,graph,dispatch,number)
    from .autoplay_functions import NAVAL_EC_CARDS
    # A naval-move event is proposed as the naval play it buys (function_proposals).
    if number in NAVAL_EC_CARDS or number in LEADERLESS_CORPS_EVENTS:return []
    if family in {'own_sw','enemy_sw','enemy_sw_blockade_scaled','sw_side_dependent','blockade','blockade_reduction','amphibious','amphibious_reduction','random_amphibious_reduction','blockade_and_optional_pc','permanent_supply_denial','random_hand_loss','special_foreign_intervention','special_emancipation'}:
        return [('',{})]
    if number in {69,71}:return [('',{'branch':'blockade'}),('',{'branch':'amphibious'})]
    if number==2:
        pool=[n for n,s in spaces.items() if s['state']=='Ohio' and not _sp(view,'USA',n) and s['fort']!='USA' and _control(s)!='CSA']
        pool=sorted(pool,key=lambda n:_target_key(view,graph,dispatch,side,n,political=True))
        return [('',{'branch':'sw'})]+([(pool[0],{'branch':'pc','targets':pool[:2]})] if len(pool)>=2 else [])
    if number in {26,123} and side=='USA':return [('',{})]
    if family=='elite':
        return [(a['space'],{'army':n}) for n,a in sorted(view['armies'].items()) if a['side']==side]
    if family in {'ironclad','naval_defense','remove_ironclad'}:
        pool=[n for n,s in spaces.items() if _control(s)=='CSA' and (_props(graph,n).get('port') or s['coastal_fort'])]
        if number==60:pool=[n for n,s in spaces.items() if any(k.lower().replace('css ','') in {'ironclad','virginia','arkansas','tennessee'} for k in s['naval_weapons'])]
        pool=sorted(pool,key=lambda n:_target_key(view,graph,dispatch,side,n))
        if number==51:return [(pool[0],{'targets':pool[:3]})] if len(pool)>=3 else [(pool[0] if pool else '',{'selector_unresolved':event['target_selector']})]
        return [(n,{'target':n} if number==60 else {'targets':[n]}) for n in pool]
    if family in {'pc','pc_or_sw'}:
        state='Missouri' if number in {11,123} else 'West Virginia' if number==44 else None
        pool=[]
        for n,s in spaces.items():
            if _control(s)==side or _sp(view,enemy,n) or s['fort']==enemy or s['coastal_fort']:continue
            if state and s['state']!=state:continue
            if number==123 and n=='St. Louis':continue
            if number==46 and (s['state']!='Tennessee' or n not in PRO_UNION_SPACES):continue
            pool.append(n)
        pool=sorted(pool,key=lambda n:_target_key(view,graph,dispatch,side,n,political=True))
        count=3 if number in {11,44} else 2
        return [(pool[0],{'targets':pool[:count]})] if len(pool)>=count else [('',{'selector_unresolved':event['target_selector']})]
    if family.startswith('reinforcement') or family in {'sw_or_reinforcement','special_port_reinforcement'}:
        pool=[];unknown=[]
        need_loc=number in {9,22,37,38,40,41,80,114}
        for n,s in spaces.items():
            if _sp(view,enemy,n) or s['fort']==enemy or (s['coastal_fort'] and _control(s)==enemy):continue
            if side=='CSA' and number!=80 and n in PRO_UNION_SPACES:continue
            control=_control(s)
            if number in {9,10}:
                if number==9 and _sp(view,'USA',n)==0:continue
                if number==10 and n!=view['capitals']['USA'] and (not s['army'] or view['armies'][s['army']]['side']!='USA'):continue
            elif number==28:
                if n!='St. Louis':continue
            elif number in {33,43}:
                if s['state']!=('Kentucky' if number==33 else 'Missouri') or control not in {None,side}:continue
            elif number in {17,21,23,26,106}:
                if n not in BR_PORTS or (n=='St. Marks' and not view.get('event_flags',{}).get('st_marks_blockade_runner')):continue
                if number!=26:
                    opened=_query(services,'port_open',view,n)
                    if opened is None:unknown.append(n);continue
                    if not opened:continue
            elif control!=side:continue
            if number in {22,37} and view['state_control'].get(s['state'])!='CSA':continue
            if number in {38,41} and s['state']!='Tennessee':continue
            if number==79 and s['state']!='Arkansas':continue
            if number==118 and s['state']!='Texas':continue
            if number==114 and s['state'] not in {'New Jersey','Delaware','Pennsylvania'} and n!='Washington, DC':continue
            if number==117 and (n!='St. Marks' or view['state_control'].get('Florida')!='CSA'):continue
            if number==47:
                if s['state'] not in {'Kentucky','Missouri','Maryland','Delaware'} or not s['generals'] and not s['army']:continue
            loc_needed=need_loc or number==10 and n!=view['capitals']['USA']
            if loc_needed:
                loc=_loc_status(services,view,side,n)
                if loc=='unknown':unknown.append(n);continue
                if loc!='supplied':continue
            pool.append(n)
        pool=_reinforce_order(view,graph,dispatch,side,pool)
        count={9:3,10:3,17:3,21:3,22:3,23:2,26:2,28:1,30:3,33:1,37:3,38:2,40:5,41:2,43:1,47:2,79:1,80:3,106:3,114:5,117:2,118:2}.get(number)
        if count is None:return [('',{'selector_unresolved':event['target_selector']})]
        choices=[]
        if number in {9,17,21,22,23,26,37,106}:
            selected=[];states=set()
            for n in pool:
                if number in {22,37} and spaces[n]['state'] in states:continue
                selected.append(n);states.add(spaces[n]['state'])
                if len(selected)==count:break
            if len(selected)==count or number in {17,21,23,26,106} and not unknown:
                choices=[(selected[0] if selected else '',{'placements':selected})]
        elif number==40 and pool:
            placements=[]
            for n in pool:
                placements.extend([n]*min(2,count-len(placements)))
                if len(placements)==count:break
            if len(placements)==count:choices=[(placements[0],{'placements':placements})]
        else:
            choices=[(n,{'placements':[n]*count,**({'fort':False} if number==117 else {})}) for n in pool]
        if unknown or not choices:
            choices.append((unknown[0] if unknown else '',{'selector_unresolved':event['target_selector'],'unknown_targets':unknown}))
        return choices
    if family in {'enemy_sp_loss','enemy_sp_loss_opponent_selects'}:
        # The losses are chosen at play by the side the card names (4.24),
        # through the event context's loss selector.
        return [('',{})]
    if number==13:
        # Missouri Guerrilla Raids: two Union PC markers in Missouri spaces
        # with no Union SP or fort.
        pool=[n for n,s in spaces.items() if s['state']=='Missouri' and s['pc']=='USA'
              and not _sp(view,'USA',n) and s['fort']!='USA']
        pool=sorted(pool,key=lambda n:_target_key(view,graph,dispatch,side,n,political=True))
        return [(pool[0],{'targets':pool[:2]})] if len(pool)>=2 else []
    if number==42:
        # Kentucky Anarchy: up to three enemy PC markers in Kentucky, and one
        # own marker if any (the least valuable). Proposed only at a net gain.
        pool=sorted([n for n,s in spaces.items() if s['state']=='Kentucky' and s['pc']==enemy],
                    key=lambda n:_target_key(view,graph,dispatch,side,n,political=True))[:3]
        own=sorted([n for n,s in spaces.items() if s['state']=='Kentucky' and s['pc']==side],
                   key=lambda n:_target_key(view,graph,dispatch,side,n,political=True))
        if len(pool)<=(1 if own else 0):return []
        return [(pool[0],{'targets':pool,'own_removal':own[-1] if own else None})]
    if number in {24,109,113}:
        # Forts on friendly spaces without an enemy SP or fort, garrisoned
        # spaces first; #24/#109 need a LOC (checked at assessment).
        def sites(names):
            out=[n for n in names if _control(spaces[n])==side and not _sp(view,enemy,n)
                 and spaces[n]['fort'] is None and not spaces[n]['coastal_fort']]
            return sorted(out,key=lambda n:(not _sp(view,side,n),n!=view['capitals'].get(side),
                                            _target_key(view,graph,dispatch,side,n)))
        if number==113:
            out=[]
            cap=view.get('available_forts',{}).get(side,3)
            any_two=sites(spaces)[:min(2,cap)]
            if any_two:out.append((any_two[0],{'branch':'any_two','targets':any_two}))
            capital=view['capitals'].get('USA')
            if capital:
                near=sites([n for n in _view_within(view,graph,capital,2) if n in spaces])[:min(3,cap)]
                if near:out.append((near[0],{'branch':'capital_three','targets':near}))
            return out
        # Q&A 8/2004: the printed number is a maximum, capped by the fort counters left.
        cap=min(2,view.get('available_forts',{}).get(side,2))
        picked=[]
        for n in sites(spaces):
            if len(picked)>=cap:break
            if _loc_status(services,view,side,n)=='supplied':picked.append(n)
        return [(picked[0],{'targets':picked})] if picked else []
    return [('',{'selector_unresolved':event['target_selector']})]


def _view_within(view,graph,origin,distance,*,river=False,special=False):
    modes=['land']+(['river'] if river else [])+(['special_path'] if special else [])
    dist={origin:0};q=deque([origin])
    while q:
        n=q.popleft()
        if dist[n]==distance:continue
        for mode in modes:
            for other,_e in graph.structural_neighbors(n,mode=mode,turn=view['turn'],ordinary_strategy_round=False):
                if other in view['spaces'] and other not in dist:dist[other]=dist[n]+1;q.append(other)
    return dist


def _forward_to_richmond_choices(view,graph):
    """#3. Union: the forced play (4.26), or a voluntary push that reaches
    Richmond with at least twice the opposition met on the way, never from
    the capital. Confederate (Event Guide): only while the Union holds a card
    (4.65) and every qualifying Army's forced advance is harmful to the
    Union: it uncovers Washington or meets more Confederate SP than it has."""
    from .events_richmond import DUE,choices_for
    side=_side(view)
    if side=='USA':
        forced=bool(view.get('event_flags',{}).get(DUE))
        rows=choices_for(view,graph,forced=forced)
        if forced:return [(t,c) for t,c,_m in rows]
        return [(t,c) for t,c,m in rows if m and m['reaches_richmond'] and not m['origin_is_capital']
                and m['moving_sp']>=max(2*m['max_opposition'],1)]
    if not view.get('opponent_card_count'):return []
    rows=[m for _t,_c,m in choices_for(view,graph,forced=False)]
    if rows and all(m['origin_is_capital'] or m['max_opposition']>m['moving_sp'] for m in rows):
        return [('',{})]
    return []


def _extra_event_choices(view,graph,dispatch,number):
    """Choices for the events in events_more (Event Guide selectors, simplified)."""
    from src.phase_math import compute_attrition
    from .supply import BR_PORTS,COASTAL_GUARDS
    side=_side(view);enemy=_enemy(side);spaces=view['spaces'];gens=view['generals']
    descending=dispatch['tie_direction']=='descending'
    def pc_key(n):return _target_key(view,graph,dispatch,side,n,political=True)
    if number in {1,124}:
        if side!='USA':return []
        rows=[]
        for n,s in spaces.items():
            total=_sp(view,'CSA',n)
            loss=compute_attrition(total,True).normal_loss if total else 0
            army=s['army'] is not None and view['armies'][s['army']]['side']=='CSA'
            # Event Guide: only when it removes two or more SP or destroys an Army.
            if loss>=2 or (loss and army and total-loss<=0):rows.append((-loss,-int(army),_name(n,descending),n))
        return [(r[-1],{'target':r[-1]}) for r in sorted(rows)[:3]]
    if number==4:
        out=[]
        for name,a in sorted(view['armies'].items()):
            if a['side']!=enemy:continue
            s=spaces[a['space']]
            subs=[g for g in s['generals'] if gens[g]['side']==enemy and g!=a.get('commander')]
            if len(subs)>=2:out.append((a['space'],{'army':name}))
        return out
    if number==6:
        out=[]
        for c,u in sorted(view['cavalry'].items()):
            if u['side']!=enemy:continue
            s=spaces[u['space']]
            if s['army'] and view['armies'][s['army']]['side']==enemy:continue
            out.append((u['space'],{'target':u.get('general',c)}))
        return out
    if number==15:
        if side!='CSA':return []
        reach=_view_within(view,graph,'Winchester, VA',2)
        pool=sorted((n for n in reach if spaces[n]['state']=='Virginia' and spaces[n]['pc']=='USA'),key=pc_key)
        return [(pool[0],{'targets':pool[:2]})] if pool else []
    if number in {16,111,105}:
        if number in {16,111} and side!='USA':return []
        out=[]
        for c,u in sorted(view['cavalry'].items()):
            if u['side']!=side:continue
            reach=_view_within(view,graph,u['space'],4,river=True,special=number==111)
            pool=[]
            for n in reach:
                s=spaces[n]
                if _control(s)==side or _sp(view,enemy,n) or s['fort']==enemy or s['coastal_fort']:continue
                if n==view['capitals'].get(enemy):continue
                value=_props(graph,n).get('resource_value') or 0
                live=value>0 and not s['resource_destroyed']
                if number!=111 and side=='USA' and live:continue
                if number!=111 and side=='USA' and n in COASTAL_GUARDS and _control(spaces[COASTAL_GUARDS[n]])=='CSA' \
                        and not _sp(view,'CSA',COASTAL_GUARDS[n]):continue
                pool.append(((-value if number==111 and live else 0,)+pc_key(n),n))
            pool=[n for _k,n in sorted(pool)][:1 if number==105 else 2]
            if pool:
                choice={'brigade':c,'targets':pool}
                if number==105:choice['branch']='pc'
                out.append((pool[0],choice))
        return out
    if number==73:
        if side!='CSA':return []
        csa=[n for n in spaces if _sp(view,'CSA',n)]
        near=set()
        for n in csa:near|=set(_view_within(view,graph,n,2,river=True))
        rows=[]
        for n in near:
            total=spaces[n]['infantry']['USA']   # 4.24: infantry only
            if not total:continue
            s=spaces[n];army=s['army'] is not None and view['armies'][s['army']]['side']=='USA'
            rows.append((-(int(army and total==1)),-int(total==1 and bool(s['generals'])),-int(bool(s['coastal_fort'])),total,_name(n,descending),n))
        return [(r[-1],{'target':r[-1]}) for r in sorted(rows)[:3]]
    if number in {74,75,76,78}:
        out=[]
        for name,a in sorted(view['armies'].items()):
            if a['side']!=side or a.get('commander') is None:continue
            s=spaces[a['space']]
            if number==75 and s['state'] in {'Virginia','North Carolina','South Carolina','Florida'}:continue
            old=gens[a['commander']]
            def rating(g):return (g['offense'] or 0)+(g['defense'] or 0)
            better=[g for g in s['generals'] if g!=a['commander'] and gens[g]['side']==side and not gens[g]['cavalry']
                    and rating(gens[g])>rating(old)]
            if not better:continue
            best=sorted(better,key=lambda g:(-rating(gens[g]),-(gens[g]['political'] or 0),_name(g,descending)))[0]
            out.append((a['space'],{'branch':'relieve','army':name,'commander':best,
                                    'disposition':'remove' if number==76 else 'demote'}))
        return out
    if number==92:
        s=spaces['Baltimore']
        vacant=not any(s['infantry'].values()) and not s['generals'] and not s['cavalry'] and not s['army'] and s['fort']!='USA'
        return [('Baltimore',{})] if side=='CSA' and vacant and _control(s)!='CSA' else []
    if number==115:
        if side!='CSA':return []
        out=[]
        for port,fort in sorted(COASTAL_GUARDS.items()):
            if port not in BR_PORTS or port not in spaces or fort not in spaces:continue
            if spaces[port]['infantry']['CSA']<1:continue
            f=spaces[fort]
            if _control(f)=='USA' and not _sp(view,'USA',fort):out.append((fort,{'port':port}))
        return out
    if number==122:
        if side!='USA':return []
        count=sum(1 for a in view['armies'].values() if a['side']=='CSA' and spaces[a['space']]['state']=='Virginia')
        return [('',{})] if count>=2 else []
    return []


def _concentration_choices(view,graph,dispatch,number):
    """#75/#100-#103: rail transfers to a general next to a hostile space, then his attack."""
    from .events_moves import CONCENTRATION,BRANCHED,ORIGINAL_CONFEDERATE_STATES
    side=_side(view);enemy=_enemy(side);spaces=view['spaces'];gens=view['generals']
    maximum,reach,one_source,sides=CONCENTRATION[number]
    if side not in sides:return []
    descending=dispatch['tie_direction']=='descending'
    def hostile(n):
        x=spaces[n];return _sp(view,enemy,n)>0 or x['fort']==enemy or (x['coastal_fort'] and _control(x)==enemy)
    out=[]
    for general,g in sorted(gens.items()):
        if g['side']!=side or g['cavalry'] or g.get('space') not in spaces:continue
        home=g['space'];s=spaces[home]
        if _control(s)!=side or hostile(home):continue
        if s['state'] not in ORIGINAL_CONFEDERATE_STATES:continue   # 4.51
        targets=[n for n,e in graph.structural_neighbors(home,mode='land',turn=view['turn'])
                 if n in spaces and hostile(n) and not (e.get('blue_bar_at_endpoints',{}).get(n) and spaces[n]['fort']==enemy)]
        if not targets:continue
        # Friendly rail reach to the general's space (10.21 strategic movement).
        dist={home:0};q=deque([home])
        while q:
            n=q.popleft()
            if reach is not None and dist[n]>=reach:continue
            for m,_e in graph.structural_neighbors(n,mode='rail',turn=view['turn'],ordinary_strategy_round=False):
                if m in dist or m not in spaces or _control(spaces[m])!=side or hostile(m) or _sp(view,enemy,m):continue
                dist[m]=dist[n]+1;q.append(m)
        donors=[]
        for n in dist:
            if n==home:continue
            spare=spaces[n]['infantry'][side]-_floor(view,graph,side,n,set())
            if spare>0:donors.append((-spare,dist[n],_name(n,descending),n,spare))
        donors.sort()
        transfers=[];moved=0
        for _k,_d,_nm,n,spare in donors:
            take=min(spare,maximum-moved)
            if take<=0:break
            transfers.append([n,take]);moved+=take
            if one_source:break
        if not transfers:continue
        army=s['army'] if s['army'] and view['armies'][s['army']]['side']==side and view['armies'][s['army']].get('commander')==general else None
        if s['army'] and not army:continue   # a subordinate of an Army cannot be activated apart here
        available=s['infantry'][side]+moved-_floor(view,graph,side,home,{general})
        if army:
            kind='ARMY';cavalry=tuple(c for c in s['cavalry'] if view['cavalry'][c]['side']==side)
            infantry=max(0,min(15-len(cavalry),available))
        else:
            kind='CORPS';cavalry=();infantry=max(0,min(6,available))
        if infantry<1:continue
        target=sorted(targets,key=lambda n:_target_key(view,graph,dispatch,side,n))[0]
        edge=next(e for m,e in graph.structural_neighbors(home,mode='land',turn=view['turn']) if m==target)
        mode=[m for m in ('rail','road') if m in edge['modes'] and graph.available(edge,m,view['turn'])][0]
        move={'kind':kind,'commander':general,'infantry':infantry,'cavalry':cavalry,
              'steps':[{'action':'move','destination':target,'edge_id':edge['source_record_id'],'mode':mode}]}
        if army:move['army']=army
        else:move['companions']=()
        choice={'general':general,'transfers':transfers,'move':move}
        if number in BRANCHED:choice['branch']='concentration'
        out.append((target,choice))
    return sorted(out,key=lambda x:_target_key(view,graph,dispatch,side,x[0]))[:4]


def _structural_route_table(graph,origin,turn,maximum,descending=False):
    """Bounded two-prefix BFS, shared across targets and payment alternatives.

    The result is a candidate source only. Pruning prefixes is another explicit
    policy-parity gap, since legal route finding depends on the actual force.
    It cannot certify no route from an absent table entry.
    """
    found={origin:[]};q=deque([(origin,(origin,),())])
    while q:
        name,spaces,edge_ids=q.popleft()
        if len(edge_ids)>=maximum:continue
        neighbors=graph.structural_neighbors(name,mode='land',turn=turn)
        neighbors.sort(key=lambda item:(_name(item[0],descending),item[1]['source_record_id']))
        for other,edge in neighbors:
            if other in spaces:continue
            routes=found.setdefault(other,[])
            entry=(spaces+(other,),edge_ids+(edge['source_record_id'],))
            if len(routes)>=2 or entry in routes:continue
            routes.append(entry);q.append((other,*entry))
    return found


def _march_conversions(view,side,steps,spaces,target_convert):
    """Army conversion march (Force Procedure E, step 2; Union from 0.4, both bots from 0.5).

    An Army spends the movement points its route leaves unused on converting
    the spaces it passes (5.26), from the friendly end forward, so that each
    conversion keeps a friendly or neutral chain behind it for the pre-1864
    supply check. An enemy-controlled space it does not convert ends the chain.
    """
    enemy=_enemy(side)
    moves=[x for x in steps if x['action']=='move']
    budget=6-len(moves)-int(target_convert)
    if budget<=0:return steps
    out=[];chain=True
    for index,step in enumerate(steps):
        out.append(step)
        if step['action']!='move' or index==len(steps)-1:continue
        name=step['destination'];s=view['spaces'][name]
        if _control(s)==side:continue
        eligible=(chain and budget>0 and not _sp(view,enemy,name) and s['fort']!=enemy
                  and name!=view['capitals'].get(enemy) and not (side=='CSA' and s['coastal_fort']))
        if eligible:
            out.append({'action':'convert'});budget-=1
        elif _control(s)==enemy:
            chain=False
    return out


DRIVE_MIN_INFANTRY=8   # field infantry an Army needs before it drives (0.8.0)
DRIVE_RATIO=1.5        # the drive outweighs the objective's holders and nearest support
DRIVE_ENDPOINTS=4      # furthest drive endpoints offered per Army and card
# 0.13: a drive carries its goal's SW value, so that autoplay ranks it with the
# Union's other SW plays. FTP_DRIVE_SW=0 restores 0.12.
DRIVE_SW=__import__('os').environ.get('FTP_DRIVE_SW','1')!='0'
CAPITAL_FLIGHT_SW=15   # 11.22: the Confederate government's flight
SW_1861=__import__('os').environ.get('FTP_SW_1861','0') in ('1','both','union')   # 1861 candidate: drives in 1861 too


def _drive_objectives(view,graph):
    """Union drive objectives (Design Specification 4, Union offensive doctrine).

    Every undestroyed Confederate resource space, and the Confederate capital.
    An Army that converts a resource space destroys it: its value in SW moves
    from the Confederacy to the Union, and it is one of the three 12.1.1
    conditions; all of them with the ports closed is a 17.22 victory.
    """
    out={}
    for n,s in view['spaces'].items():
        if _control(s)=='USA':continue
        value=_props(graph,n).get('resource_value') or 0
        if value>0 and not s['resource_destroyed']:out[n]=value
    capital=view['capitals'].get('CSA')
    if capital in view['spaces'] and _control(view['spaces'][capital])!='USA':
        out[capital]=max(out.get(capital,0),12)
    return out


def _hostile(view,side,name):
    s=view['spaces'][name];enemy=_enemy(side)
    return _sp(view,enemy,name)>0 or s['fort']==enemy or bool(s['coastal_fort'] and _control(s)==enemy)


def _own_army_at(view,side,name):
    army=view['spaces'][name]['army']
    return army is not None and view['armies'].get(army,{}).get('side')==side


def _drive_paths(view,graph,side,origin,descending=False):
    """Shortest land paths from an Army; a hostile space ends a path (a battle stops the march).

    An Army may pass through another friendly Army (5.24), but a drive never
    ends on one (the endpoint screen below).
    """
    turn=view['turn'];prev={origin:None};dist={origin:0};q=deque([origin])
    while q:
        name=q.popleft()
        if name!=origin and _hostile(view,side,name):continue
        neighbors=graph.structural_neighbors(name,mode='land',turn=turn)
        neighbors.sort(key=lambda item:(_name(item[0],descending),item[1]['source_record_id']))
        for other,edge in neighbors:
            if other in dist or other not in view['spaces']:continue
            dist[other]=dist[name]+1;prev[other]=(name,edge['source_record_id']);q.append(other)
    return dist,prev


def _enemy_near(view,graph,side,name,steps):
    """The largest enemy stack within ``steps`` land steps of ``name`` (excluding it)."""
    enemy=_enemy(side);seen={name};frontier=[name];best=0
    for _ in range(steps):
        nxt=[]
        for n in frontier:
            for other,_edge in graph.structural_neighbors(n,mode='land',turn=view['turn']):
                if other in seen or other not in view['spaces']:continue
                seen.add(other);nxt.append(other);best=max(best,_sp(view,enemy,other))
        frontier=nxt
    return best


def _drive_proposals(view,graph,dispatch,card,forms,cache):
    """Union Army drives (Design Specification 4 and Force Procedure E, 0.8.0).

    A Union Army with at least DRIVE_MIN_INFANTRY field infantry marches its
    whole field force along the shortest land path towards the nearest drive
    objective (_drive_objectives) that it outweighs DRIVE_RATIO to one, counting
    the holders and the largest enemy stack next to the objective. It
    converts spaces on the way (the 0.4
    conversion march). The furthest legal endpoint short of a space adjacent to
    an enemy stack as large as the drive is preferred; the objective itself is
    an ATTACK when it is held. Leaving the Union capital, the Army keeps there
    the largest enemy stack within two spaces. Drive endpoints are tier 3, and
    each space still to go after the move costs one more play to benefit.
    """
    side=_side(view)
    if side!='USA' or not (view.get('scenario')=='campaign' or (SW_1861 and view.get('scenario')=='1861')):return []
    objectives=cache.get('objectives')
    if objectives is None:objectives=cache['objectives']=_drive_objectives(view,graph)
    if not objectives:return []
    descending=dispatch['tie_direction']=='descending'
    if 'records' not in cache:cache['records']={e['source_record_id']:e for e in graph.edges}
    records=cache['records'];turn=view['turn'];out=[]
    for form in forms:
        if form['kind']!='ARMY' or form['package']!='field':continue
        origin=form['origin'];infantry=form['infantry']
        if origin==view['capitals'].get(side):
            key=('guard',origin)
            if key not in cache:cache[key]=_enemy_near(view,graph,side,origin,2)
            infantry=min(infantry,view['spaces'][origin]['infantry'][side]-cache[key])
        if infantry<DRIVE_MIN_INFANTRY:continue
        key=('paths',origin)
        if key not in cache:cache[key]=_drive_paths(view,graph,side,origin,descending)
        dist,prev=cache[key]
        # Only an objective the drive outweighs: its own holders and the
        # largest enemy stack next to it, each at most 1/DRIVE_RATIO of the
        # drive (the Union mass-attack ratio).
        reach=[]
        for n in objectives:
            if n not in dist or n==origin:continue
            near=('near',n)
            if near not in cache:cache[near]=_enemy_near(view,graph,side,n,1)
            if DRIVE_RATIO*max(_sp(view,_enemy(side),n),cache[near])<=infantry:reach.append(n)
        if not reach:continue
        goal=min(reach,key=lambda n:(dist[n],-objectives[n],_name(n,descending)))
        path=[goal];eids=[]
        while prev[path[-1]] is not None:
            before,eid=prev[path[-1]];eids.append(eid);path.append(before)
        path.reverse();eids.reverse();total=len(path)-1
        offered=0
        for k in range(min(total,6),0,-1):
            if offered>=DRIVE_ENDPOINTS:break
            endpoint=path[k];es=view['spaces'][endpoint]
            if _own_army_at(view,side,endpoint):continue
            hostile=_hostile(view,side,endpoint);convert=_control(es)!=side
            if k+int(convert)>6:continue
            if not hostile:
                near=('near',endpoint)
                if near not in cache:cache[near]=_enemy_near(view,graph,side,endpoint,1)
                if cache[near]>=infantry:continue
            steps=[]
            for dest,eid in zip(path[1:k+1],eids[:k]):
                edge=records[eid];modes=[m for m in ('rail','road') if m in edge['modes'] and graph.available(edge,m,turn)]
                if not modes:break
                steps.append({'action':'move','destination':dest,'edge_id':eid,'mode':modes[0]})
            if len(steps)!=k:continue
            spaces=tuple(path[:k+1])
            steps=_march_conversions(view,side,steps,spaces,convert)
            if convert:steps.append({'action':'convert'})
            payload={x:deepcopy(v) for x,v in form.items() if x not in {'package','range','offense'}}
            payload.update(infantry=infantry,steps=tuple(steps),route=spaces,edge_ids=tuple(eids[:k]),
                           objective_target=endpoint,expected_enemy_entry=hostile)
            if DRIVE_SW:
                payload.update(drive_goal=goal,drive_value=objectives[goal]+
                               (CAPITAL_FLIGHT_SW if goal==view['capitals'].get('CSA') else 0))
            proposal=_proposal(view,graph,'move',card,'OC','ATTACK' if hostile else 'MANEUVER',endpoint,payload,package='field')
            out.append(replace(proposal,target_tier=3,plays_to_benefit=1+total-k));offered+=1
    return out


def generate_proposals(view,graph,dispatch,services):
    """Enumerate sourced public proposals without claiming their legality.

    Ordinary political/movement/construction are explicit. Event selectors
    still outside this implementation remain visible frontier proposals.
    """
    side=_side(view);enemy=_enemy(side);out=[]
    hand=sorted(view['own_hand']);names=list(view['spaces'])
    pc_pool,pc_unknown=_pc_targets(view,graph,dispatch,services)
    route_cache={};drive_cache={};drives=[]
    functions=_query(services,'function_proposals',view,dispatch)
    for card in hand:
        ops=CARDS[card]['ops']
        if card not in {81,82} and not(side=='USA' and card==14):
            out.append(_proposal(view,graph,'discard',card,'DISCARD','FALLBACK','',{}))
        if pc_pool:
            # Every possible first target is represented, with source-ranked
            # sequential followers. LOC-chain alternatives remain explicit.
            for first in pc_pool:
                targets=[first]+[n for n in pc_pool if n!=first][:max(0,ops-1)]
                out.append(_proposal(view,graph,'politics',card,'OC','POLITICS',first,{'targets':tuple(targets)}))
        for target in pc_unknown:
            out.append(_proposal(view,graph,'politics',card,'OC','POLITICS',target,{'targets':(target,),'loc_unresolved':True}))
        for n,s in view['spaces'].items():
            if _control(s)!=side or _sp(view,enemy,n):continue
            if not s['fort'] and not s['coastal_fort'] and ops>=(1 if side=='USA' else 3):
                out.append(_proposal(view,graph,'fort',card,'OC','FORT',n,{'space':n}))
            if ops>=2 and not s['army'] and _sp(view,side,n)>=5:
                generals=[g for g in s['generals'] if view['generals'][g]['side']==side and not view['generals'][g]['cavalry']]
                if generals:
                    highest=max(view['generals'][g]['political'] for g in generals)
                    available=[a for a in ARMIES[side] if a not in view['armies'] and not any(x.get('name')==a for x in view.get('army_return_track',[]))]
                    for g in generals:
                        if view['generals'][g]['political']==highest and available:
                            out.append(_proposal(view,graph,'army',card,'OC','COMMAND',n,{'space':n,'army_name':available[0],'commander':g}))
        forms=_formations(view,graph,dispatch,card)
        drives.extend(_drive_proposals(view,graph,dispatch,card,forms,drive_cache))
        targets=sorted(names,key=lambda n:_target_key(view,graph,dispatch,side,n))
        for target in targets:
            ts=view['spaces'][target];target_enemy=_sp(view,enemy,target)>0 or ts['fort']==enemy or ts['coastal_fort'] and _control(ts)==enemy
            support=ts['infantry'][side]>0 and (ts['army'] is not None or target==_objective(view,side))
            if _control(ts)==side and not support:continue
            for form in forms:
                origin=form['origin']
                if origin==target:
                    routes=[None] if form['kind']=='ARMY' and _control(ts)!=side or form['kind']=='CAVALRY' and ts['pc']==enemy else []
                else:
                    key=(origin,form['range'])
                    if key not in route_cache:
                        route_cache[key]=_structural_route_table(graph,origin,view['turn'],form['range'],dispatch['tie_direction']=='descending')
                    routes=route_cache[key].get(target,[])
                for route in routes:
                    if route is None:steps=[];spaces=(origin,);eids=()
                    else:
                        spaces,eids=route;steps=[]
                        records={e['source_record_id']:e for e in graph.edges}
                        for endpoint,eid in zip(spaces[1:],eids):
                            edge=records[eid];modes=[m for m in ('rail','road') if m in edge['modes'] and graph.available(edge,m,view['turn'])]
                            steps.append({'action':'move','destination':endpoint,'edge_id':eid,'mode':modes[0]})
                    if form['kind']=='ARMY' and form['infantry'] and route is not None:
                        steps=_march_conversions(view,side,steps,spaces,_control(ts)!=side)
                    if form['kind']=='ARMY' and form['infantry'] and _control(ts)!=side:steps.append({'action':'convert'})
                    if form['kind']=='CAVALRY' and ts['pc']==enemy and ts['home_side'] in {None,side}:steps.append({'action':'remove_pc'})
                    payload={k:deepcopy(v) for k,v in form.items() if k not in {'package','range','offense'}}
                    payload.update(steps=tuple(steps),route=tuple(spaces),edge_ids=tuple(eids),objective_target=target,expected_enemy_entry=target_enemy)
                    if form['kind']=='DIVISION':payload.update(modes=tuple(x['mode'] for x in steps if x['action']=='move'))
                    purpose='ATTACK' if target_enemy else 'SUPPORT' if support else 'RAID' if side=='CSA' and form['kind']=='CAVALRY' else 'MANEUVER'
                    if form.get('leaderless'):payload['leaderless']=True
                    out.append(_proposal(view,graph,'move',card,'EC' if form.get('leaderless') else 'OC',purpose,target,payload,package=form['package']))
        special_allowed=(card not in {81,82} or view.get('own_special_eligibility',{}).get(str(card)) is True)
        if CARDS[card]['event_side'].upper() in {side,'BOTH'} and special_allowed:
            for target,choices in _event_choices(view,graph,dispatch,services,card):
                family=EVENTS[card]['event_family']
                purpose='CAMPAIGN' if 'campaign' in family else 'NAVAL' if family=='naval_move' else 'EVENT'
                out.append(_proposal(view,graph,'event',card,'EC',purpose,target,{'choices':choices,'event_family':family,'selector':EVENTS[card]['target_selector']}))
        # A paid reorganization/relief and ordinary naval operation are whole
        # game functions. Their missing complete target construction is visible,
        # rather than implying that no useful legal such function exists.
        if functions is None:
            for kind,purpose in [('relief','COMMAND'),('reorganize','COMMAND')]+([('naval','NAVAL')] if ops>=3 else []):
                out.append(_proposal(view,graph,kind,card,'OC',purpose,'',{'selection_unresolved':True}))
            continue
        # A rules service that constructs concrete relief, reorganization and
        # naval choices replaces the frontier placeholders. Each spec names its
        # own payment restriction; the service still assesses every proposal.
        for spec in functions:
            use=spec.get('use','OC')
            if spec.get('cards') is not None and card not in spec['cards']:continue
            if use=='OC' and ops<spec.get('minimum_ops',1):continue
            if use=='OC' and spec.get('exact_ops') is not None and ops!=spec['exact_ops']:continue
            if use=='EC' and spec.get('cards') is None:continue
            out.append(_proposal(view,graph,spec['kind'],card,use,spec['purpose'],spec['target'],deepcopy(spec['payload'])))
    if drives:
        # A drive that coincides with an ordinary move keeps the drive's rank.
        ids={p.id for p in drives}
        out=[p for p in out if p.id not in ids]+drives
    return out


def _assessment(services,view,dispatch,proposal):
    fn=getattr(services,'assess',None)
    if fn is None:return Assessment(None,'Live proposal assessment service is missing')
    # The planner already owns a fresh public copy. Check its immutable binding
    # before returning a decision, avoiding thousands of repeated full-board
    # copies for a read-only rules service.
    binding=_hash(asdict(proposal))
    result=fn(view,dispatch,proposal)
    if binding!=_hash(asdict(proposal)):
        raise ValueError('Rule service mutated the proposed action or payload')
    if isinstance(result,dict):result=Assessment(**result)
    if not isinstance(result,Assessment) or result.legal not in {True,False,None} or type(result.legal) not in {bool,type(None)}:
        raise ValueError('Rule service must return a tri-state Assessment')
    return result


def _candidate(view,graph,proposal,assessment,*,optimistic=False,scan_complete=False):
    overrides=dict(assessment.candidate_fields)
    if set(overrides)&MANDATORY_FIELDS:raise ValueError('Rule assessment cannot change proposal identity, action, payment, target or legal result')
    permitted={f.name for f in fields(Candidate)}
    if set(overrides)-permitted:raise ValueError('Unknown Candidate assessment fields')
    base={'id':proposal.id,'purpose':proposal.purpose,'card_number':proposal.card_number,'use':proposal.use,
          'target':proposal.target,'theatre':_theatre(view,proposal.target),'legal':assessment.legal is True,
          'tier':proposal.target_tier,'plays_to_benefit':proposal.plays_to_benefit,
          'known_sw_benefit':proposal.known_sw_benefit,'infantry_exposed':proposal.exposed_infantry,
          'minimum_ops':1,'meaningful':proposal.use!='DISCARD',
          'payment_group':_hash({k:v for k,v in asdict(proposal).items() if k not in {'id','card_number'}}) if proposal.use=='OC' else None}
    if proposal.kind=='move':
        base['minimum_ops']=proposal.payload['infantry'] if proposal.payload['kind']=='DIVISION' else \
            1 if proposal.payload.get('commander') is None else view['generals'][proposal.payload['commander']]['strategy']
    elif proposal.kind=='army':base['minimum_ops']=2
    elif proposal.kind=='fort':base['minimum_ops']=1 if proposal.side=='USA' else 3
    base.update(overrides)
    if optimistic:
        base.update(legal=True,meaningful=True,event_legal=proposal.use=='EC')
        base.setdefault('urgency',5 if scan_complete else 0)
        base['known_sw_benefit']=max(base.get('known_sw_benefit',0),10**6)
        if base.get('requires_battle') or proposal.purpose=='ATTACK':
            base.update(favorable_pairs=36,prospect_outcome='verified_objective')
    return Candidate(**base)


def _bounded_known_candidates(view,dispatch,context,candidates,by_id,assessments):
    """Apply the paper's three-target/two-formation/one-rescue workload limit.

    The live service has already established actual legal source/route/effect
    eligibility. Unknown proposals are never removed by this known-only sieve.
    Urgent/compulsory candidates retain their prescribed global priority.
    """
    urgent=[c for c in candidates if c.urgency<5]
    ordinary=[c for c in candidates if c.urgency>=5]
    chosen=list(urgent);report={}
    for purpose in sorted({c.purpose for c in ordinary}):
        group=[c for c in ordinary if c.purpose==purpose]
        # A discard has no target/formation investigation and remains fallback.
        if all(c.use=='DISCARD' for c in group):chosen.extend(group);continue
        useful=[c for c in group if c.meaningful]
        targets=sorted({c.target for c in useful},key=lambda n:min(rank_key(c,context,dispatch,CARDS) for c in useful if c.target==n))[:3]
        record={'targets':targets,'formations':{}}
        for target in targets:
            rows=[c for c in useful if c.target==target]
            moving=[c for c in rows if by_id[c.id].kind=='move']
            chosen.extend(c for c in rows if by_id[c.id].kind!='move')
            if not moving:continue
            formations={}
            for c in moving:
                p=by_id[c.id];d=p.payload
                key=(d['kind'],d['origin'],d['commander'],tuple(d.get('companions',())),tuple(d.get('cavalry',())))
                formations.setdefault(key,[]).append(c)
            def full_key(key):
                cs=formations[key];p=by_id[max(cs,key=lambda c:by_id[c.id].payload['infantry']).id];d=p.payload
                offense=view['generals'][d['commander']]['offense'] if d['commander'] else 0
                return (-(d['infantry']+len(d.get('cavalry',()))),-offense,min(c.minimum_ops for c in cs),_name(d['commander'] or d['origin'],dispatch['tie_direction']=='descending'))
            keys=sorted(formations,key=full_key)
            first=keys[0];selected=[first]
            remaining=[k for k in keys if k!=first]
            if remaining:
                second=min(remaining,key=lambda k:(min(c.minimum_ops for c in formations[k]),full_key(k)))
                selected.append(second)
            initial=[c for k in selected for c in formations[k]]
            accepted,_=choose(context,dispatch,initial,CARDS)
            if accepted is None and any(c.requires_battle or c.purpose=='ATTACK' for c in initial):
                # Only a formation that would fight is an offensive rescue; a
                # move with no battle has no offensive total to compare.
                remaining=[k for k in keys if k not in selected and any(c.requires_battle for c in formations[k])]
                if remaining:
                    totals={key:max((assessments[c.id].details.get('offensive_total',-1) for c in formations[key]),default=-1) for key in remaining}
                    if any(type(n)is not int or n<0 for n in totals.values()):
                        record['rescue_unresolved']=True
                    else:
                        selected.append(min(remaining,key=lambda key:(-totals[key],full_key(key))))
            chosen.extend(c for key in selected for c in formations[key])
            record['formations'][target]=[list(k[:3]) for k in selected]
        report[purpose]=record
    return chosen,report


def plan_normal(view:Mapping,graph:MapGraph,services,dispatch=None,*,approximate=False)->ActionDecision:
    """Return a real public-information proposal or the first unresolved frontier.

    ``dispatch`` may be explicit or services.dispatch. All actual execution
    remains the caller's duty. This constructor still reports its documented
    incomplete route, event, reorganization and Campaign selector coverage.
    """
    view=deepcopy(dict(view));side=_side(view)
    if any(k in view for k in {'hands','opponent_hand','enemy_hand','deck','seed','dice_rng_state','general_rng_state','draw_pile'}):
        raise ValueError('Planner input contains private/future game data')
    if view.get('phase')!='strategy' or view.get('game_over') or view.get('resolving_cards'):raise ValueError('Planner needs a free actual normal Strategy round')
    dispatch=deepcopy(dispatch if dispatch is not None else getattr(services,'dispatch',None))
    if not isinstance(dispatch,dict) or dispatch.get('side')!=side:raise ValueError('Actual current same-side Dispatch required')
    public_binding=_hash(view);dispatch_binding=_hash(dispatch)
    hand=tuple(view['own_hand'])
    if len(set(hand))!=len(hand) or any(type(n)is not int or n not in CARDS for n in hand):raise ValueError('Actual unique own hand required')
    global_state=_query(services,'global_context',view,dispatch) or {}
    own_special=view.get('own_special_eligibility',{})
    eligible=tuple(n for n in (81,82) if own_special.get(str(n)) is True)
    context=PublicContext(side,hand,mandatory_event_ids=tuple(global_state.get('mandatory_event_ids',())),
        special_event_eligible=tuple(global_state.get('special_event_eligible',eligible)),
        strategy_round=view.get('normal_round',{}).get(side,0)+1,cards_left=len(hand),
        opponent_cards_left=view['opponent_card_count'],objective=_objective(view,side),
        objective_plays_remaining=view.get('objectives',{}).get(side,{}).get('plays_remaining',0),
        critical_response_ids=tuple(global_state.get('critical_response_ids',())))
    proposals=generate_proposals(view,graph,dispatch,services)
    candidates=[];unknown=[];assessed={};by_id={p.id:p for p in proposals}
    for p in proposals:
        a=_assessment(services,view,dispatch,p);assessed[p.id]=a
        if a.legal is None:unknown.append((p,a))
        elif a.legal:candidates.append(_candidate(view,graph,p,a))
    if _hash(view)!=public_binding or _hash(dispatch)!=dispatch_binding:
        raise ValueError('Read-only rule service mutated planner public input or Dispatch')
    candidates,bounds=_bounded_known_candidates(view,dispatch,context,candidates,by_id,assessed)
    selected,diagnostics=choose(context,dispatch,candidates,CARDS)
    scan=global_state.get('public_priority_scan_complete') is True
    threatening=[]
    for p,a in unknown:
        possible=_candidate(view,graph,p,a,optimistic=True,scan_complete=scan)
        if selected is None or rank_key(possible,context,dispatch,CARDS)<=rank_key(selected,context,dispatch,CARDS):
            threatening.append({'id':p.id,'kind':p.kind,'purpose':p.purpose,'target':p.target,'reason':a.reason,'card':p.card_number})
    diagnostics.update(proposal_count=len(proposals),assessed_legal=len(candidates),unresolved_count=len(unknown),
        unresolved_precedence=threatening,public_priority_scan_complete=scan,
        paper_workload_sieve=bounds,
        full_policy_constructor_ready=False,
        construction_limits=['Two shortest structural routes do not establish two shortest legal routes',
            'Intermediate pickup/drop and staging/LOC-conversion plans remain incomplete',
            'Some whole-event, command, ordinary naval and Campaign selectors remain explicit frontiers',
            'Current construction is not yet accepted as complete paper-policy parity'])
    if not scan:
        return ActionDecision(None,None,diagnostics,True,'Complete public immediate-win/defeat/Army priority scan is not certified')
    if any(v.get('rescue_unresolved') for v in bounds.values()) and not approximate:
        return ActionDecision(None,None,diagnostics,True,'Failure-only third-formation offensive comparison remains unresolved')
    if threatening and not approximate:
        return ActionDecision(None,None,diagnostics,True,'Unresolved legal/policy candidates could precede the selected action')
    if selected is None:return ActionDecision(None,None,diagnostics,True,'No certified legal action and no legal discard')
    p=by_id[selected.id]
    diagnostics['selected_execution_supported']=assessed[p.id].execution_supported
    return ActionDecision(p,selected,diagnostics)

