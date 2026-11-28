"""Build compact raw-CRT decision gates from the independently transcribed probe.

This does not decide final occupancy or survival. It provides minimum attacking
final DRM to meet a raw CRT victory threshold, conditional on battle class and
resource/capital status. See 7.32-34 and 6.4/6.8 for exceptions needing full model.
"""
from design_combat_probe import CRT
from pathlib import Path
import json

def win_pairs(size,a_drm,d_drm,protected):
    total=0
    for adie in range(1,7):
      dloss=CRT[size][min(9,adie+a_drm-1)][1]
      star=CRT[size][min(9,adie+a_drm-1)][2]
      for ddie in range(1,7):
        aloss=CRT[size][min(9,ddie+d_drm-1)][0]
        total+= dloss>aloss or (dloss==aloss and star and not protected)
    return total

def table():
    out={}
    for size in CRT:
      for protected in (False,True):
        key=f'{size}_'+('resource_or_capital' if protected else 'ordinary')
        rows=[]
        for d_drm in range(10):
          row={'defender_drm':d_drm}
          for name,n in [('normal_24',24),('bold_18',18),('desperate_12',12)]:
            row[name]=next((a for a in range(10) if win_pairs(size,a,d_drm,protected)>=n),None)
          rows.append(row)
        out[key]=rows
    return out

if __name__=='__main__':
    t=table(); here=Path(__file__).parent
    (here/'design_prospect_tables.json').write_text(json.dumps(t,indent=2)+'\n')
    lines=['# Conditional raw-CRT attack gates','',
      'Minimum **final attacker DRM** for each final defender DRM. Final DRM 9+ always saturates the printed table.',
      'Normal: at least 24/36 raw CRT wins; Bold: 18/36; Desperate: 12/36. These are proposed policy thresholds, not official rules.',
      'A dash means the threshold cannot be met. These gates do not include survival, occupancy, retreats, interception or unknown response cards.',
      'Protected means resource or national/Union-state-capital space under 7.10; an ordinary garrisoned fort is not protected solely by being a fort.','']
    for key,rows in t.items():
      lines.extend(['## '+key.replace('_',' '),'', '| Defender final DRM | Normal | Bold | Desperate |','|---:|---:|---:|---:|'])
      for row in rows:
        vals=[str(row['defender_drm'])]+['-' if row[n] is None else str(row[n]) for n in ['normal_24','bold_18','desperate_12']]
        lines.append('| '+' | '.join(vals)+' |')
      lines.append('')
    lines.extend(['## Conservative survival screen','',
      'For an ordinary land battle with positive defending SP, the largest table loss inflicted by the defender is as follows. Cap it at twice defending SP; then add 1 if a losing attacker would retreat onto an enemy PC. Enter with at least one more SP than that total to ensure that these losses alone cannot eliminate the force. Recompute battle class from the actual entering SP total.',
      '', '| Defender final DRM | Small max table loss | Medium max table loss | Large max table loss |',
      '|---:|---:|---:|---:|'])
    for d in range(10):
      vals=[str(d)]+[str(max(CRT[s][min(9,x+d-1)][0] for x in range(1,7))) for s in ['small','medium','large']]
      lines.append('| '+' | '.join(vals)+' |')
    lines.extend(['','This conservative screen intentionally rejects some legal, worthwhile low-SP attacks. Override only through a separately validated complete battle-outcome table. It does not guarantee against surrender, army merging, general casualties, naval exceptions or later enemy actions.',''])
    (here/'design_prospect_tables.md').write_text('\n'.join(lines))
    print(here/'design_prospect_tables.md')
