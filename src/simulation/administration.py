"""Paid command relief and real capital/end-turn administration (GMT2024).

These functions consume the existing rules, cards and tracks. They do not
generate bot decisions. Transfer chains and independent-general moves remain
explicit dependencies of later action planning.
"""
from __future__ import annotations

from copy import deepcopy

from .state import RulesBlocked, WorldState, SIDES
from .turns import CardAuthorization, EffectReceipt, TurnDriver
from .phases import _sw, _query_loc
from .supply import BR_PORTS
from .victory import score_1861, campaign_checkpoint, campaign_final

UNION_REPLACEMENTS = frozenset({
    'Harrisburg', 'Trenton', 'Dover, DE', 'Annapolis', 'Columbus, OH',
    'Indianapolis', 'Springfield, IL', 'Philadelphia',
})


def _large_defeat_on_last_own_round(state, side, army):
    """A battle record must prove5.61's exact own-last-normal-round discount.

    A defeat while defending on the opponent's round does not satisfy this
    condition. Historic fixtures without round/Army provenance cannot earn it.
    """
    if state.normal_round[side]>0:
        last=(state.turn,state.normal_round[side])
    else:
        #The normal per-turn counter resets at deal.5.61 explicitly retains
        #the last own round even when it belongs to the previous game turn.
        previous=next((r for r in reversed(state.logs)
                       if r.get('kind')=='normal' and r.get('side')==side),None)
        last=(previous.get('turn'),previous.get('normal_round')) if previous else None
    for row in reversed(state.logs):
        if row.get('kind') != 'battle':
            continue
        armies = row.get('armies', {})
        army_in_battle = armies.get(side) if isinstance(armies, dict) else None
        if (row.get('size')=='large' and row.get('winner')!=side and army_in_battle==army
                and row.get('attacker_side',row.get('current_side'))==side):
            if last is None:
                raise RulesBlocked('Previous-turn relief discount needs the actual last own normal-round record',subsystem='command_round_history')
            token=(row.get('turn',state.turn),row.get('owning_normal_round',{}).get(side))
            if token==last:return True
    return False


def play_relieve_commander(driver: TurnDriver, side: str, card_number: int,
                           army_name: str, new_commander: str, *, disposition='demote',
                           transfer_chain=(), final_disposition='demote', supply=None, connected=None):
    """5.61-5.64: one real OC, actual political and promotion SW penalties.

    5.62 transfer: the relieved commander is placed at once in command of a
    second Army (both Armies in supply, with a LOC between them), whose own
    commander is relieved in turn and pays again. ``transfer_chain`` names the
    Armies in order; the last relieved commander is demoted or removed
    (``final_disposition``). ``supply(work, side, space)`` and
    ``connected(work, side, a, b)`` are the live LOC services.
    """
    state = driver.state
    if disposition not in {'demote', 'remove', 'transfer'}:
        raise ValueError('Relief requires a real demotion, removal or transfer choice')
    chain = tuple(transfer_chain or ())
    if disposition == 'transfer':
        if not chain:
            raise ValueError('A 5.62 transfer names the second Army')
        if final_disposition not in {'demote', 'remove'}:
            raise ValueError('The last relieved commander is demoted or removed')
        if supply is None or connected is None:
            raise RulesBlocked('Transfer relief needs the live supply and LOC services', subsystem='command_transfer')
    elif chain:
        raise ValueError('Only a transfer names further Armies')
    if side not in SIDES or army_name not in state.armies or state.armies[army_name]['side'] != side:
        raise ValueError('Actual friendly Army required')
    armies = (army_name,) + chain
    if len(set(armies)) != len(armies) or any(a not in state.armies or state.armies[a]['side'] != side
                                              or state.armies[a].get('commander') is None for a in armies):
        raise ValueError('Each Army in a transfer chain is a distinct friendly Army with a regular commander')
    army = state.armies[army_name]
    old = army.get('commander')
    if old is None:
        raise ValueError('Replacing a default commander follows10.62, not relief5.61')
    space = state.spaces[army['space']]
    if new_commander == old or new_commander not in space.generals:
        raise ValueError('Relief needs another present regular general')
    incoming = state.generals[new_commander]
    if incoming['side'] != side or incoming['cavalry'] or incoming['status'] != 'map':
        raise ValueError('Only a revealed friendly regular general may command')
    if chain:
        for a, b in zip(armies, armies[1:]):
            sa, sb = state.armies[a]['space'], state.armies[b]['space']
            for name in (sa, sb):
                if getattr(supply(state, side, name), 'status', None) != 'supplied':
                    raise ValueError('5.62: both Armies must be in supply')
            if getattr(connected(state, side, sa, sb), 'status', None) != 'supplied':
                raise ValueError('5.62: no LOC between the two Armies')

    def relief_cost(work, name, relieved):
        cost = work.generals[relieved]['political']
        discount = _large_defeat_on_last_own_round(work, side, name)
        return ((cost + 1) // 2 if discount else cost), discount

    def bypassed_in(work, location, leaving, promoted):
        return tuple(sorted(g for g in location.generals if g not in {leaving, promoted}
                            and not work.generals[g]['cavalry'] and work.generals[g]['side'] == side
                            and work.generals[g]['political'] > work.generals[promoted]['political']))

    def effect(work):
        transactions, steps = [], []
        promoted = new_commander
        for index, name in enumerate(armies):
            a = work.armies[name]
            location = work.spaces[a['space']]
            relieved = a['commander']
            cost, discount = relief_cost(work, name, relieved)
            if index:
                # 5.62: the previous relieved commander is placed in this Army.
                work.generals[promoted].update(space=a['space'], status='map')
                location.generals.append(promoted)
            bypassed = bypassed_in(work, location, relieved, promoted)
            a['commander'] = promoted
            # 5.65's protected highest non-commanding general must be determined
            # from the new roster. An old designation may now be the commander.
            a.pop('second_in_command', None)
            location.generals.remove(relieved)
            _sw(work, side, -cost, 'relieve ' + relieved, transactions)
            if bypassed:
                _sw(work, side, -2 * len(bypassed), 'promote over ' + ', '.join(bypassed), transactions)
            a['subordinates'] = [g for g in location.generals if g != promoted and not work.generals[g]['cavalry']]
            steps.append({'army': name, 'relieved': relieved, 'new_commander': promoted,
                          'large_defeat_discount': discount, 'bypassed_generals': bypassed})
            work.generals[relieved].update(space=None)
            promoted = relieved
        last = final_disposition if chain else disposition
        work.generals[promoted].update(status='returning' if last == 'demote' else 'removed')
        if last == 'demote':
            work.generals[promoted].update(return_turn=work.turn + 1, arrival_turn=work.turn + 1)
        _instant_sw_checkpoint(work)
        return EffectReceipt('relieve-' + army_name, ('5.61', '5.62', '5.63', '5.64', '12.4', '12.10'), details={
            'army': army_name, 'old_commander': old, 'new_commander': new_commander,
            'disposition': disposition, 'final_disposition': last, 'chain': steps,
            'large_defeat_discount': steps[0]['large_defeat_discount'],
            'bypassed_generals': steps[0]['bypassed_generals'], 'sw_transactions': transactions})
    return driver.play_normal(side, card_number, 'OC', effect,
                              authorization=CardAuthorization(minimum_ops=1, source_sections=('5.61',)))


def _instant_sw_checkpoint(state):
    if state.scenario == 'campaign' and state.sw['CSA']['value'] <= 0:
        state.game_over = True
        state.result = {'winner':'USA','rule':'17.21','checkpoint':'after_effect' if state.phase=='strategy' else state.phase,
                        'reason':'Confederate SW at or below zero after the actual effect'}


def force_capital_flight(state: WorldState, side: str, *, captured_space: str):
    """Apply11.22/12.6 only after actual entry/capture has been adjudicated.

    The military caller resolves any battle before invoking this effect. This
    small shared consequence cannot itself certify who won or reached a space.
    """
    if side not in SIDES or captured_space not in state.spaces:
        raise ValueError('Actual side and captured physical space required')
    if state.capitals[side] != captured_space:
        raise ValueError('No such national capital is present to capture')
    enemy = 'CSA' if side == 'USA' else 'USA'
    target = state.spaces[captured_space]
    enemy_sp = target.infantry[enemy] + sum(state.cavalry[c]['sp'] for c in target.cavalry if state.cavalry[c]['side'] == enemy)
    friendly_sp = target.infantry[side] + sum(state.cavalry[c]['sp'] for c in target.cavalry if state.cavalry[c]['side'] == side)
    if enemy_sp <= 0 or friendly_sp:
        raise ValueError('Capital flight requires an actual occupying enemy force after battle')
    state.capitals[side] = None
    transactions=[]
    _sw(state, side, -30 if side == 'USA' else -15, 'government in flight '+captured_space, transactions)
    state.logs.append({'kind':'capital_flight', 'side':side, 'space':captured_space,
                       'turn':state.turn, 'sw_transactions':transactions})
    _instant_sw_checkpoint(state)
    return transactions


def legal_capital_sites(state: WorldState, side: str, loc):
    """Return certified11.23 choices and a list of unresolved LOC choices."""
    if side not in SIDES:
        raise ValueError('Actual faction required')
    legal=[]; unknown=[]; checks=[]
    for name, space in sorted(state.spaces.items()):
        if space.home_side != side or space.control != side:
            continue
        enemy='CSA' if side=='USA' else 'USA'
        if space.infantry[enemy] or any(state.cavalry[c]['side']==enemy for c in space.cavalry):
            continue
        status=_query_loc(loc,state,side,name,checks)
        if status is True: legal.append(name)
        elif status is None: unknown.append(name)
    return tuple(legal), tuple(unknown), checks


def resolve_capital_relocation(state: WorldState, loc, choices=None):
    """Actual3.41/11.23 replacement, never a voluntary Strategy relocation."""
    if state.phase != 'capital_relocation' or state.game_over:
        raise ValueError('National capitals are replaced only in the actual3.41 segment')
    choices=choices or {}
    work=state.clone(); transactions=[]; placements=[]; all_checks=[]
    for side in SIDES:
        current=work.capitals[side]
        if current is not None:
            enemy='CSA' if side=='USA' else 'USA'; space=work.spaces[current]
            if space.control!=side or space.infantry[enemy] or any(work.cavalry[c]['side']==enemy for c in space.cavalry):
                raise RulesBlocked('Capital capture must have paid actual flight penalties at entry',subsystem='capital_flight')
            if side in choices:
                raise ValueError('A present capital cannot relocate voluntarily')
            continue
        legal,unknown,checks=legal_capital_sites(work,side,loc); all_checks.extend(checks)
        target=choices.get(side)
        if target is None:
            raise RulesBlocked('Capital replacement needs its actual legal site choice',subsystem='capital_relocation',details={
                'side':side,'legal_sites':legal,'unknown_loc_sites':unknown})
        if target not in legal:
            if target in unknown:raise RulesBlocked('Chosen replacement site LOC is unresolved',subsystem='supply',details={'space':target})
            raise ValueError('National capital replacement site violates11.23')
        space=work.spaces[target]
        if side=='USA': penalty=target not in UNION_REPLACEMENTS
        else:
            if space.resource_value is None:
                raise RulesBlocked('Capital replacement needs actual printed resource identity',subsystem='component_metadata')
            penalty=space.resource_value==0 and target not in BR_PORTS
        work.capitals[side]=target
        if penalty:_sw(work,side,-10,'non-designated capital replacement '+target,transactions)
        placements.append({'side':side,'space':target,'extra_sw_penalty':10 if penalty else 0})
        _instant_sw_checkpoint(work)
        if work.game_over:break
    work.validate(); state.replace_with(work)
    return EffectReceipt('national-capital-replacement',('3.41','11.23','12.4','12.6'),details={
        'placements':placements,'sw_transactions':transactions,'supply_checks':all_checks})


BORDER_STATES=('Missouri','Kentucky','West Virginia')


def campaign_final_counts(state: WorldState) -> dict:
    """17.3 inputs from the adjudicated12.1 state record (Spring 1865 only).

    Controlled: Confederate and Border States under Union control. Cancelled:
    each original Union state, and each Border State that first converted to
    Union control, holding three or more Confederate PC markers.
    """
    controlled=sum(1 for v in state.state_control.values() if v=='USA')
    union_states=sorted({sp.state for sp in state.spaces.values() if sp.home_side=='USA'})
    union_states+=[b for b in BORDER_STATES if state.border_first_control.get(b)=='USA']
    cancelled=0
    for name in union_states:
        pcs=sum(1 for sp in state.spaces.values() if sp.state==name and sp.pc=='CSA')
        cancelled+=pcs>=3
    return {'controlled_states':controlled,'cancelled_states':cancelled}


def resolve_turn_end(state: WorldState):
    """Adjudicate the reached3.6 checkpoint from the actual stored board."""
    if state.phase!='turn_end' or state.game_over:
        raise ValueError('Scoring requires the actual completed-turn checkpoint')
    work=state.clone()
    if work.scenario=='1861':
        if work.turn!=3:
            return EffectReceipt('1861-turn-continues',('3.6','13.2'),details={'turn':work.turn})
        score=score_1861(work.state_control,work.sw['USA']['value'],work.sw['CSA']['value'])
        work.game_over=True
        work.result={'winner':score.winner or 'DRAW','rule':'13.2','checkpoint':'turn_end','reason':score.reason}
    else:
        score=campaign_checkpoint(work.sw['USA']['value'],work.sw['CSA']['value'],turn=work.turn,checkpoint='turn_end')
        if score.winner is not None:
            work.game_over=True
            work.result={'winner':score.winner,'rule':score.source,'checkpoint':'turn_end','reason':score.reason}
        elif work.turn==13:
            final=campaign_final(**campaign_final_counts(work),
                                 union_sw=work.sw['USA']['value'],confederate_sw=work.sw['CSA']['value'])
            work.game_over=True
            work.result={'winner':final.winner,'rule':final.source,'checkpoint':'turn_end','reason':final.reason,
                         'counts':campaign_final_counts(work)}
    work.validate(); state.replace_with(work)
    return EffectReceipt('end-of-turn-scoring',('3.6','13.2' if state.scenario=='1861' else '17.21'),details={
        'turn':state.turn,'terminal':state.game_over,'result':deepcopy(state.result)})
