"""Narrow ordinary phase arithmetic for GMT For the People (2024).

References: normal attrition/forage 9.1-9.2 (p35); ordinary SW direction
and change-of-fortune 12.4, resource destruction12.2, Army removal12.7
and large-battle outcome12.3 (p40).

Not a game/phase engine. Caller supplies legal SP counts, supply and explicit
exemptions, and already-required SW transactions in their legal order. No map,
LOC, unit identity, state control, scenario adjustments, special card overrides,
reinforcement, victory detection or clamping is inferred. In particular, this
module does not resolve the8.3 lone-cavalry/coastal-fort forage wording question.
It returns intermediate SW states without treating a temporary value as a game
ending; use the actual17.21 checkpoint outside this module.
"""
from dataclasses import dataclass
from typing import Iterable


def _natural(value,name):
    if isinstance(value,bool) or not isinstance(value,int) or value<0:
        raise ValueError(name+' must be a nonnegative integer')


def _attrition_loss(sp):
    return 0 if sp<=2 else 1 if sp<=6 else 2


@dataclass(frozen=True)
class Attrition:
    initial_sp:int
    normal_loss:int
    after_normal:int
    forage_loss:int
    final_sp:int


def compute_attrition(initial_sp:int, in_supply:bool, *, normal_exempt:bool=False,
                      forage_exempt:bool=False)->Attrition:
    """Apply9.1, then9.2 using the NEW force size. Exemptions are explicit.

    The default performs ordinary attrition and, if OOS, ordinary forage. It
    does not conclude that any cavalry/coastal-fort force owes that forage.
    ``normal_exempt`` and ``forage_exempt`` must come from the selected actual
    rules/card profile. A fort's nominal zero SP is not a movable infantry SP.
    """
    _natural(initial_sp,'initial_sp')
    for n,v in [('in_supply',in_supply),('normal_exempt',normal_exempt),('forage_exempt',forage_exempt)]:
        if not isinstance(v,bool):raise ValueError(n+' must be boolean')
    loss=0 if normal_exempt else _attrition_loss(initial_sp)
    after=initial_sp-loss
    forage=0 if in_supply or forage_exempt else _attrition_loss(after)
    return Attrition(initial_sp,loss,after,forage,after-forage)


@dataclass(frozen=True)
class StrategicWill:
    value:int
    direction:str

    def __post_init__(self):
        if isinstance(self.value,bool) or not isinstance(self.value,int):
            raise ValueError('SW value must be an integer')
        if self.direction not in {'+','-'}:raise ValueError('SW direction must be + or -')


def apply_gain(state:StrategicWill, amount:int)->StrategicWill:
    """Ordinary12.4 gain; negative-to-positive adds2. Zero does not move marker."""
    _natural(amount,'gain')
    if amount==0:return state
    return StrategicWill(state.value+amount+(2 if state.direction=='-' else 0),'+')


def apply_loss(state:StrategicWill, amount:int)->StrategicWill:
    """Ordinary12.4 loss; positive-to-negative subtracts3. Never clamp at zero."""
    _natural(amount,'loss')
    if amount==0:return state
    return StrategicWill(state.value-amount-(3 if state.direction=='+' else 0),'-')


def apply_transactions(state:StrategicWill, deltas:Iterable[int])->tuple[StrategicWill,...]:
    """Return initial and every subsequent ordinary SW state, in supplied order.

    The caller decides which effects belong to the same legal step/segment and
    their order under12.4. This function does not stop at an intermediate zero.
    Special adjustments that exclude fortune effects must not use this API.
    """
    states=[state]
    for delta in deltas:
        if isinstance(delta,bool) or not isinstance(delta,int):raise ValueError('SW delta must be integer')
        state=apply_gain(state,delta) if delta>=0 else apply_loss(state,-delta)
        states.append(state)
    return tuple(states)


def destroyed_army_large_battle_win(state:StrategicWill, side:str)->tuple[StrategicWill,...]:
    """Only arithmetic for a confirmed destroyed Army winning a large battle.

    12.7 orders the actual Army penalty BEFORE the12.3 winner's3-point gain.
    No claim is made that the supplied battle has such an outcome.
    """
    if side not in {'USA','CSA'}:raise ValueError('side must be USA or CSA')
    return apply_transactions(state,[-10 if side=='USA' else -5,3])


def destroyed_resource(union:StrategicWill, confederate:StrategicWill,
                       printed_value:int)->tuple[StrategicWill,StrategicWill]:
    """12.2 arithmetic for an actually newly destroyed resource, once ordered.

    Caller checks PC placement, actual printed value and prior destruction.
    This function does not award a repeat benefit for a recapture by itself.
    """
    _natural(printed_value,'printed_value')
    if not printed_value:raise ValueError('A resource transaction requires its positive printed value')
    return apply_gain(union,printed_value),apply_loss(confederate,printed_value)
