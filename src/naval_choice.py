"""Narrow paper-policy tie preference; not a naval legality/probability engine.

Call only after ordinary target, legality, supply and conditional-battle screens.
Equivalence keys certify identical objective effect AND equality on every
ordinary higher-priority plan field, including generals relocated, actual
movement/conversion cost, endpoint safety and supply. An actual route/force/card
checker must supply them. No enemy hand, bonus action or changed battle gate.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class NavalPlan:
    id: str
    target: str
    card_number: int
    plays: int
    carried_sp: int
    exposed_sp: int
    conditional_favorable_pairs: int  # 36 for an unopposed legal landing
    gun_successes: int               # successful faces of the actual d6
    requires_gun_roll: bool
    equivalence_key: str | None = None
    legal_and_screened: bool = False
    forced_or_emergency: bool = False

    def __post_init__(self):
        for name in ('card_number','plays','carried_sp','exposed_sp','conditional_favorable_pairs','gun_successes'):
            x=getattr(self,name)
            if isinstance(x,bool) or not isinstance(x,int) or x<0:
                raise ValueError(name+' must be a nonnegative integer')
        if not self.id or not self.target or not self.card_number or not self.plays or not self.carried_sp:
            raise ValueError('Actual id, target, card, plays and carried force required')
        for name in ('requires_gun_roll','legal_and_screened','forced_or_emergency'):
            if not isinstance(getattr(self,name),bool):raise ValueError(name+' must be boolean')
        if self.gun_successes>6 or self.conditional_favorable_pairs>36:
            raise ValueError('Prospect count outside dice range')
        if not self.requires_gun_roll and self.gun_successes!=6:
            raise ValueError('No gun roll means all six gun branches continue')


def prefer_gun_safety(plans, baseline_id):
    """Return a plan id, preserving baseline unless narrowly equivalent.

    This has no knowledge of map routes, forts, admirals or supplied modifiers.
    The certificate must also cover higher-priority fields not represented here;
    matching a target name alone is insufficient.
    Different cards, forces/exposure, outcomes, targets and play costs are not
    compared. Forced/emergency choice remains outside this voluntary tie rule.
    Equal gun prospects retain the existing baseline/tie order.
    """
    plans=list(plans)
    if len({p.id for p in plans})!=len(plans):raise ValueError('Duplicate plan id')
    matches=[p for p in plans if p.id==baseline_id]
    if not matches:raise ValueError('Missing baseline')
    baseline=matches[0]
    if not baseline.legal_and_screened:raise ValueError('Baseline must pass actual screens')
    if baseline.forced_or_emergency or not baseline.equivalence_key:return baseline.id
    def signature(p):
        return (p.equivalence_key,p.target,p.card_number,p.plays,p.carried_sp,
                p.exposed_sp,p.conditional_favorable_pairs)
    equivalent=[p for p in plans if p.legal_and_screened and not p.forced_or_emergency
                and signature(p)==signature(baseline)]
    best=max([baseline]+equivalent,key=lambda p:p.gun_successes)
    return best.id
