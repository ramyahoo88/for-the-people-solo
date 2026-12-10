"""Live rules services shared by the developing whole-game runner.

Rule queries may inspect the physical state to enforce the game, but every
decision callback receives only its own public view. Assessment never rolls
future dice or executes a speculative battle to discover its seeded result.
The full public strategic-priority scan is a separate required planner input.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from copy import deepcopy
from hashlib import sha256
import json

from .state import RulesBlocked
from .graph import MapGraph
from .controller import policy_view, DISPATCHES
from .supply import SupplyResolver, TRANSCRIBED_MAP_COMPLETE
from .naval import NavalResolver
from .turns import TurnDriver, CardAuthorization, CARDS, CAMPAIGNS
from .phase_actions import choose_excess_generals, resolve_attrition_with_choices
from .administration import resolve_capital_relocation, resolve_turn_end, play_relieve_commander


def public_hash(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


@dataclass(frozen=True)
class PublicPriorityScan:
    """A version-bound public scan, not a free strategic-certification flag.

    The source describes how immediate victories, defeat, Army/LOC threats and
    compulsory checkpoints were actually assessed. A missing scan blocks the
    autonomous planner. A supplied manual audit remains labelled manual.
    """
    view_hash: str
    source: str
    complete: bool
    mode: str = 'manual_rules_audit'
    action_fields: dict | None = None


class RulesServices:
    def __init__(self,state,graph=None,*,priority_scan=None,local_connectivity_complete=False,campaign_selector=None):
        self._state=state
        self.graph=graph or MapGraph.load()
        self.priority_scan=priority_scan
        self.local_connectivity_complete=local_connectivity_complete
        self.response_policy=None
        self.campaign_selector=campaign_selector

    def naval(self,work):
        return NavalResolver(work,self.graph)

    def supply(self,work,side,space,*,excluded_space=None):
        return SupplyResolver(work,self.graph,self.naval(work),completeness=TRANSCRIBED_MAP_COMPLETE,
            event117_active=work.event_flags.get('st_marks_blockade_runner',False)).loc(
                side,space,excluded_space=excluded_space)

    def connected(self,work,side,space,target):
        """8.1 LOC between two explicit spaces (e.g. 5.62's two Armies)."""
        return SupplyResolver(work,self.graph,self.naval(work),completeness=TRANSCRIBED_MAP_COMPLETE,
            event117_active=work.event_flags.get('st_marks_blockade_runner',False)).loc_to(side,space,(target,))

    def valley_loc(self,work,side,space):
        return SupplyResolver(work,self.graph,self.naval(work),completeness=TRANSCRIBED_MAP_COMPLETE,
            event117_active=work.event_flags.get('st_marks_blockade_runner',False)).loc_to(side,space,
                ('Winchester, VA','Staunton','Strasburg'))

    def _validate_view(self,view,side):
        if side not in {'USA','CSA'}:
            raise ValueError('Actual faction required')
        base=self._state.public_view(side)
        if any(view.get(k)!=v for k,v in base.items()):
            raise ValueError('Rules query needs the current own-hand/public board view')
        if any(k in view for k in ('deck','hands','seed','dice_rng_state','general_rng_state','dispatch_state')):
            raise ValueError('Private replay state cannot be a policy input')

    @staticmethod
    def _validate_action_use(proposal):
        required={'politics':'OC','army':'OC','fort':'OC','relief':'OC','reorganization':'OC',
                  'move':'OC','military':'OC','event':'EC','campaign':'EC','discard':'DISCARD'}
        if proposal.kind=='move' and proposal.payload.get('leaderless'):
            if proposal.use!='EC':raise ValueError('An event Corps move is the card\'s event')
            return
        if proposal.kind in required and proposal.use!=required[proposal.kind]:
            raise ValueError('The selected action kind requires actual '+required[proposal.kind]+' use')
        if proposal.kind=='naval' and proposal.use not in {'OC','EC'}:
            raise ValueError('A naval action uses its actual OC or printed naval EC')

    def loc_status(self,view,side,space):
        self._validate_view(view,side)
        return self.supply(self._state,side,space)

    def port_open(self,view,name):
        #The identity of the acting viewer is grounded in its own objective
        #entry; the rule query receives no opposing hand or future event.
        side=next(iter(view.get('objectives',{})),None)
        self._validate_view(view,side)
        from .reinforcements import blockade_port_open
        return blockade_port_open(self._state,self.graph,name,self.naval(self._state))

    def global_context(self,view,dispatch):
        side=dispatch['side'];self._validate_view(view,side)
        scan=self.priority_scan
        eligible=view['own_special_eligibility']
        special=tuple(n for n in (81,82) if eligible.get(str(n)))
        mandatory=(81,) if 81 in special else ()
        return {'mandatory_event_ids':mandatory,'special_event_eligible':special,
                'critical_response_ids':(),
                'public_priority_scan_complete':bool(isinstance(scan,PublicPriorityScan)
                    and scan.complete and scan.source and scan.view_hash==public_hash(view)),
                'priority_scan_mode':scan.mode if isinstance(scan,PublicPriorityScan) else 'unimplemented',
                'limit':'Ordinary execution support does not prove whole-board strategic priority coverage'}

    def event_context(self):
        from .board_events import BoardEventContext
        from .reinforcements import blockade_port_open
        from .battle import apply_force_loss
        def loss_selector(view,number,affected,count):
            #The board adapter supplies the legal chooser's own public view.
            candidates=[n for n,s in view['spaces'].items() if s['infantry'][affected]]
            side=next(iter(view['objectives']))
            objective=view['objectives'][side].get('target')
            def key(n):
                s=view['spaces'][n]
                if side==affected:
                    return (n==view['capitals'][affected],s['army'] is not None,n==objective,
                            s['infantry'][affected],n.casefold())
                return (n!=view['capitals'][affected],s['army'] is None,n!=objective,
                        s['infantry'][affected],n.casefold())
            counts={n:view['spaces'][n]['infantry'][affected] for n in candidates};result=[]
            for _ in range(count):
                legal=[n for n in candidates if counts[n]>0
                       and (number not in {20,31} or n not in result)
                       and (number!=20 or counts[n]+sum(view['cavalry'][c]['side']==affected for c in view['spaces'][n]['cavalry'])>1)
                       and (number!=5 or counts[n]+sum(view['cavalry'][c]['side']==affected for c in view['spaces'][n]['cavalry'])>1)]
                if number==39:
                    eastern=[n for n in legal if view['spaces'][n]['state'] in {'Pennsylvania','Maryland','New Jersey','DC'}]
                    if eastern:legal=eastern
                if not legal:raise ValueError('Printed loss quantity cannot be assigned to actual infantry')
                n=min(legal,key=key);result.append(n);counts[n]-=1
            return tuple(result)
        def infantry_loss(work,side,name,count,*,cause='event'):
            return apply_force_loss(work,side,name,count,cause='actual card infantry loss: '+cause,
                                    context={'choose_excess_generals':choose_excess_generals})
        return BoardEventContext(graph=self.graph,loc=self.supply,
            port_open=lambda work,name:blockade_port_open(work,self.graph,name,self.naval(work)),
            loss_selector=loss_selector,infantry_loss=infantry_loss)

    def battle_context(self,work,extra=None):
        from .responses import resolve_retreat_choices,choose_retreat
        from .naval_retreat import naval_retreat_choices,execute_naval_retreat
        def retreat_provider(state,side,space,approach):
            naval_provider=None
            try:
                from .naval_retreat import naval_retreat_choices
                naval_provider=lambda s,o,b,a:naval_retreat_choices(s,self.graph,o,b,a,self.supply)
            except ImportError:pass
            return resolve_retreat_choices(state,self.graph,side,space,approach,loc=self.supply,
                naval_oracle=self.naval(state),naval_provider=naval_provider,
                connectivity_complete=self.local_connectivity_complete)
        def select_retreat(view,choices):
            chooser=choices.highest_priority()[0].chooser
            current=work.dispatch_state.get(chooser,{}).get('deck',{}).get('current')
            if current not in DISPATCHES:raise RulesBlocked('Retreat needs its existing face-up Dispatch',subsystem='dispatch_lifecycle')
            return choose_retreat(view,choices,DISPATCHES[current])
        def execute_retreat(state,formation,space,approach,selected):
            return execute_naval_retreat(state,self.graph,formation,space,approach,selected,self.supply,
                context={'choose_excess_generals':choose_excess_generals})
        return {'loc':self.supply,'retreat_provider':retreat_provider,'choose_retreat':select_retreat,
                'naval_retreat_executor':execute_retreat,
                'choose_excess_generals':choose_excess_generals,**(extra or {})}

    def battle(self,work,formation,origin,destination,context=None):
        from .battle import resolve_land_battle
        ctx=self.battle_context(work,context)
        return resolve_land_battle(work,formation,origin,destination,ctx)

    def enable_responses(self):
        from .response_policy import ResponsePolicy
        from .naval_retreat import naval_retreat_choices,execute_naval_retreat
        self.response_policy=ResponsePolicy(self.graph,self.supply,crossing=self.crossing,
            naval_oracle=self.naval,local_connectivity_complete=self.local_connectivity_complete,
            naval_retreat_provider=lambda work,side,space,approach:naval_retreat_choices(work,self.graph,side,space,approach,self.supply),
            naval_retreat_executor=lambda work,formation,space,approach,selected:execute_naval_retreat(
                work,self.graph,formation,space,approach,selected,self.supply,
                context={'choose_excess_generals':choose_excess_generals}))
        return self.response_policy

    def crossing(self,work,side,origin,destination,edge,formation=None):
        return self.naval(work).crossing_allowed(side,origin,destination,edge,formation)

    def route_crossings(self,work,side,origin,steps,formation):
        """True, False or None (unknown) for every river crossing of a planned move.

        No crossing into an enemy fort; a Confederate crossing needs the
        bar-specific naval-control answer (6.24-6.26).
        """
        from copy import deepcopy
        enemy='CSA' if side=='USA' else 'USA'
        edges=self.__dict__.setdefault('_edges_by_id',{e['source_record_id']:e for e in self.graph.edges})
        location=origin
        for step in steps:
            if step.action!='move':
                continue
            edge=edges[step.edge_id];bars=edge.get('blue_bar_at_endpoints',{})
            dest=work.spaces[step.destination]
            if bars.get(step.destination) and (dest.fort==enemy or (dest.coastal_fort and dest.control==enemy)):
                return False
            if side=='CSA' and any(bars.values()):
                allowed=self.crossing(work,side,location,step.destination,deepcopy(edge),deepcopy(formation))
                if not allowed:
                    return allowed
            location=step.destination
        return True

    def assess(self,view,dispatch,proposal):
        """Authorize a prepared choice without discovering future dice/cards.

        Full movement prospect and all public strategic-emergency predicates
        still require a completed route/tactical scan; uncertainty survives.
        """
        from .planner import Assessment
        from .political_action import play_political_oc
        from .events import prepare_event,UnsupportedEvent,EventError,PREPARED_IDS
        from .board_events import prepare_board_event,BOARD_EVENT_IDS
        self._validate_view(view,proposal.side)
        state=self._state;side=proposal.side;p=proposal.payload
        before=state.canonical_hash();clone=state.clone();fields={}
        try:
            self._validate_action_use(proposal)
            if proposal.card_number not in view['own_hand']:raise ValueError('Real held payment required')
            if proposal.kind=='politics':
                play_political_oc(TurnDriver(clone),side,proposal.card_number,p['targets'],self.supply)
                fields.update(meaningful=True)
            elif proposal.kind=='event':
                number=proposal.card_number;choices=p.get('choices',{})
                if number in CAMPAIGNS:
                    return Assessment(None,'Campaign requires a complete adaptive activation assessment',
                                      execution_supported=self.campaign_selector is not None)
                from .events_more import RESPONSE_ONLY_IDS
                from .events_moves import CONCENTRATION,BRANCHED,prepare_concentration
                from .events_richmond import FTR,prepare_forward_to_richmond
                if number==FTR and side=='USA':
                    from .events_richmond import forced_round_due
                    work,plan,_reason=prepare_forward_to_richmond(clone,self.graph,choices)
                    fields.update(event_legal=True,event_usefulness=int(plan is not None),meaningful=plan is not None)
                    if forced_round_due(clone):
                        # 4.26/4.62: the forced march must attack if it can; no Dispatch gate.
                        fields.update(attack_is_forced=True,meaningful=True)
                    if plan is not None:
                        fields.update(self._first_battle_forecast(work,plan))
                    return Assessment(True,'Prepared Forward to Richmond Army move',fields,True)
                if number in CONCENTRATION and (number not in BRANCHED or choices.get('branch')=='concentration'):
                    work,plan,_details=prepare_concentration(clone,self.graph,side,number,choices,self.naval(clone))
                    crossing=self.route_crossings(work,side,plan.origin,plan.steps,plan.formation())
                    if crossing is None:
                        return Assessment(None,'Confederate river crossing remains unknown',execution_supported=False)
                    if crossing is False:
                        return Assessment(False,'The concentration move cannot make its river crossing (6.24-6.26)',execution_supported=True)
                    fields.update(event_legal=True,event_usefulness=1,meaningful=True)
                    route=[plan.origin]+[x.destination for x in plan.steps if x.action=='move']
                    if len(route)>=2:
                        from .battle import prepare_land_battle
                        from .military import relocate_formation,_mark_transit
                        f=plan.formation();f['space']=route[0]
                        if route[-2]!=route[0]:relocate_formation(work,f,route[0],route[-2]);_mark_transit(work,f,route[-2])
                        ctx=self.battle_context(work,{'commander_casualty_eligible_sides':(side,)})
                        prepared=prepare_land_battle(work,f,route[-2],route[-1],ctx)
                        fields.update(requires_battle=True,favorable_pairs=prepared.forecast()['capture_pairs'],
                                      prospect_outcome='capture_and_survive')
                    return Assessment(True,'Prepared concentration transfers and the compulsory attack',fields,True)
                if number in RESPONSE_ONLY_IDS:
                    return Assessment(False,'This card has no normal-round event (response window only)',execution_supported=True)
                if number==14:
                    return Assessment(False,'Red River is played only as its compulsory Union OC',execution_supported=True)
                if number in BOARD_EVENT_IDS and not _scalar_branch(number,side,choices):
                    prepare_board_event(clone,side,number,choices,self.event_context())
                elif number in PREPARED_IDS:
                    plan=prepare_event(number,side,clone.public_view(side),tuple(clone.hands[side]),choices)
                    TurnDriver(clone)._check_card_use(side,number,'EC',CardAuthorization(event_legal=True),kind='normal')
                    changes=[e for e in plan.effects if e.get('before')!=e.get('after')]
                    if not changes and plan.pending_randomness is None:
                        # Legal, but it changes nothing now (e.g. a track at its floor).
                        fields.update(event_legal=True,event_usefulness=0,meaningful=False)
                        return Assessment(True,'Legal event with no effect now',fields,True)
                else:
                    return Assessment(None,'Actual event branch has no effect adapter',execution_supported=False)
                fields.update(event_legal=True,event_usefulness=1,meaningful=True)
            elif proposal.kind in {'military','move','naval','campaign','command','fort','army','relief','reorganization'}:
                return Assessment(None,'Complete route, public-threat and conditional prospect assessment remains required',
                                  execution_supported=None,details={'kind':proposal.kind})
            elif proposal.kind=='discard':
                TurnDriver(clone)._check_card_use(side,proposal.card_number,'DISCARD',CardAuthorization(),kind='normal')
                fields.update(meaningful=False)
            else:
                return Assessment(None,'Action category is not implemented',execution_supported=False)
            scan=self.priority_scan
            if isinstance(scan,PublicPriorityScan) and scan.action_fields:
                fields.update(deepcopy(scan.action_fields.get(proposal.id,{})))
            return Assessment(True,'Prepared deterministic rules branch; no future draw',fields,True)
        except (RulesBlocked,UnsupportedEvent) as exc:
            return Assessment(None,str(exc),execution_supported=False,
                              details=exc.to_dict() if isinstance(exc,RulesBlocked) else {})
        except (ValueError,EventError) as exc:
            return Assessment(False,str(exc),execution_supported=True)
        finally:
            if state.canonical_hash()!=before:
                raise RuntimeError('Action assessment changed the actual game state')

    def _first_battle_forecast(self,work,plan):
        """Forecast the first battle on a prepared route (no dice; a clone only)."""
        from .battle import prepare_land_battle
        from .military import relocate_formation,_sp,_mark_transit
        from src.combat import UnsupportedEncounter
        from .battle import remove_destroyed_force
        route=[plan.origin]+[x.destination for x in plan.steps if x.action=='move']
        enemy='CSA' if plan.side=='USA' else 'USA'
        probe=work
        for i in range(1,len(route)):
            if _sp(probe,route[i],enemy):
                clone=probe.clone();f=plan.formation();f['space']=route[0]
                if route[i-1]!=route[0]:relocate_formation(clone,f,route[0],route[i-1]);_mark_transit(clone,f,route[i-1])
                try:
                    prepared=prepare_land_battle(clone,f,route[i-1],route[i],self.battle_context(clone,{}))
                except UnsupportedEncounter as exc:
                    if '10:1' in str(exc) and f['infantry']+len(f.get('cavalry',()))>=10*_sp(probe,route[i],enemy):
                        # 5.72: the march overruns this stack with no CRT battle
                        # (as the move itself does) and goes on to its next one.
                        probe=probe.clone();remove_destroyed_force(probe,enemy,route[i],cause='overrun')
                        continue
                    raise
                return {'requires_battle':True,'favorable_pairs':prepared.forecast()['capture_pairs'],
                        'prospect_outcome':'capture_and_survive'}
        return {}

    def execute(self,proposal):
        from .political_action import play_political_oc
        from .board_events import play_board_event,BOARD_EVENT_IDS
        from .event_adapter import play_normal_event
        from .military import (MilitaryStep,prepare_military_move,play_prepared_military_move,
                               play_create_army,play_build_fort)
        from .naval_actions import prepare_naval_move,play_prepared_naval_move
        state=self._state;driver=TurnDriver(state);p=proposal.payload;side=proposal.side;n=proposal.card_number
        self._validate_action_use(proposal)
        if proposal.kind=='politics':return play_political_oc(driver,side,n,p['targets'],self.supply)
        if proposal.kind=='discard':return driver.play_normal(side,n,'DISCARD')
        if proposal.kind=='campaign' or (proposal.kind=='event' and n in CAMPAIGNS):
            if n not in CAMPAIGNS:raise ValueError('Selected card is not an actual Campaign event')
            if self.campaign_selector is None:
                raise RulesBlocked('Actual Campaign requires an adaptive own-public-view activation selector',subsystem='campaign_policy')
            from .campaign_live import play_campaign_land
            return play_campaign_land(driver,self.graph,side,n,self.campaign_selector,self.supply,
                crossing=self.crossing,response=self.response_policy,battle=self.battle,
                context={'loc':self.supply,'after_battle':self.response_policy.after_battle if self.response_policy else None})
        if proposal.kind=='event':
            from .events_moves import CONCENTRATION,BRANCHED,play_concentration
            from .events_richmond import FTR,play_forward_to_richmond
            choices=p.get('choices',{})
            if n==FTR and side=='USA':
                return play_forward_to_richmond(driver,self.graph,choices,self)
            if n in CONCENTRATION and (n not in BRANCHED or choices.get('branch')=='concentration'):
                return play_concentration(driver,self.graph,side,n,choices,self)
            if n in BOARD_EVENT_IDS and not _scalar_branch(n,side,choices):
                return play_board_event(driver,side,n,p.get('choices',{}),self.event_context())
            return play_normal_event(driver,side,n,p.get('choices',{}))
        if proposal.kind=='army':return play_create_army(driver,side,n,p['space'],p['army_name'],p['commander'],self.supply)
        if proposal.kind=='fort':return play_build_fort(driver,side,n,p['space'],self.supply)
        if proposal.kind=='relief':
            return play_relieve_commander(driver,side,n,p['army'],p['commander'],disposition=p.get('disposition','demote'),
                transfer_chain=tuple(p.get('transfer_chain',())),final_disposition=p.get('final_disposition','demote'),
                supply=self.supply,connected=self.connected)
        if proposal.kind=='reorganization':
            from .reorganization import play_reorganization
            return play_reorganization(driver,self.graph,side,n,p['transfers'])
        if proposal.kind in {'move','military'}:
            if p.get('leaderless'):
                from .military import prepare_event_corps_move
                steps=tuple(s if isinstance(s,MilitaryStep) else MilitaryStep(**s) for s in p['steps'])
                plan=prepare_event_corps_move(state,self.graph,side,n,p['origin'],p['infantry'],steps)
                return play_prepared_military_move(driver,self.graph,plan,self.supply,crossing=self.crossing,
                    response=self.response_policy,battle=self.battle,
                    context={'loc':self.supply,'after_battle':self.response_policy.after_battle if self.response_policy else None})
            if p.get('kind')=='DIVISION':
                from .division_live import prepare_division_move,play_prepared_division_move
                allowed={'kind','origin','infantry','steps','commander','cavalry','companions','army','second_in_command',
                         'route','edge_ids','objective_target','expected_enemy_entry','modes','drive_goal','drive_value'}
                unknown=set(p)-allowed
                if unknown:raise ValueError('Unknown Division instruction fields: '+', '.join(sorted(unknown)))
                if p.get('commander') is not None or p.get('cavalry') or p.get('companions') or p.get('army') is not None or p.get('second_in_command') is not None:
                    raise ValueError('An ordinary Division cannot carry general, cavalry or Army pieces')
                steps=tuple(s if isinstance(s,MilitaryStep) else MilitaryStep(**s) for s in p['steps'])
                if 'route' in p and tuple(p['route'])!=(p['origin'],)+tuple(s.destination for s in steps if s.action=='move'):
                    raise ValueError('Division route annotation differs from actual ordered instructions')
                if 'edge_ids' in p and tuple(p['edge_ids'])!=tuple(s.edge_id for s in steps if s.action=='move'):
                    raise ValueError('Division edge annotation differs from actual ordered instructions')
                if 'modes' in p and tuple(p['modes'])!=tuple(s.mode for s in steps if s.action=='move'):
                    raise ValueError('Division mode annotation differs from actual ordered instructions')
                plan=prepare_division_move(state,self.graph,side,n,p['origin'],p['infantry'],steps,use=proposal.use)
                return play_prepared_division_move(driver,self.graph,plan,self.supply,crossing=self.crossing,
                    response=self.response_policy,battle=self.battle,
                    context={'loc':self.supply,'after_battle':self.response_policy.after_battle if self.response_policy else None})
            #Constructor annotations describe the public comparison. Only
            #actual instructions enter the military API; the source remains
            #bound to the named general's physical location.
            allowed={'kind','commander','infantry','steps','cavalry','companions','army','second_in_command','elite'}
            unknown=set(p)-allowed-{'origin','route','edge_ids','objective_target','expected_enemy_entry','drive_goal','drive_value'}
            if unknown:raise ValueError('Unknown military instruction fields: '+', '.join(sorted(unknown)))
            values=deepcopy({k:v for k,v in p.items() if k in allowed})
            values['steps']=tuple(s if isinstance(s,MilitaryStep) else MilitaryStep(**s) for s in values['steps'])
            commander=values.get('commander')
            origin=state.generals.get(commander,{}).get('space')
            if 'origin' in p and p['origin']!=origin:
                raise ValueError('Proposed origin differs from the actual activated general location')
            if 'route' in p:
                actual_route=(origin,)+tuple(s.destination for s in values['steps'] if s.action=='move')
                if tuple(p['route'])!=actual_route:raise ValueError('Route annotation differs from the actual ordered move instructions')
            if 'edge_ids' in p and tuple(p['edge_ids'])!=tuple(s.edge_id for s in values['steps'] if s.action=='move'):
                raise ValueError('Edge annotations differ from the actual move instructions')
            plan=prepare_military_move(state,self.graph,side,n,**values)
            return play_prepared_military_move(driver,self.graph,plan,self.supply,crossing=self.crossing,
                response=self.response_policy,battle=self.battle,
                context={'loc':self.supply,'after_battle':self.response_policy.after_battle if self.response_policy else None})
        if proposal.kind=='naval':
            plan=prepare_naval_move(state,self.graph,side,n,**p,use=proposal.use)
            def naval_battle(work,formation,origin,destination,context):
                from .battle import resolve_amphibious_battle
                result=resolve_amphibious_battle(work,formation,origin,destination,self.battle_context(work,context))
                if self.response_policy is not None:self.response_policy.after_battle(work,result,context)
                return result
            return play_prepared_naval_move(driver,self.graph,plan,self.supply,response=self.response_policy,
                battle=naval_battle,context=self.battle_context(state))
        raise RulesBlocked('Chosen actual action still needs its effect adapter',subsystem='selected_action_execution',details={'kind':proposal.kind})

    def register_phases(self,driver,*,arrival_choices=None,strategic_choices=None,general_choices=None,
                        capital_choices=None,attrition_choices=None):
        from .reinforcements import register_reinforcements
        from .phases import register_phase_components
        from .state_control import register_state_control
        register_phase_components(driver,self.supply)
        register_state_control(driver,mississippi_control=lambda work:self.naval(work).mississippi_control())
        driver.register_phase('capital_relocation',lambda work:resolve_capital_relocation(work,self.supply,
            capital_choices(work.public_view('USA'),work.public_view('CSA')) if capital_choices else None))
        driver.register_phase('attrition',lambda work:resolve_attrition_with_choices(work,self.supply,
            valley_loc=self.valley_loc,**(attrition_choices(work.public_view('CSA')) if attrition_choices else {})))
        driver.register_phase('turn_end',resolve_turn_end)
        register_reinforcements(driver,self.graph,self.supply,naval_factory=lambda w,g:self.naval(w),
            choices_provider=arrival_choices,strategic_provider=strategic_choices,general_provider=general_choices)


def _scalar_branch(number,side,choices):
    """Event branches whose only effect is Strategic Will: the scalar adapter
    (events.py) plays them, not the board-event adapter. #26 and #123 for the
    Union, and #2's SW alternative."""
    return (number in {26,123} and side=='USA') or (number==2 and (choices or {}).get('branch')=='sw')
