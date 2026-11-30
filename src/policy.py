"""Deterministic Dispatch ranking of externally validated candidate actions.

This is a decision-policy research harness, NOT a full For the People engine.
Routes, full event conditions, phase timing and candidate effects must be
validated by a rules-aware operator. The contract checks only the explicit
subsets documented below. No opponent hand or future deck order is an input.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import json
import random
from typing import Iterable

ROOT=Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class PublicContext:
    side: str
    own_hand: tuple[int,...]
    mandatory_event_ids: tuple[int,...]=()
    special_event_eligible: tuple[int,...]=()
    strategy_round: int=1
    cards_left: int=7
    opponent_cards_left: int=7 # public hand COUNT, never identities
    objective: str|None=None
    objective_plays_remaining: int=0
    critical_response_ids: tuple[int,...]=() # own actual held, public material threat; recompute each round


@dataclass(frozen=True)
class Candidate:
    id: str
    purpose: str
    card_number: int
    use: str                 # OC, EC, or DISCARD
    target: str
    theatre: str='EAST'
    legal: bool=False        # external rules judgement, never inferred here
    minimum_ops: int=1
    tier: int=6
    # Priority: mandatory=0, certified immediate win=1, prevent defeat=2,
    # save Army/essential connection=3, expiring gain=4, ordinary=5.
    urgency: int=5
    plays_to_benefit: int=1
    known_sw_benefit: int=0
    infantry_exposed: int=0
    meaningful: bool=True
    # For a combat objective use probability of the REQUIRED outcome,
    # not necessarily the probability of being the formal CRT winner.
    favorable_pairs: int|None=None
    prospect_outcome: str|None=None # capture_and_survive, battle_win_and_survive, verified_objective
    requires_battle: bool=False
    attack_is_forced: bool=False
    leaves_immediate_defeat: bool=False
    future_victory_certain: bool=False
    event_legal: bool=False  # external full printed-event and timing check
    event_usefulness: int=0  # 0 none, 1 useful, 2 important
    preserve_for_objective: bool=False
    # Campaign fields represent moves and components, not extra Strategy plays.
    campaign_moves: tuple[tuple[str,...],...]=()
    naval_activations: int=0
    special_army_naval: bool=False
    ops_wasted: int=0
    payment_group: str|None=None # caller-certified identical actual action; only card payment differs
    # A doctrine-specific prospect gate (Design Specification 5, ATTACK); None
    # uses the Dispatch's own gate.
    attack_gate: int|None=None
    # Spaces whose control this play changes now (political placements, Army
    # conversions). Among otherwise equal plays the bot prefers more.
    pc_changes: int=0


def load_cards():
    return {c['number']:c for c in json.loads((ROOT/'data/module_cards.json').read_text())}


def load_dispatches():
    return json.loads((ROOT/'data/dispatch_decks.json').read_text())['cards']


def validate_context(context:PublicContext):
    if context.side not in {'USA','CSA'}:
        raise ValueError('Side must be USA or CSA')
    if len(set(context.own_hand))!=len(context.own_hand):
        raise ValueError('A real Strategy card cannot occur twice in the hand')
    if not set(context.mandatory_event_ids)<=set(context.own_hand):
        raise ValueError('Mandatory held events must be actual cards in own hand')
    if context.cards_left!=len(context.own_hand):
        raise ValueError('Cards-left counter must match actual own hand')
    if not set(context.critical_response_ids)<=set(context.own_hand):
        raise ValueError('A protected response must be in the actual own hand')
    if context.critical_response_ids:
        events={c['number']:c for c in json.loads((ROOT/'data/event_policy.json').read_text())['cards']}
        for number in context.critical_response_ids:
            event=events.get(number)
            if event is None or context.side not in event['eligible_sides']:
                raise ValueError('Protected response must belong to this faction')
            if not any(t in event['window'] for t in ['enemy','battle']):
                raise ValueError('Ordinary normal-round event is not a response')
            if event['window']=='normal_union_or_battle_start_csa' and context.side!='CSA':
                raise ValueError('This card has a battle response only for the Confederacy')


def effective_mandatory(context:PublicContext):
    # EP first opportunity precedes a discretionary or late-hand FI event.
    if 81 in context.own_hand and (81 in context.mandatory_event_ids or 81 in context.special_event_eligible):
        return (81,)
    late_fi=context.cards_left==1 or (context.cards_left==2 and 81 in context.own_hand)
    if 82 in context.own_hand and 82 in context.special_event_eligible and late_fi:
        return (82,)
    return context.mandatory_event_ids


def campaign_error(c:Candidate,card:dict)->str|None:
    if not c.campaign_moves:
        return 'Campaign purpose has no planned legal activation' if c.purpose=='CAMPAIGN' else None
    if c.use!='EC' or c.purpose!='CAMPAIGN':
        return 'Campaign moves require a real Campaign EC'
    # From the 130-card manifest: Major #83/#84; Minor #85-88/#99/#121.
    # Recognize the actual event title rather than guessing from OPS.
    title=card['title'].lower()
    if 'major campaign' in title:
        maximum=3
    elif 'minor campaign' in title:
        maximum=2
    else:
        return 'Held Strategy card is not a Campaign event'
    if any(not move or any(not isinstance(piece,str) or not piece for piece in move) for move in c.campaign_moves):
        return 'Every represented Campaign activation needs named real components'
    components=[piece for move in c.campaign_moves for piece in move]
    if len(components)!=len(set(components)):
        return 'A component is activated twice by one Campaign'
    if len(c.campaign_moves)>maximum:
        return 'Too many Campaign activations'
    if c.naval_activations<0 or c.naval_activations>1 or c.naval_activations>len(c.campaign_moves):
        return 'A Campaign permits at most one naval move'
    if c.special_army_naval and (len(c.campaign_moves)!=1 or c.naval_activations!=1):
        return 'A special Army naval move consumes every Campaign activation'
    return None


def rejection_reason(c:Candidate,context:PublicContext,dispatch:dict,cards:dict,*,allow_exposed=False)->str|None:
    """Check the documented hand/action subset; not a general legality oracle."""
    card=cards.get(c.card_number)
    mandatory=effective_mandatory(context)
    compulsory=(c.use=='EC' and c.card_number in mandatory) or c.attack_is_forced
    if not c.legal:
        return 'Candidate was not externally verified legal'
    if card is None or c.card_number not in context.own_hand:
        return 'Strategy card is not in the actual bot hand'
    if c.use not in {'OC','EC','DISCARD'}:
        return 'Unknown real-card use'
    if c.use=='OC' and card['ops']<c.minimum_ops:
        return 'Insufficient OPS for this action'
    if c.use=='EC':
        if card['event_side'] not in {context.side,'Both','BOTH','USA/CSA','Both sides'}:
            return 'Wrong faction for this event'
        if not c.event_legal:
            return 'Event conditions and window have not been validated'
        if c.card_number in {81,82} and c.card_number not in context.special_event_eligible and c.card_number not in mandatory:
            return 'Special event has not qualified'
    if c.card_number==14 and context.side=='USA' and c.use!='OC':
        return 'Union must use Red River as OC with its printed consequences'
    if c.use=='DISCARD' and (c.card_number in {81,82} or (context.side=='USA' and c.card_number==14)):
        return 'Official restrictions forbid voluntary discard'
    if c.card_number==81:
        if 81 in mandatory and c.use!='EC':
            return 'Emancipation must be played as mandatory event'
        if c.use=='OC' and context.cards_left!=1:
            return 'Unfulfilled Emancipation OC is last-card only'
    if c.card_number==82 and c.use=='OC':
        last_or_ep_penultimate=context.cards_left==1 or (context.cards_left==2 and 81 in context.own_hand)
        if not last_or_ep_penultimate:
            return 'Foreign Intervention OC requires its official late-hand window'
        if 82 in context.special_event_eligible or 82 in mandatory:
            return 'Eligible Foreign Intervention cannot be spent as OC'
    if mandatory and not (c.use=='EC' and c.card_number in mandatory):
        return 'A mandatory held event must be resolved first'
    if c.urgency==0 and c.card_number not in mandatory:
        return 'Candidate has no verified mandatory-play authority'
    if c.urgency==1 and not c.future_victory_certain:
        return 'Die-dependent or uncertain victory is not a certified immediate win'
    if c.leaves_immediate_defeat and c.urgency!=1 and not compulsory and not allow_exposed:
        return 'Voluntary action leaves an immediate defeat exposed'
    if (c.purpose=='ATTACK' or c.requires_battle) and c.favorable_pairs is None and not compulsory:
        return 'Voluntary attack lacks a verified outcome prospect'
    if c.favorable_pairs is not None:
        if not 0<=c.favorable_pairs<=36:
            return 'Battle prospect must count 0..36 die pairs'
        if not compulsory and c.prospect_outcome not in {'capture_and_survive','battle_win_and_survive','verified_objective'}:
            return 'Prospect must identify the required objective and survival outcome'
        # A genuine immediate-defeat emergency must take its best legal chance,
        # even below an ordinary voluntary attack gate.
        required=0 if c.urgency==2 else (c.attack_gate if c.attack_gate is not None else dispatch['normal_attack_wins_required'])
        if not compulsory and c.favorable_pairs<required:
            return 'Attack does not meet this Dispatch prospect threshold'
        if c.urgency==1 and c.favorable_pairs!=36:
            return 'Certified immediate victory contradicts uncertain objective prospect'
    if not c.meaningful and c.use!='DISCARD' and not compulsory:
        return 'No useful effect or objective progress identified'
    return campaign_error(c,card)


def _name_key(name:str,descending:bool):
    # Include a terminator so prefix names reverse in true lexicographic order.
    key=tuple(ord(x) for x in name.casefold())+(0,)
    return tuple(-x for x in key) if descending else key


def _effective_urgency(c,context):
    return 5 if c.urgency==4 and (context.cards_left>2 or context.opponent_cards_left>1) else c.urgency


def rank_key(c:Candidate,context:PublicContext,dispatch:dict,cards:dict):
    priority={x:n for n,x in enumerate(dispatch['purposes'])}
    tier_order={x:n for n,x in enumerate(dispatch['theatres'])}
    card=cards[c.card_number]
    own_event=card['event_side'] in {context.side,'Both','BOTH','USA/CSA','Both sides'}
    # Enemy events are expendable for OC; then presently useless own events.
    retention=3 if c.preserve_for_objective else (2 if own_event and c.event_usefulness else 1 if own_event else 0)
    # A gain which can readily be reversed is ordinary, not an expiring-phase
    # override just because reactions reduced the bot's own hand.
    urgency=_effective_urgency(c,context)
    purpose_rank=priority.get(c.purpose,len(priority))
    if c.use=='DISCARD':purpose_rank=len(priority)+1
    if urgency<5:purpose_rank=0
    objective_rank=0 if context.objective and context.objective_plays_remaining>0 and c.target==context.objective else 1
    descending=dispatch['tie_direction']=='descending'
    emergency_prospect=-(c.favorable_pairs if c.favorable_pairs is not None else 36) if urgency==2 else 0
    # A voluntary discard cannot advance an objective. It remains a fallback
    # even if an external candidate assigns it that objective's target name.
    return (int(c.use=='DISCARD'),urgency,emergency_prospect,objective_rank if urgency==5 else 0,purpose_rank,c.tier,tier_order.get(c.theatre,3),
            c.plays_to_benefit,-c.known_sw_benefit,-c.pc_changes,c.infantry_exposed,
            _name_key(c.target,descending),card['ops'] if c.use=='OC' else 0,retention,
            -c.card_number if descending else c.card_number,c.id)


def choose(context:PublicContext,dispatch:dict,candidates:Iterable[Candidate],cards:dict|None=None):
    validate_context(context)
    if dispatch['side']!=context.side:
        raise ValueError('Dispatch belongs to the other faction')
    cards=load_cards() if cards is None else cards
    candidates=list(candidates)
    valid=[]; rejected={}
    for c in candidates:
        reason=rejection_reason(c,context,dispatch,cards)
        if reason is None:valid.append(c)
        else:rejected[c.id]=reason
    unavoidable=False
    if not valid:
        # A hopeless position does not permit an invented pass. Relax only the
        # policy safety preference, preserving hand, event and legality checks.
        for c in candidates:
            reason=rejection_reason(c,context,dispatch,cards,allow_exposed=True)
            if reason is None:
                valid.append(c);rejected.pop(c.id,None);unavoidable=True
    # Save a material response only when an externally certified SAME action
    # still has a legal unprotected payment. Never drop the action itself,
    # infer equivalence across different forces, or restrict use as its EC.
    spare_groups={c.payment_group for c in valid if c.payment_group and c.use=='OC'
                  and c.card_number not in context.critical_response_ids}
    deferred=[c.id for c in valid if c.use=='OC' and c.payment_group in spare_groups
              and c.card_number in context.critical_response_ids and _effective_urgency(c,context)==5]
    valid=[c for c in valid if c.id not in deferred]
    valid.sort(key=lambda c:rank_key(c,context,dispatch,cards))
    return (valid[0] if valid else None), {'accepted':[c.id for c in valid],'rejected':rejected,
        'unavoidable_exposure_fallback':unavoidable,
        'deferred_for_critical_response':deferred,
        'scope':'Ranking externally checked legal candidates; not full game simulation'}


@dataclass
class DispatchDeck:
    side:str
    seed:int
    draw_pile:list[str]=field(default_factory=list)
    discard:list[str]=field(default_factory=list)
    current:str|None=None
    reshuffles:int=0

    def __post_init__(self):
        self._rng=random.Random(self.seed)
        if not self.draw_pile:
            self.draw_pile=[c['id'] for c in load_dispatches() if c['side']==self.side]
            if len(self.draw_pile)!=24:raise ValueError('A faction must have 24 Dispatch cards')
            self._rng.shuffle(self.draw_pile)

    def reveal(self):
        if self.current:self.discard.append(self.current)
        if not self.draw_pile:
            self.draw_pile=self.discard[:];self.discard=[]
            self._rng.shuffle(self.draw_pile);self.reshuffles+=1
        self.current=self.draw_pile.pop()
        return self.current

    def snapshot(self):
        return {'side':self.side,'seed':self.seed,'draw_pile':self.draw_pile[:],
                'discard':self.discard[:],'current':self.current,'reshuffles':self.reshuffles,
                'rng_state':self._rng.getstate()}

    @classmethod
    def restore(cls,raw):
        def tuples(x):return tuple(tuples(v) for v in x) if isinstance(x,(list,tuple)) else x
        obj=cls(raw['side'],raw['seed'])
        obj.draw_pile=raw['draw_pile'][:]
        obj.discard=raw['discard'][:]
        obj.current=raw['current']
        obj.reshuffles=raw['reshuffles']
        obj._rng.setstate(tuples(raw['rng_state']))
        return obj
