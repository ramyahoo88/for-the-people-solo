"""Bounded paper shortlist research helper, not a legal-move generator.

Inputs are externally prepared same-target formation packages after guards,
capacity, card and route checks. Conditional useful-outcome counts come from
the prospect aid/actual battle calculation. This grants no activation.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Formation:
    name:str
    sp:int
    ops:int
    offensive_drm:int
    useful_pairs:int
    legal:bool=True

def shortlist(formations, threshold, *, fallback=True, descending=False):
    """Keep largest/cheapest; inspect at most one reserve only if both fail.

    Ordinary 18/24/27 gates only. Emergency selection remains its separate
    best-legal-chance policy. No physical location or card legality is inferred.
    """
    if threshold not in {18,24,27}:raise ValueError('Use the ordinary Dispatch gate')
    forms=list(formations)
    if len({f.name for f in forms})!=len(forms):raise ValueError('Names must identify unique formation packages')
    for f in forms:
        if not 1<=f.sp<=15 or f.ops not in {1,2,3} or not 0<=f.useful_pairs<=36 or f.offensive_drm<0:
            raise ValueError('Invalid prepared formation prospect')
    forms=[f for f in forms if f.legal]
    def name_key(name):
        k=tuple(map(ord,name.casefold()))+(0,)
        return tuple(-n for n in k) if descending else k
    if not forms:return {'initial':[],'examined':[],'qualified':[],'fallback_examined':False}
    largest=min(forms,key=lambda f:(-f.sp,-f.offensive_drm,f.ops,name_key(f.name)))
    initial=[largest]
    rest=[f for f in forms if f.name!=largest.name]
    if rest:initial.append(min(rest,key=lambda f:(f.ops,-f.sp,-f.offensive_drm,name_key(f.name))))
    examined=initial[:]
    remaining=[f for f in forms if f not in initial]
    triggered=bool(fallback and len(initial)==2 and not any(f.useful_pairs>=threshold for f in initial) and remaining)
    if triggered:
        examined.append(min(remaining,key=lambda f:(-f.offensive_drm,-f.sp,f.ops,name_key(f.name))))
    return {'initial':[f.name for f in initial],'examined':[f.name for f in examined],
        'qualified':[f.name for f in examined if f.useful_pairs>=threshold],'fallback_examined':triggered}
