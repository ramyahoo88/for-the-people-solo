"""Official scoring predicates, separate from the missing full phase engine.

A score computed from a supplied position is not a simulated game result.
The runner may count it only after actual legal play and phase checkpoints.
"""
from dataclasses import asdict, dataclass
from typing import Mapping


class ScoringAmbiguity(RuntimeError):
    pass


@dataclass(frozen=True)
class Score:
    winner: str | None
    result: str
    source: str
    reason: str

    def to_dict(self):
        return asdict(self)


def _integer(n, name):
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(name + ' must be an integer')


def score_1861(controls: Mapping[str, str | None], union_sw: int, confederate_sw: int) -> Score:
    """2024 §13.2, ONLY after the completed Fall1861 turn.

    The rules give both sides conditions without a simultaneous-condition
    precedence. Preserve that question; neither fabricate a draw nor select a
    winner through arbitrary if-statement order.
    """
    _integer(union_sw, 'Union SW'); _integer(confederate_sw, 'Confederate SW')
    names = ('Missouri', 'Kentucky', 'West Virginia')
    if any(name not in controls for name in names):
        raise ValueError('All three Border State controls are required')
    if any(controls[name] not in {'USA', 'CSA', None} for name in names):
        raise ValueError('Unknown Border State control')
    union = all(controls[name] == 'USA' for name in names) or confederate_sw < 80
    confederate = all(controls[name] == 'CSA' for name in names[:2]) or union_sw < 85
    if union and confederate:
        raise ScoringAmbiguity('Both2024 §13.2 victory conditions hold; no verified precedence ruling')
    if union:
        return Score('USA', 'win', '13.2', 'Union Border State or Confederate SW condition')
    if confederate:
        return Score('CSA', 'win', '13.2', 'Confederate Border State or Union SW condition')
    return Score(None, 'draw', '13.2', 'Neither side meets its scenario victory conditions')


def campaign_checkpoint(union_sw: int, confederate_sw: int, *, turn: int,
                        checkpoint: str, all_resources_destroyed: bool | None = None,
                        all_blockade_ports_closed: bool | None = None) -> Score:
    """17.21/17.22 only; caller supplies a REAL reached checkpoint.

    Unknown resource/port status is not equivalent to an automatic victory.
    This helper does not order SW effects or decide whether a step has ended.
    """
    _integer(union_sw, 'Union SW'); _integer(confederate_sw, 'Confederate SW')
    _integer(turn, 'Turn')
    if not 1 <= turn <= 13 or checkpoint not in {'instant', 'pc_step', 'turn_end'}:
        raise ValueError('Unknown campaign turn/checkpoint')
    for value in (all_resources_destroyed, all_blockade_ports_closed):
        if value is not None and type(value) is not bool:
            raise ValueError('Resource/port status must be true, false or unknown')
    if confederate_sw <= 0:
        return Score('USA', 'win', '17.21', 'Confederate SW at or below zero, including simultaneous zero')
    if all_resources_destroyed is True and all_blockade_ports_closed is True:
        return Score('USA', 'win', '17.22', 'All Confederate resources destroyed and blockade ports closed')
    if checkpoint == 'turn_end':
        if turn == 12 and union_sw < 50:
            return Score('CSA', 'win', '17.21', 'Union SW below50 at end Fall1864')
        if confederate_sw > 2 * union_sw:
            return Score('CSA', 'win', '17.21', 'Confederate SW greater than twice Union at turn end')
    return Score(None, 'ongoing', '17.21-17.22', 'No supplied automatic victory condition')


def campaign_final(*, controlled_states: int, cancelled_states: int,
                   union_sw: int, confederate_sw: int) -> Score:
    """17.3, ONLY after Spring1865; inputs already adjudicated under12.1.

    ``controlled_states`` counts eligible Confederate/Border States.
    ``cancelled_states`` counts eligible Union/Union-first Border States with
    three or more Confederate PC; it is not the raw Confederate PC count.
    """
    for n, name in [(controlled_states, 'Controlled states'), (cancelled_states, 'Cancelled states'),
                    (union_sw, 'Union SW'), (confederate_sw, 'Confederate SW')]:
        _integer(n, name)
    if controlled_states < 0 or cancelled_states < 0:
        raise ValueError('State counts cannot be negative')
    equivalent = max(0, union_sw - confederate_sw) // 25
    effective = controlled_states - cancelled_states + equivalent
    return Score('USA' if effective >= 10 else 'CSA', 'win', '17.3',
                 f'Effective Union state total{effective}; threshold10')
