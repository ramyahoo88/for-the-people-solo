#!/usr/bin/env python3
"""Independent defense-table and survival-bound check. Python 3; no repo imports.

Ordinary CRT only, nonnegative final DRMs, positive starting SP. Legal force
composition, route, interception success and later retreat/leader losses are
outside this conditional arithmetic. Surviving-defender floors make the
fort/mutual-elimination ambiguities irrelevant to the defense proof.
"""
import argparse
import json
from itertools import product

CRT={
 'small':((0,1,1,1,1,1,1,1,1,2),(0,0,0,1,1,1,1,1,1,1)),
 'medium':((1,1,1,1,1,1,2,3,3,3),(0,1,1,1,1,2,2,2,2,3)),
 'large':((1,2,3,3,3,4,4,4,5,6),(1,2,2,3,3,3,4,4,5,5))}
D_FLOOR={'small':2,'medium':4,'large':6}
A_FLOOR={'small':3,'medium':4,'large':7}


def size(a,d):return 'small' if a+d<=5 else 'medium' if a+d<=19 else 'large'


def die_rows(kind,ad,dd,protected):
    to_a,to_d=CRT[kind]
    return [(to_a[min(j+dd,10)-1],to_d[min(i+ad,10)-1],
        (i+ad>=7 and not protected)) for i,j in product(range(1,7),repeat=2)]


def tables():
    result={}
    for kind,protected in product(CRT,(False,True)):
        counts=[[sum(y>x or (x==y and star) for x,y,star in die_rows(kind,a,d,protected))
            for d in range(10)] for a in range(10)]
        rows=[]
        for d in range(10):
            row=[]
            for limit in (9,12,18):
                permitted=[a for a in range(10) if counts[a][d]<=limit]
                assert permitted==list(range(max(permitted,default=-1)+1))
                row.append(max(permitted,default=None))
            rows.append(row)
        result[kind+('_resource_capital' if protected else '_other_space')]=rows
    return result


def verify():
    cache={(kind,a,d,p):die_rows(kind,a,d,p)
        for kind,a,d,p in product(CRT,range(10),range(10),(False,True))}
    defense_checks=attack_checks=0
    for a,d in product(range(1,25),repeat=2):
        kind=size(a,d)
        for ad,dd,protected in product(range(10),range(10),(False,True)):
            rows=cache[kind,ad,dd,protected]
            formal=surviving_formal=land_capture=0
            for loss_a,loss_d,star in rows:
                a_left=a-min(a,loss_a,2*d);d_left=d-min(d,loss_d,2*a)
                win=loss_d>loss_a or (loss_d==loss_a and star)
                formal+=win
                surviving_formal+=win and a_left>0
                land_capture+=a_left>0 and (win or d_left==0)
                if d>=D_FLOOR[kind]:assert d_left>0
                if a>=A_FLOOR[kind]:assert a_left>0
            if d>=D_FLOOR[kind]:
                # Defender survives: fort/naval/general differences cannot
                # add an occupation after its formal win.
                assert land_capture==surviving_formal<=formal
                defense_checks+=1
            if a>=A_FLOOR[kind]:
                # Even a fort/naval restriction cannot remove an occupation
                # after an ordinary formal attacker win with a survivor.
                assert land_capture>=surviving_formal==formal
                attack_checks+=1
    assert defense_checks==98000
    return {'defense_force_modifier_positions':defense_checks,
        'attacker_floor_positions':attack_checks,'die_pairs_per_position':36,
        'limits':[9,12,18],'tables':tables(),'passed':True,
        'scope':'Conditional CRT bounds; no legal-operation, game or strength claim'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--json',action='store_true')
    parser.add_argument('--reference');args=parser.parse_args()
    result=verify()
    if args.reference:
        with open(args.reference) as f:expected=json.load(f)
        assert result['tables']==expected['tables']
        result['audit_reference_cells_match']=180
    if args.json:print(json.dumps(result,indent=2));return
    for key,rows in result['tables'].items():
        print('\n'+key+': bot DRM | cautious 9 / steady 12 / press 18')
        for d,row in enumerate(rows):print(('9+' if d==9 else str(d))+' | '+' '.join('9+' if x==9 else str(x) for x in row))
    print('Verified',result['defense_force_modifier_positions'],'defense positions;',result['attacker_floor_positions'],'attacker-floor positions.')

if __name__=='__main__':main()
