#!/usr/bin/env python3
"""Build a paper-only conditional battle aid and auditable table data."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys,tempfile
from html import escape
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from combat import Battle,forecast,CRT
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.pagesizes import letter
NAVY=colors.HexColor('#1c3047');GOLD=colors.HexColor('#b58a48');INK=colors.HexColor('#202b35')
for n,f in [('Body','DejaVuSans.ttf'),('Bold','DejaVuSans-Bold.ttf'),('Italic','DejaVuSans-Oblique.ttf')]:
 pdfmetrics.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/'+f))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Bold',italic='Italic',boldItalic='Bold')
class StableCanvas(canvas.Canvas):
 def __init__(self,*args,**kw):
  kw['invariant']=1;super().__init__(*args,**kw)
  self.setCreator('A House Divided printable builder');self.setAuthor('Unofficial For the People solo supplement')

BODY=ParagraphStyle('AidBody',fontName='Body',fontSize=9,leading=12,textColor=INK)
SMALL=ParagraphStyle('AidSmall',parent=BODY,fontSize=8,leading=10)
HEAD=ParagraphStyle('AidHead',fontName='Bold',fontSize=12,leading=15,textColor=NAVY)
TABLE_TITLE=ParagraphStyle('AidTableTitle',parent=HEAD,fontSize=9.5,leading=12)
TH=ParagraphStyle('AidTableHead',fontName='Bold',fontSize=7.5,leading=10,textColor=colors.white)
THRESHOLDS=[27,24,18]
DEFENSE_LIMITS=[9,12,18]
DEFENDER_FLOORS={'small':2,'medium':4,'large':6}

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def minima(tables):
 return {key:[[next((a for a in range(10) if raw[a][d]>=n),None) for n in THRESHOLDS] for d in range(10)] for key,raw in tables.items()}
def defense_maxima(tables):
 return {key:[[max((a for a in range(10) if raw[a][d]<=limit),default=None)
    for limit in DEFENSE_LIMITS] for d in range(10)] for key,raw in tables.items()}
def paragraph(c,text,y,style=BODY,x=43,width=526):
 p=Paragraph(text,style);w,h=p.wrap(width,800);p.drawOn(c,x,y-h);return y-h-8

def page(c,n,title):
 c.setFillColor(NAVY);c.setFont('Bold',22);c.drawString(43,750,title)
 c.setStrokeColor(GOLD);c.line(43,37,569,37);c.setFont('Body',7);c.drawString(43,25,'A HOUSE DIVIDED | Conditional battle aid | Playtest 0.1.3');c.drawRightString(569,25,str(n))

def matrix(c,rows,title,x,top,*,defense=False):
 paragraph(c,title,top,TABLE_TITLE,x,168)
 labels=['Bot DRM','C <=9','S <=12','P <=18'] if defense else ['Def DRM','27/36','24/36','18/36']
 data=[[Paragraph(label.replace('<=','&lt;='),TH) for label in labels]]
 data += [[str(d) if d<9 else '9+',*['9+' if defense and a==9 else str(a) if a is not None else '-' for a in row]] for d,row in enumerate(rows)]
 t=Table(data,colWidths=[45,41,41,41],rowHeights=[22]+[15]*10)
 t.setStyle(TableStyle([('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3),('BACKGROUND',(0,0),(-1,0),NAVY),('FONTNAME',(0,1),(-1,-1),'Body'),('FONTSIZE',(0,1),(-1,-1),8.3),('ALIGN',(0,1),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#c8c4b9')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f5f2eb')])]))
 t.wrap(168,600);t.drawOn(c,x,top-24-172)

def build(output_dir=None):
 dest=Path(output_dir) if output_dir is not None else ROOT/'output'
 if dest.suffix.lower()!='.pdf':dest=dest/'For_the_People_Battle_Aid.pdf'
 dest.parent.mkdir(parents=True,exist_ok=True)
 raw=json.loads((ROOT/'evidence/combat_tables.json').read_text());mins=minima(raw['tables']);defense=defense_maxima(raw['tables'])
 c=StableCanvas(str(dest),pagesize=letter);c.setTitle('A House Divided - Conditional battle aid')
 page(c,1,'Battle prospects: quick tables')
 y=paragraph(c,'Use the <b>actual battle size and final DRMs</b>. Each entry is the minimum attacker DRM reaching the printed number of <b>formal battle wins</b> in 36 ordinary d6 pairs. A dash means unattainable even at 9+. Columns: cautious 27/36, normal 24/36, press 18/36. These are bot policy gates, not game rules.',716)
 y=paragraph(c,'<b>Capture shortcut:</b> use these raw-win tables as surviving occupation counts only for a land battle where both forces are guaranteed to retain SP: small A &gt;= 3, D &gt;= 2; medium A &gt;= 4, D &gt;= 4; large A &gt;= 7, D &gt;= 6. Check actual total SP for battle size. Otherwise use page 2. These floors cover CRT losses only, not retreat/surrender, leader losses or later play.',y,SMALL)
 top=y-3
 for col,size in enumerate(['small','medium','large']):
  label={'small':'Small: total SP 1-5','medium':'Medium: total SP 6-19','large':'Large: total SP 20+'}[size]
  matrix(c,mins[size+'_other_space'],label,43+col*179,top)
  matrix(c,mins[size+'_resource_capital'],size.title()+': resource / capital',43+col*179,top-220)
 y=top-433
 y=paragraph(c,'<b>Choose the right row of tables:</b> upper = ordinary space; lower = a resource or national/Union-state-capital space where rule 7.10 cancels asterisks. A fort alone does not cancel them. Washington retains its 7.10 status after its capital marker moves.',y,SMALL)
 y=paragraph(c,'<b>Mandatory play takes precedence.</b> In an immediate-defeat emergency take the best legal chance; there is no fixed 12/36 minimum. Final DRMs 9 and higher are equivalent here. Negative final modifiers or effects changing ordinary dice/resolution need separate rules treatment.',y,SMALL)
 y=paragraph(c,'If only the attacker floor is met, a passing land-attack lookup still passes surviving occupation; a failed lookup needs a tally. All counts are conditional: gun-running, interception, retreat, cards and later losses still matter. Defense lookups are on page 4.',y,SMALL)
 assert y>=43,y
 c.showPage();page(c,2,'Low strength: count the objective')
 y=paragraph(c,'<b>One verified quick exception:</b> a legal LAND attack, 2 SP against 1 SP, NO fort, final attacker DRM at least 3 and defender DRM 0-3 captures the space in 36/36 ordinary die pairs. This includes a resource/capital and either presence/absence of a defending general. The defender loses its only SP and the attacker keeps at least one. It is not a fort or amphibious shortcut, and it does not guarantee a safe onward route or later survival.',716)
 y=paragraph(c,'<b>Why raw victory is not enough:</b> at 2 vs 1, protected space and final DRMs 3/0, the attacker formally wins only 6/36 but occupies 36/36. At 1 vs 0, amphibious into an ungarrisoned fort, final DRMs 4/2, it formally wins 24/36 but captures 0/36. A two-SP assault at 4/2 captures 36/36; do not extend that result to every possible defender modifier.',y)
 y=paragraph(c,'For all other low-SP cases, make this bounded tally once for the proposed force/DRMs. Reuse it while the inputs remain unchanged. Use the actual CRT and rules 7.31-7.34, 7.10, 6.42/6.81 and 18.',y)
 steps=[
 '1. Write attacking/defending SP, final DRMs, battle size, resource/capital, fort, defending general and land/naval status. Set the required outcome: surviving occupation, or a formal battle win with the force the plan needs.',
 '2. For each of the six attacker dice, read the defender-loss column; for each defender die read the attacker-loss column. Add each final DRM; results 10+ use row 10. Preserve printed losses and asterisk separately from actual casualties.',
 '3. In each cell compare PRINTED CRT losses for the formal winner; cancel asterisk where 7.10 applies. Then apply actual loss caps, survivors and the actual 7.33/7.34 occupation exceptions. Do not use capped casualties to choose the formal winner.',
 '4. Forts retain a zero-SP defense: do not revive a dead attacker merely because the last garrison SP died. Explicit amphibious cases follow section 18. The analogous land-fort interpretation is recorded as an inference in the development rules, not a separately verified designer ruling.',
 '5. Mark a cell only if the required objective AND viable surviving force both result. For attack require at least 27/24/18; for defense allow enemy capture at most 9/12/18. Recheck retreats, extra PC losses, leaders, supply, remaining movement and responses separately.'
 ]
 for step in steps:y=paragraph(c,step,y,SMALL)
 y=paragraph(c,'Ungarrisoned-fort entry by LAND and a no-fort 10:1 overrun are resolved by their own rules, not a fictional 36-roll CRT fight. Mandatory event movement follows its actual instructions even when a voluntary bot gate would reject it.',y,SMALL)
 y=paragraph(c,'<b>Reusable tally:</b> rows = attacker die; columns = defender die. Tick only the joint objective/survival result. Attach your written inputs to avoid reusing a tally for changed forces or DRMs.',y,SMALL)
 y=paragraph(c,'Write six attacker CRT results (losses and *) in the A CRT column and six defender CRT results in the D CRT row. Then judge the 36 pairs without repeating those 12 lookups.',y,SMALL)
 grid=[['A die','A CRT']+[f'D {d}' for d in range(1,7)],['D CRT','']+['']*6]+[[str(a),'']+['']*6 for a in range(1,7)]
 t=Table(grid,colWidths=[48,58]+[64]*6,rowHeights=[20,24]+[25]*6);t.setStyle(TableStyle([('FONTNAME',(0,0),(-1,-1),'Body'),('FONTSIZE',(0,0),(-1,-1),9),('ALIGN',(0,0),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9e4d8')),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#e9e4d8')),('BACKGROUND',(1,0),(1,1),colors.HexColor('#e9e4d8')),('GRID',(0,0),(-1,-1),.4,colors.grey)]));t.wrap(490,220);t.drawOn(c,43,y-194);y-=204
 y=paragraph(c,'Marked pairs: ____ / 36. Attack: at least 27 / 24 / 18. Defense: enemy capture at most 9 / 12 / 18. Outcome and surviving force: __________________',y,SMALL)
 assert y>=43,y
 c.showPage();page(c,3,'Battle tally: resolution checklist')
 y=paragraph(c,'Use the physical rulebook for the actual result. The following reminder distinguishes the main branches so the tally counts the objective rather than only the formal CRT winner.',716)
 for title,body in [
 ('Formal battle winner','Compare printed CRT losses. Ties normally favor the defender; an effective attacker asterisk or the applicable surviving-attacker/ungarrisoned-fort exception changes the result. Printed results, not casualties actually removed, decide the formal winner.'),
 ('Actual casualties','Neither side inflicts more than twice its starting strength. A zero-SP fort can still inflict one SP when the CRT produces a loss. Apply each force\'s actual SP limit. Preserve the standing fort separately from the infantry garrison.'),
 ('Both infantry forces reach zero','In an ordinary eligible non-fort mutual-elimination case use 7.34: the winner retains one SP; an equal unstarred result retains one on each side with the attacker losing. A surviving zero-SP fort changes this case. Follow the printed fort/amphibious examples rather than applying a generic rescue.'),
 ('Attacker is formal winner but eliminated','Formal victory does not give occupation to a dead force. The defender remains; an amphibious force which dies does not capture its target fort. Retain the formal winner separately for the official SW and other effects.'),
 ('Defender is formal winner but eliminated','At a fort the surviving fort defense keeps the space and the attacker retreats. In a land non-fort case, surviving attackers may occupy under 7.33, subject to its stop/continuation restrictions. A losing amphibious assault still retreats under 6.42 even if the defender\'s infantry died.'),
 ('Outside the 36 cells','Resolve legal retreat destinations, enemy-PC loss, surrender, general casualties, elite removal, command/organization, resource/PC/SW changes and any actual movement continuation. A positive conditional prospect does not waive these or turn movement after battle into free movement.')]:
  y=paragraph(c,title,y,HEAD);y=paragraph(c,escape(body),y)
 y=paragraph(c,'Source: GMT For the People, Rules of Play, 2024 Edition, sections 5.72-5.73, 6.42, 6.81, 7.31-7.34, 7.81, 7.10 and 18. Bot thresholds and the presentation are original development policy. Primary rulebook: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf',y,SMALL)
 assert y>=43,y
 c.showPage();page(c,4,'Defense: quick tables')
 y=paragraph(c,'Read your <b>final defending DRM</b> down the left. Each cell is the <b>highest enemy final attacking DRM</b> allowed: cautious C &lt;= 9, steady S &lt;= 12, press P &lt;= 18 enemy wins out of 36. <b>9+</b> accepts any enemy DRM, including values above 9; a dash accepts none.',716)
 y=paragraph(c,'<b>Use only when your defending SP meet the floor:</b> small 2, medium 4, large 6. Your defenders then survive all ordinary CRT losses, so enemy capture with survival cannot exceed the enemy formal-win count. This is a conservative passing check. <b>Below the floor, or if the table fails, use the page 2 tally.</b> A table failure alone does not prove an unacceptable defense.',y,SMALL)
 top=y-3
 for col,size in enumerate(['small','medium','large']):
  matrix(c,defense[size+'_other_space'],size.title()+': ordinary space',43+col*179,top,defense=True)
  matrix(c,defense[size+'_resource_capital'],size.title()+': resource / capital',43+col*179,top-220,defense=True)
 y=top-433
 y=paragraph(c,'<b>Before lookup:</b> select the actual battle size, resource/capital asterisk rule and defending force. Apply actual leader/subordinate, cavalry intelligence, ratio, supply, fort, successful-interception, elite and event/amphibious DRMs. An interception roll is still separate; the table does not make it succeed.',y,SMALL)
 y=paragraph(c,'These lookups assume ordinary d6/CRT resolution with nonnegative final DRMs. Effects changing dice or resolution require a separate tally. Emergency and mandatory instructions retain their own priorities. No table guarantees legal retreats, supply, leader survival or later safety.',y,SMALL)
 assert y>=43,y
 c.save();return {'path':str(dest),'sha256':digest(dest),'tables':len(mins),'minimum_entries':sum(len(v)*3 for v in mins.values()),'defense_entries':180}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'output/For_the_People_Battle_Aid.pdf');args=ap.parse_args();args.output.parent.mkdir(parents=True,exist_ok=True)
 print(json.dumps(build(args.output)))
