"""Exact 36-pair CRT prospect probe, NOT a full battle or game engine.

Source: GMT For the People 2024 rules, 7.10 p34. Inputs are *final* DRMs.
Outputs show raw CRT winner before 7.33/7.34 survivor/occupancy exceptions,
retreat, casualty-to-generals, amphibious exceptions, SW or movement effects.
Run: python3 research/design_combat_probe.py
"""
from fractions import Fraction
import json

# Each tuple: (losses against attacker, losses against defender, attacker asterisk).
CRT = {
 'small': [(0,0,False),(1,0,False),(1,0,False),(1,1,False),(1,1,False),
           (1,1,False),(1,1,True),(1,1,True),(1,1,True),(2,1,True)],
 'medium':[(1,0,False),(1,1,False),(1,1,False),(1,1,False),(1,1,False),
           (1,2,False),(2,2,True),(3,2,True),(3,2,True),(3,3,True)],
 'large': [(1,1,False),(2,2,False),(3,2,False),(3,3,False),(3,3,False),
           (4,3,False),(4,4,True),(4,4,True),(5,5,True),(6,5,True)]
}

def probe(a, d, a_drm, d_drm, *, resource_or_capital=False):
    assert a > 0 and d > 0, 'Ungarrisoned forts deliberately outside this probe.'
    size = 'small' if a+d <= 5 else 'medium' if a+d <= 19 else 'large'
    rows = CRT[size]
    wins=0; losses_a=0; losses_d=0
    for adie in range(1,7):
        for ddie in range(1,7):
            against_d = rows[min(10, max(1, adie+a_drm))-1][1]
            star = rows[min(10, max(1, adie+a_drm))-1][2]
            against_a = rows[min(10, max(1, ddie+d_drm))-1][0]
            # 7.32 compares printed results, not actual capped casualties.
            wins += against_d > against_a or (against_d == against_a and star and not resource_or_capital)
            losses_a += min(a, against_a, 2*d)
            losses_d += min(d, against_d, 2*a)
    return dict(a=a,d=d,a_drm=a_drm,d_drm=d_drm,protected_space=resource_or_capital,
                battle_size=size,raw_attacker_wins=wins,die_pairs=36,
                raw_attacker_win_fraction=str(Fraction(wins,36)),
                mean_capped_a_losses_before_survivor_exceptions=str(Fraction(losses_a,36)),
                mean_capped_d_losses_before_survivor_exceptions=str(Fraction(losses_d,36)))

if __name__ == '__main__':
    cases=[probe(3,6,2,3),probe(3,6,2,3,resource_or_capital=True),
           probe(6,3,0,0),probe(6,3,0,0,resource_or_capital=True),
           probe(6,3,4,0),probe(6,3,0,4),
           probe(12,12,4,8),probe(12,12,8,4)]
    print(json.dumps({'scope':'raw CRT prospects only; not a complete battle engine', 'cases':cases},indent=2))
