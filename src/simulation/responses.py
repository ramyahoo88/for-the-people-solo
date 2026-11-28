"""Real response windows and bounded land interception/retreat mechanics.

The policy functions receive a public view containing only their own hand.
Mechanical adapters reserve and dispose of actual cards through TurnDriver.
Unknown route/naval facts are explicit blockers; an omitted response provider is
never equivalent to a player declining a response.

Source: GMT2024 4.25, 5.81-5.83, 6.24-6.26, 7.2, 7.6 and the actual supplied
faces #1/#7/#8/#28/#89/#102/#103/#105/#107/#112/#130. Current physical wording
remains the declared source-profile authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
import random
from collections.abc import Mapping

from .state import RulesBlocked, WorldState, SIDES
from .turns import TurnDriver, CardAuthorization, EffectReceipt, CARDS
from .graph import MapGraph, GraphNotReady


def opponent(side):
    if side not in SIDES:
        raise ValueError('Actual faction required')
    return 'CSA' if side == 'USA' else 'USA'


def public_hash(view):
    return sha256(json.dumps(view, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


@dataclass(frozen=True)
class MoveWindow:
    move_id: str
    actor: str
    window: str
    movement_mode: str
    activation_card: int
    activation_use: str
    commander: str | None = None
    spent: int = 0
    origin: str | None = None
    destination: str | None = None
    attacker_formation: dict | None = None
    defender_formation: dict | None = None
    confederate_fort: bool = False

    def validate(self):
        if not self.move_id or self.actor not in SIDES:
            raise ValueError('Response window needs the real activation and actor')
        if self.window not in {'activation', 'before_expenditure', 'entry', 'battle_start'}:
            raise ValueError('Unknown actual response window')
        if self.movement_mode not in {'land', 'naval', 'special_army_naval'}:
            raise ValueError('Unknown movement mode')
        if self.activation_card not in CARDS or self.activation_use not in {'OC', 'EC'}:
            raise ValueError('Window needs the actual resolving Strategy card')
        if type(self.spent) is not int or self.spent < 0:
            raise ValueError('Movement expenditure must be a nonnegative integer')


@dataclass(frozen=True)
class BattleResponseEffects:
    side: str
    card_number: int
    extra_drm: int = 0
    suppress_enemy_fort: bool = False
    enemy_commander_penalty: int = 0
    exclude_enemy_cavalry_ratings: bool = False
    enemy_cavalry_casualty_immune: bool = False


@dataclass(frozen=True)
class ResponseOption:
    side: str
    card_number: int
    action: str
    window_hash: str
    policy_view_hash: str
    effects: BattleResponseEffects | None = None
    remove: bool = False
    replacement: int = 0
    source_sections: tuple[str, ...] = ('4.25',)


@dataclass(frozen=True)
class ResponseNeed:
    """A public assessment made before the response, never future dice.

    A full game policy must establish these facts from actual public position.
    This typed input prevents a missing tactical assessment being mistaken for
    a deliberate pass, but it does not implement the assessment itself.
    """
    public_view_hash: str
    prevents_defeat: bool = False
    protects_capital: bool = False
    saves_army: bool = False
    protects_objective: bool = False
    cuts_army_loc: bool = False
    prevents_unfavorable_battle: bool = False
    changes_battle_result: bool = False
    source: str = ''
    implemented: bool = True

    @property
    def material(self):
        return any((self.prevents_defeat, self.protects_capital, self.saves_army,
                    self.protects_objective, self.cuts_army_loc,
                    self.prevents_unfavorable_battle, self.changes_battle_result))


@dataclass(frozen=True)
class ResponseOutcome:
    side: str
    card_number: int | None
    action: str
    cancelled: bool = False
    movement_limit: int | None = None
    battle_effects: BattleResponseEffects | None = None
    receipt: EffectReceipt | None = None
    interception_offer: InterceptionOffer | None = None


def _window_hash(window):
    window.validate()
    return public_hash(asdict(window))


def response_options(view: Mapping, side: str, window: MoveWindow) -> tuple[ResponseOption, ...]:
    """Enumerate source-implemented card windows using only own-hand input.

    Automatic-interception cards are listed separately from cancellation and
    battle cards. Their actual force/path must be certified before payment.
    """
    opponent(side)
    window.validate()
    if 'own_hand' not in view or 'opponent_card_count' not in view:
        raise ValueError('Response policy requires its normal redacted public view')
    if 'hands' in view or 'draw_pile' in view or 'dice_rng_state' in view:
        raise ValueError('Private replay state is not a response policy input')
    hand = view['own_hand']
    if side not in view.get('objectives', {}):
        raise ValueError('Response public view belongs to the other faction')
    if not isinstance(hand, list) or len(hand) != len(set(hand)):
        raise ValueError('Own hand must contain unique real Strategy identities')
    wh, vh = _window_hash(window), public_hash(view)
    other = opponent(side)
    enemy_activation = window.actor == other
    land = window.movement_mode == 'land'
    result = []
    enemy_force = window.attacker_formation if window.actor == other else window.defender_formation
    if enemy_force is not None and enemy_force.get('side') != other:
        raise ValueError('Battle response enemy formation has the wrong faction')
    if enemy_force and enemy_force.get('kind') == 'ARMY':
        actual_army = view.get('armies', {}).get(enemy_force.get('army'))
        if actual_army is None or actual_army.get('side') != other:
            raise ValueError('Battle response requires an actual opposing Army marker')
        actual_space = view.get('spaces', {}).get(actual_army.get('space'), {})
        for c in enemy_force.get('cavalry', ()):
            if c not in actual_space.get('cavalry', ()) or view.get('cavalry', {}).get(c, {}).get('side') != other:
                raise ValueError('Battle response cavalry is not actually with the opposing Army')
    fort_space = view.get('spaces', {}).get(window.destination, {})
    fort_control = fort_space.get('pc') if fort_space.get('pc') is not None else fort_space.get('home_side')
    confederate_fort = fort_space.get('fort') == 'CSA' or (fort_space.get('coastal_fort') and fort_control == 'CSA')
    if window.confederate_fort and not confederate_fort:
        raise ValueError('Claimed Confederate fort is absent from the actual public board')
    # These commander facts are already public counters. Never inspect a hand.
    general = view.get('generals', {}).get(window.commander, {})
    for number in hand:
        if number not in CARDS:
            raise ValueError('Unknown Strategy card in response hand')
        if CARDS[number]['event_side'] not in {side, 'BOTH'}:
            continue
        action = None
        effects = None
        remove, replacement = False, 0
        if enemy_activation and window.window == 'activation' and land:
            if number == 1 and side == 'USA' and window.actor == 'CSA':
                action = 'cancel_activation'
            elif number in {89, 107} and side == 'CSA' and window.actor == 'USA':
                if general.get('strategy') in {2, 3}:
                    action = 'cancel_activation'
        if enemy_activation and number == 7 and land and window.window == 'before_expenditure' and window.spent <= 1:
            action = 'limit_to_one'
        if enemy_activation and number == 112 and side == 'CSA' and window.window == 'activation':
            if window.movement_mode == 'naval' and window.activation_use == 'OC' and CARDS[window.activation_card]['ops'] == 3:
                action, remove = 'cancel_activation', True
        if enemy_activation and land and window.window == 'entry' and number in {8, 102, 103}:
            action = 'automatic_interception'
        if window.window == 'battle_start':
            if number == 28 and side == 'CSA':
                action = 'battle_modifier'
                effects = BattleResponseEffects(side, number, extra_drm=2)
            elif number == 105 and enemy_force and enemy_force.get('kind') == 'ARMY' and enemy_force.get('cavalry'):
                action = 'battle_modifier'
                effects = BattleResponseEffects(side, number, enemy_commander_penalty=2,
                    exclude_enemy_cavalry_ratings=True, enemy_cavalry_casualty_immune=True)
            elif number == 130 and side == 'USA' and confederate_fort:
                action, remove, replacement = 'battle_modifier', True, 1
                effects = BattleResponseEffects(side, number, suppress_enemy_fort=True)
        if action:
            result.append(ResponseOption(side, number, action, wh, vh, effects, remove,
                                          replacement, ('4.25', f'Strategy card {number}')))
    return tuple(result)


def choose_response(view, side, window, dispatch, need: ResponseNeed) -> ResponseOption | None:
    """Original paper priority: least costly effective legal held response.

    Eligibility and material public assessment are separate. For automatic
    interception, the caller must additionally certify the specific force/path.
    A missing assessment blocks instead of quietly declining every card.
    """
    if not isinstance(need, ResponseNeed) or not need.implemented or not need.source:
        raise RulesBlocked('Response tactical assessment is not implemented', subsystem='response_policy')
    if need.public_view_hash != public_hash(view):
        raise ValueError('Response assessment is stale or belongs to another view')
    options = response_options(view, side, window)
    if not need.material:
        return None
    descending = dispatch.get('tie_direction') == 'descending'
    # Lowest OPS and response cost have priority; actual printed title breaks
    # ties under the current Dispatch. No new Dispatch is drawn.
    def name_key(s):
        base = tuple(ord(c) for c in s.casefold()) + (0,)
        return tuple(-x for x in base) if descending else base
    return min(options, key=lambda o: (CARDS[o.card_number]['ops'],
                1 if o.remove else 0, name_key(CARDS[o.card_number]['title']), o.card_number), default=None)


def apply_response(driver: TurnDriver, side: str, option: ResponseOption, window: MoveWindow,
                   *, interception_offer: InterceptionOffer | None = None) -> ResponseOutcome:
    """Pay one actual legal response during an ongoing real Strategy play.

    It returns effects for the caller's military/battle executor. The response
    does not move a force, advance a normal round, or reveal another Dispatch.
    """
    state = driver.state
    if not isinstance(option, ResponseOption) or option.side != side:
        raise ValueError('Actual held response option required')
    if not any(x['side'] == window.actor and x['card'] == window.activation_card
               and x['use'] == window.activation_use for x in state.deck.resolving):
        raise ValueError('Response has no matching ongoing actual Strategy payment')
    actual = response_options(state.public_view(side), side, window)
    if option not in actual:
        raise ValueError('Response decision is stale, changed, or no longer legal')
    if option.action == 'automatic_interception':
        offer = interception_offer
        if not isinstance(offer, InterceptionOffer) or offer.card_number != option.card_number or offer.side != side:
            raise RulesBlocked('Automatic interception requires its actual force and one/two-space path', subsystem='automatic_interception')
        if offer.state_hash != state.canonical_hash() or offer.move_id != window.move_id or offer.destination != window.destination:
            raise ValueError('Automatic interception offer is stale or belongs to another move')
        if len(offer.route) not in {2, 3} or len(offer.edge_ids) != len(offer.route) - 1:
            raise ValueError('Automatic interception needs one or two actual connections')
    def effect(work):
        return EffectReceipt(f'response-{option.card_number}-{window.move_id}', option.source_sections,
            details={'move_id': window.move_id, 'window': window.window, 'action': option.action,
                     'effects': asdict(option.effects) if option.effects else None,
                     'movement_limit': 1 if option.action == 'limit_to_one' else None,
                     'source_face_sha256': CARDS[option.card_number]['image_sha256'],
                     'card_disposition': 'removed' if option.remove else 'discarded',
                     'printed_replacement_draws': option.replacement})
    receipt = driver.play_response(side, option.card_number, effect,
        authorization=CardAuthorization(event_legal=True, response_window_legal=True,
            remove_on_event=option.remove, printed_replacement_draws=option.replacement,
            source_sections=option.source_sections))
    return ResponseOutcome(side, option.card_number, option.action,
                           option.action == 'cancel_activation',
                           1 if option.action == 'limit_to_one' else None, option.effects, receipt,
                           interception_offer)


@dataclass
class MoveReactionState:
    move_id: str
    actor: str
    ordinary_interception_used: bool = False
    successful_interception: bool = False
    failed_prebattle_retreat: bool = False
    battles_lost: dict[str, int] = field(default_factory=dict)

    def validate(self, move_id=None, actor=None):
        if not self.move_id or self.actor not in SIDES:
            raise ValueError('Reaction ledger requires its actual enemy move')
        if move_id is not None and move_id != self.move_id:
            raise ValueError('Reaction state belongs to another Campaign activation')
        if actor is not None and actor != self.actor:
            raise ValueError('Reaction actor changed')

    def mark_lost_battle(self, force_key: str, commander_p: int):
        if not force_key or type(commander_p) is not int:
            raise ValueError('Actual defeated force/commander political rating required')
        self.battles_lost[force_key] = commander_p

    def has_automatic_retreat(self, force_key: str, highest_p_now: int) -> bool:
        previous = self.battles_lost.get(force_key)
        return previous is not None and highest_p_now <= previous

    def battle_finished(self):
        """Clear only the immediate-battle lock, retaining the used attempt.

        A successful interception forbids evasion of that immediate battle. It
        does not forbid a later7.22 retreat if the active enemy wins, continues
        moving, and encounters the defeated force again in this same move.
        """
        self.successful_interception = False
        self.failed_prebattle_retreat = False


def begin_move(move_id, actor):
    result = MoveReactionState(move_id, actor)
    result.validate()
    return result


@dataclass(frozen=True)
class InterceptionOffer:
    side: str
    origin: str
    destination: str
    route: tuple[str, ...]
    edge_ids: tuple[str, ...]
    formation: dict
    defense: int
    cavalry_modifier: int
    state_hash: str
    position_hash: str
    move_id: str
    card_number: int | None = None
    source_sections: tuple[str, ...] = ('5.81', '5.82', '5.83')


@dataclass(frozen=True)
class InterceptionResult:
    move_id: str
    side: str
    offer: InterceptionOffer
    success: bool
    die: int | None
    modified_die: int | None
    defender_drm: int
    ordinary_attempt_spent: bool
    retreat_before_battle_forbidden: bool


def _draw_die(state):
    if state.dice_rng_state is None:
        raise RulesBlocked('Seeded real die stream missing', subsystem='response_randomness')
    rng = random.Random()
    rng.setstate(state.dice_rng_state)
    die = rng.randint(1, 6)
    state.dice_rng_state = rng.getstate()
    return die


def _position_hash(state):
    """Position remains bound while a paid response changes only card zones."""
    position = state.to_dict()
    for key in ('deck', 'logs', 'dice_rng_state', 'general_rng_state', 'dispatch_state'):
        position.pop(key, None)
    return public_hash(position)


def _sp(state, side, name):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side'] == side)


def _fort(state, side, name):
    s = state.spaces[name]
    return s.fort == side or (s.coastal_fort and s.control == side)


def _crossing_allowed(state, side, origin, destination, edge, naval_oracle=None):
    bars = edge.get('blue_bar_at_endpoints', {})
    if any(type(bars.get(x)) is not bool for x in (origin, destination)):
        raise RulesBlocked('Response path endpoint blue bars are unknown', subsystem='response_crossing')
    enemy = opponent(side)
    if bars[destination] and _fort(state, enemy, destination):
        return False
    if side == 'CSA':
        for endpoint in (origin, destination):
            if not bars[endpoint]:
                continue
            # A friendly fort denies control over its OWN bar, except Dover's
            # west Tennessee side, whose distinct river bar needs exact context.
            special_dover = endpoint == 'Dover, TN'
            if _fort(state, side, endpoint) and not special_dover:
                continue
            method = getattr(naval_oracle, 'naval_control_at_bar', None)
            crossed = getattr(naval_oracle, 'crossed_bar_control', None)
            if method is None and crossed is None:
                raise RulesBlocked('Confederate response crossing needs exact bar naval control', subsystem='response_crossing')
            controlled = method(state, endpoint, edge) if method is not None else crossed(endpoint, edge)
            if controlled is None:
                raise RulesBlocked('Confederate response crossing naval control unknown', subsystem='response_crossing')
            if type(controlled) is not bool:
                raise TypeError('Bar naval control is True/False/None')
            if controlled:
                return False
    return True


def _edge_legal(state, graph, side, origin, destination, edge, naval_oracle=None):
    if not edge.get('reviewed'):
        raise RulesBlocked('Response path map record unreviewed', subsystem='response_graph')
    restrictions = edge.get('restrictions', {})
    # Northeast Alabama is explicitly unavailable to both interception/retreat.
    if restrictions:
        if any(restrictions.get(k) is False for k in ('interception', 'retreat', 'ordinary_interception', 'ordinary_retreat')):
            return False
        raise RulesBlocked('Special response connection needs a source permission', subsystem='response_special_connection')
    if edge.get('ordinary_strategy_movement') is False:
        return False
    available = any(graph.available(edge, mode, state.turn) for mode in ('road', 'rail') if mode in edge['modes'])
    return available and _crossing_allowed(state, side, origin, destination, edge, naval_oracle)


def _regular_commander(state, generals):
    regular = [g for g in generals if not state.generals[g]['cavalry']]
    if not regular:
        return None
    best = max(state.generals[g]['political'] for g in regular)
    return sorted(g for g in regular if state.generals[g]['political'] == best)[0]


def _intercept_formations(state, side, origin):
    """Whole-force legal mechanical packages, including fort/organization leaves.

    Companion ties remain explicit choices. The Army default commander cannot
    intercept. Cavalry alone is a separate exception, never an invented Corps.
    """
    s = state.spaces[origin]
    infantry = s.infantry[side]
    cavalry = tuple(c for c in s.cavalry if state.cavalry[c]['side'] == side)
    generals = tuple(g for g in s.generals if state.generals[g]['side'] == side)
    if not generals or infantry + len(cavalry) == 0:
        return ()
    result = []
    army = state.armies.get(s.army) if s.army else None
    if army and army['side'] == side:
        commander = army.get('commander')
        if commander is None:
            return ()
        max_inf = min(infantry, max(0, 15 - len(cavalry)))
        # Army moves all generals/cavalry; excess SPs stay. Optional single fort
        # infantry may stay only when a real movable SP remains.
        leaves = {infantry - max_inf}
        if _fort(state, side, origin) and infantry > 0 and max_inf + len(cavalry) > 1:
            leaves.add(max(infantry - max_inf, 1))
        for leave in sorted(leaves):
            amount = infantry - leave
            if amount + len(cavalry) == 0:
                continue
            if len(generals) > amount + len(cavalry) + 3:
                continue
            result.append({'kind': 'ARMY', 'side': side, 'commander': commander,
                'army': s.army, 'infantry': amount, 'cavalry': cavalry, 'generals': generals})
        return tuple(result)
    regular = tuple(g for g in generals if not state.generals[g]['cavalry'])
    if regular:
        highest = max(state.generals[g]['political'] for g in regular)
        commanders = [g for g in regular if state.generals[g]['political'] == highest]
        for commander in commanders:
            # With >1 other actual general, excess companions remain and need
            # the minimal real infantry support prescribed by5.34.
            companions = [()] if len(generals) == 1 else [(g,) for g in generals if g != commander]
            for companion in companions:
                moved_gens = (commander,) + companion
                moved_cav = tuple(c for c in cavalry if state.cavalry[c].get('general', c) in companion)
                left_gens = [g for g in generals if g not in moved_gens]
                left_cav = tuple(c for c in cavalry if c not in moved_cav)
                minimum_left_sp = max(0, len(left_gens) - 1)
                if left_gens and not _fort(state, side, origin):
                    minimum_left_sp = max(minimum_left_sp, 1)
                min_left_inf = max(0, minimum_left_sp - len(left_cav))
                capacity_inf = 6 - len(moved_cav)
                max_inf = min(capacity_inf, infantry - min_left_inf)
                if max_inf < 0:
                    continue
                leaves = {infantry - max_inf}
                if _fort(state, side, origin) and max_inf + len(moved_cav) > 1 and infantry:
                    leaves.add(max(infantry - max_inf, 1))
                for leave in sorted(leaves):
                    amount = infantry - leave
                    if amount + len(moved_cav) < 1:
                        continue
                    result.append({'kind': 'CORPS', 'side': side, 'commander': commander,
                        'army': None, 'infantry': amount, 'cavalry': moved_cav, 'generals': moved_gens})
    # A cavalry brigade stacked exclusively with infantry can intercept alone;
    # no other general/Army may remain in that space for the exception.
    if len(cavalry) == 1 and len(generals) == 1 and not army:
        c = cavalry[0]
        general = state.cavalry[c].get('general', c)
        result.append({'kind': 'CAVALRY', 'side': side, 'commander': general,
            'army': None, 'infantry': 0, 'cavalry': (c,), 'generals': (general,)})
    return tuple(result)


def interception_candidates(state: WorldState, graph: MapGraph, side: str, destination: str, *,
                            reaction_state: MoveReactionState, naval_oracle=None,
                            connectivity_complete: bool = False,
                            card_number: int | None = None) -> tuple[InterceptionOffer, ...]:
    """Source-grounded one-space ordinary or one/two-space card interceptions.

    Local adjacency completeness must be explicitly certified by the integrating
    map provider. An incomplete structural search cannot prove no interceptor.
    """
    opponent(side)
    reaction_state.validate(actor=opponent(side))
    if reaction_state.failed_prebattle_retreat or reaction_state.successful_interception:
        return ()
    if reaction_state.ordinary_interception_used:
        if card_number is not None:
            raise RulesBlocked('Additional same-move card interception after an ordinary attempt is not source-adjudicated', subsystem='interception_event_limit')
        return ()
    if not connectivity_complete:
        raise RulesBlocked('Interception requires certified local response connectivity', subsystem='response_graph')
    if card_number is not None:
        if card_number not in {8, 102, 103} or card_number not in state.hands[side]:
            raise ValueError('Automatic interception needs an actual eligible held card')
        if CARDS[card_number]['event_side'] not in {side, 'BOTH'}:
            raise ValueError('Wrong faction for automatic interception event')
    if destination not in state.spaces:
        raise ValueError('Actual entered map space required')
    if _sp(state, opponent(side), destination) or _fort(state, opponent(side), destination):
        return ()
    limit = 2 if card_number is not None else 1
    result = []
    # Exhaust the local one/two-edge paths. A capped path search would silently
    # omit legal card interceptions in a dense neighborhood.
    paths = []
    for origin, last_edge in graph.structural_neighbors(destination, mode='land', turn=state.turn):
        paths.append(((origin, destination), (last_edge['source_record_id'],)))
        if limit == 2:
            for outer, first_edge in graph.structural_neighbors(origin, mode='land', turn=state.turn):
                if outer != destination:
                    paths.append(((outer, origin, destination), (first_edge['source_record_id'], last_edge['source_record_id'])))
    records = {e['source_record_id']: e for e in graph.edges}
    for route, ids in paths:
        origin = route[0]
        formations = _intercept_formations(state, side, origin)
        if not formations or origin == destination:
            continue
        if any(not _edge_legal(state, graph, side, a, b, records[eid], naval_oracle)
               for a, b, eid in zip(route, route[1:], ids)):
            continue
        if len(route) == 3:
            mid = route[1]
            if state.control_of(mid) != side or _sp(state, opponent(side), mid):
                continue
        for f in formations:
            commander = state.generals[f['commander']]
            result.append(InterceptionOffer(side, origin, destination, route, ids,
                f, commander['defense'], -2 if f['cavalry'] else 0,
                state.canonical_hash(), _position_hash(state), reaction_state.move_id, card_number))
    return tuple(result)


def attempt_interception(state: WorldState, offer: InterceptionOffer, reaction_state: MoveReactionState, *,
                         automatic: bool = False, paid_response: ResponseOutcome | None = None) -> InterceptionResult:
    """Resolve only the actual roll; caller moves the complete offered force.

    The real paid automatic-interception card must already be resolving or in
    the discard zone. It does not draw a die. No part of this function chooses
    based on a future result.
    """
    reaction_state.validate(offer.move_id, opponent(offer.side))
    if automatic:
        if not isinstance(paid_response, ResponseOutcome) or paid_response.interception_offer != offer or paid_response.action != 'automatic_interception':
            raise ValueError('Automatic interception needs the exact actual paid response')
        if paid_response.receipt is None or paid_response.receipt.details.get('move_id') != offer.move_id:
            raise ValueError('Automatic interception payment belongs to another activation')
        if offer.position_hash != _position_hash(state):
            raise ValueError('Actual position changed after automatic interception selection')
        if offer.card_number not in state.deck.discard + state.deck.removed and not any(x['card'] == offer.card_number for x in state.deck.resolving):
            raise ValueError('Automatic interception card has not actually been paid')
    elif offer.state_hash != state.canonical_hash():
        raise ValueError('Interception offer is stale')
    if reaction_state.ordinary_interception_used or reaction_state.failed_prebattle_retreat or reaction_state.successful_interception:
        raise ValueError('Ordinary interception opportunity is unavailable in this move')
    if automatic != (offer.card_number is not None):
        raise ValueError('Automatic interception must have a real card offer')
    if offer.formation not in _intercept_formations(state, offer.side, offer.origin):
        raise ValueError('Interception force was altered or is no longer a whole legal package')
    commander = state.generals[offer.formation['commander']]
    if offer.defense != commander['defense'] or offer.cavalry_modifier != (-2 if offer.formation['cavalry'] else 0):
        raise ValueError('Interception ratings must come from the actual offered force')
    die = None if automatic else _draw_die(state)
    modified = None if die is None else die + offer.cavalry_modifier
    success = automatic or modified <= offer.defense
    reaction_state.ordinary_interception_used = True
    reaction_state.successful_interception = success
    return InterceptionResult(offer.move_id, offer.side, offer, success, die, modified,
                              2 if success else 0, True, success)


@dataclass(frozen=True)
class RetreatCandidate:
    destination: str
    edge_id: str | None
    mode: str = 'land'
    priority: int = 1
    chooser: str = 'USA'
    has_loc: bool = True
    naval: bool = False


@dataclass(frozen=True)
class RetreatChoices:
    side: str
    battle_space: str
    attacker_origin: str
    state_hash: str
    candidates: tuple[RetreatCandidate, ...]
    complete: bool = True
    source_sections: tuple[str, ...] = ('7.61', '7.62')

    def validate_for(self, state, side=None, battle_space=None, attacker_origin=None):
        if not self.complete:
            raise RulesBlocked('Retreat options have incomplete route/supply facts', subsystem='retreat_options')
        if self.state_hash != state.canonical_hash():
            raise ValueError('Retreat choices are stale')
        if side is not None and self.side != side or battle_space is not None and self.battle_space != battle_space or attacker_origin is not None and self.attacker_origin != attacker_origin:
            raise ValueError('Retreat choices belong to a different battle/side')
        for c in self.candidates:
            if c.destination not in state.spaces or type(c.priority) is not int or not 1 <= c.priority <= 6 or c.chooser not in SIDES:
                raise ValueError('Invalid actual retreat candidate')
            if type(c.has_loc) is not bool or type(c.naval) is not bool:
                raise ValueError('Retreat supply/mode must be explicit')
        return self

    def highest_priority(self):
        if not self.complete:
            raise RulesBlocked('Incomplete retreat enumeration', subsystem='retreat_options')
        if not self.candidates:
            return ()
        best = min(c.priority for c in self.candidates)
        return tuple(c for c in self.candidates if c.priority == best)


def _has_loc(loc, state, side, name):
    if loc is None:
        raise RulesBlocked('Retreat requires actual LOC classification', subsystem='retreat_supply')
    value = loc(state, side, name)
    status = getattr(value, 'status', value.get('status') if isinstance(value, dict) else value)
    if status in {'in_supply', 'supplied', 'yes'} or status is True:
        return True
    if status in {'out_of_supply', 'unsupplied', 'no'} or status is False:
        return False
    raise RulesBlocked('Retreat destination LOC is unknown', subsystem='retreat_supply', details={'space': name})


def resolve_retreat_choices(state, graph, side, battle_space, attacker_origin, *, loc,
                           naval_oracle=None, naval_provider=None, before_battle=False,
                           connectivity_complete=False) -> RetreatChoices:
    """Return whole-force defender destinations in official priority order.

    The provider does not move troops or perform Army consolidation. A Union
    port's naval alternatives require a separate complete7.62 provider; they
    cannot be silently omitted by a land-only enumeration.
    """
    enemy = opponent(side)
    if not connectivity_complete:
        raise RulesBlocked('Retreat needs certified local connection inventory', subsystem='response_graph')
    if battle_space not in state.spaces or attacker_origin not in state.spaces:
        raise ValueError('Actual battle and enemy entry spaces required')
    candidates = []
    for dest, edge in graph.structural_neighbors(battle_space, mode='land', turn=state.turn):
        if dest == attacker_origin or _sp(state, enemy, dest) or _fort(state, enemy, dest):
            continue
        if not _edge_legal(state, graph, side, battle_space, dest, edge, naval_oracle):
            continue
        control = state.control_of(dest)
        if before_battle and control == enemy:
            continue
        supplied = _has_loc(loc, state, side, dest)
        priority = 1 if before_battle else (1 if supplied else 3) if control == side else (2 if supplied else 4) if control is None else (5 if supplied else 6)
        chooser = side if before_battle or priority <= 4 else enemy
        candidates.append(RetreatCandidate(dest, edge['source_record_id'], 'land', priority, chooser, supplied, False))
    props = graph.nodes[battle_space].get('properties', {})
    if side == 'USA':
        if props.get('port') is None:
            raise RulesBlocked('Retreat origin port status unknown', subsystem='retreat_naval')
        if props.get('port'):
            if naval_provider is None:
                raise RulesBlocked('Union port retreat needs complete naval7.62 destinations', subsystem='retreat_naval')
            extra = naval_provider(state, side, battle_space, attacker_origin)
            if not isinstance(extra, RetreatChoices) or not extra.complete:
                raise RulesBlocked('Naval retreat provider did not certify complete choices', subsystem='retreat_naval')
            extra.validate_for(state, side, battle_space, attacker_origin)
            for c in extra.candidates:
                # A valid7.62 route is supplied/friendly/originalUnion and
                # therefore always Priority1; provider proves fort/ironclad path.
                if not c.naval or not c.has_loc or c.priority != 1 or c.chooser != side:
                    raise ValueError('Naval7.62 retreat candidate must be supplied Priority1')
            candidates.extend(extra.candidates)
    return RetreatChoices(side, battle_space, attacker_origin, state.canonical_hash(), tuple(candidates), True,
                          ('7.24', '7.62') if before_battle else ('7.61', '7.62'))


def choose_retreat(view, choices: RetreatChoices, dispatch, *, terminal_assessment=None):
    """Choose only within the highest official tier and the legal chooser.

    terminal_assessment(candidate) -> (wins_now, loses_now) is optional only
    when the caller has proved no material ending can occur. Supplying None
    means ordinary ties without a claimed endgame audit.
    """
    candidates = choices.highest_priority()
    if not candidates:
        return None
    chooser = candidates[0].chooser
    if any(c.chooser != chooser for c in candidates):
        raise ValueError('Highest retreat tier has conflicting legal choosers')
    if 'own_hand' not in view:
        raise ValueError('Chooser receives only its own public view')
    objectives = view.get('objectives', {})
    if chooser not in objectives:
        raise ValueError('Retreat decision needs the legal chooser public view')
    objective = objectives[chooser].get('target')
    descending = dispatch.get('tie_direction') == 'descending'
    def key(c):
        terminal = (False, False) if terminal_assessment is None else terminal_assessment(c)
        if not isinstance(terminal, tuple) or len(terminal) != 2 or any(type(x) is not bool for x in terminal):
            raise ValueError('Actual ending assessment must give two booleans')
        name = tuple(ord(x) for x in c.destination.casefold()) + (0,)
        if descending:
            name = tuple(-x for x in name)
        return (not terminal[0], terminal[1], not c.has_loc, c.destination != objective, name, c.edge_id or '')
    return min(candidates, key=key)


@dataclass(frozen=True)
class PrebattleRetreatResult:
    success: bool
    automatic: bool
    die: int | None
    modified_die: int | None
    destination: RetreatCandidate | None
    battle_required: bool


def attempt_prebattle_retreat(state, formation, choices: RetreatChoices,
                             chosen: RetreatCandidate | None, reaction_state: MoveReactionState, *,
                             force_key: str | None = None) -> PrebattleRetreatResult:
    """Resolve7.21-7.24. Caller displaces the whole force if successful."""
    side = formation['side']
    reaction_state.validate(actor=opponent(side))
    choices.validate_for(state, side)
    if reaction_state.successful_interception or reaction_state.failed_prebattle_retreat:
        raise ValueError('Interception success/failed evasion already caused immediate battle')
    if chosen is None:
        if choices.candidates:
            raise ValueError('Declining an available retreat is a policy choice, not a roll request')
        return PrebattleRetreatResult(False, False, None, None, None, True)
    if chosen not in choices.candidates or state.control_of(chosen.destination) not in {side, None}:
        raise ValueError('Before-battle retreat needs a legal friendly/neutral destination')
    cavalry = tuple(formation.get('cavalry', ()))
    generals = tuple(formation.get('generals', ()))
    commander = formation.get('commander')
    infantry = formation.get('infantry', 0)
    lone_cavalry = formation['kind'] == 'CAVALRY' and len(cavalry) == 1 and infantry == 0 and len(generals) == 1
    highest = max((state.generals[g].get('political') or 0 for g in generals), default=0)
    was_defeated = force_key is not None and formation['kind'] in {'ARMY', 'CORPS'} and reaction_state.has_automatic_retreat(force_key, highest)
    automatic = lone_cavalry or was_defeated
    if not automatic and formation['kind'] not in {'ARMY', 'CORPS', 'CAVALRY'}:
        return PrebattleRetreatResult(False, False, None, None, chosen, True)
    if not automatic and commander is None:
        # Army default general has defense0 and still has discretionary right.
        defense = 0
    else:
        defense = state.generals[commander]['defense'] if commander is not None else 0
    die = None if automatic else _draw_die(state)
    modified = None if die is None else die - (2 if cavalry else 0)
    success = automatic or modified <= defense
    if not success:
        reaction_state.failed_prebattle_retreat = True
    return PrebattleRetreatResult(success, automatic, die, modified, chosen, not success)
