#!/usr/bin/env python3
"""Deterministic original bot PDFs; requires reportlab from primary runtime."""
from pathlib import Path
import argparse
import hashlib
import json
import re
from html import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,BaseDocTemplate,PageTemplate,Frame,Paragraph,Spacer,Table,TableStyle,KeepTogether,PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from build_helper import selector_numbers,player_text
from player_text import TIMING,ROUTINE_NAMES

ROOT=Path(__file__).resolve().parents[1]
NAVY=colors.HexColor('#1c3047');GOLD=colors.HexColor('#b58a48');INK=colors.HexColor('#202b35');PALE=colors.HexColor('#f4f0e7')
FONT_DIR=Path('/usr/share/fonts/truetype/dejavu')
for n,f in [('Body','DejaVuSans.ttf'),('Bold','DejaVuSans-Bold.ttf'),('Italic','DejaVuSans-Oblique.ttf')]:
    pdfmetrics.registerFont(TTFont(n,str(FONT_DIR/f)))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Bold',italic='Italic',boldItalic='Bold')

class StableCanvas(canvas.Canvas):
    def __init__(self,*args,**kw):
        kw['invariant']=1;super().__init__(*args,**kw)
        self.setCreator('A House Divided printable builder')
        self.setAuthor('Unofficial For the People solo supplement')

STYLES=getSampleStyleSheet()
for n in ['Normal','BodyText']:
    STYLES[n].fontName='Body';STYLES[n].fontSize=9;STYLES[n].leading=13;STYLES[n].textColor=INK
STYLES.add(ParagraphStyle(name='BotTitle',fontName='Bold',fontSize=24,leading=29,textColor=NAVY,spaceAfter=12))
STYLES.add(ParagraphStyle(name='BotH1',fontName='Bold',fontSize=14,leading=18,textColor=NAVY,spaceBefore=12,spaceAfter=6,keepWithNext=True))
STYLES.add(ParagraphStyle(name='BotH2',fontName='Bold',fontSize=10.5,leading=15,textColor=NAVY,spaceBefore=10,spaceAfter=5,keepWithNext=True))
STYLES.add(ParagraphStyle(name='SmallBot',fontName='Body',fontSize=7.3,leading=10,textColor=INK,spaceAfter=5))
STYLES.add(ParagraphStyle(name='TableHead',fontName='Bold',fontSize=7.3,leading=10,textColor=colors.white))
STYLES.add(ParagraphStyle(name='CardTitle',fontName='Bold',fontSize=12,leading=15,textColor=NAVY))
STYLES.add(ParagraphStyle(name='CardBody',fontName='Body',fontSize=8.1,leading=11,textColor=INK))

def markup(text):
    x=escape(text)
    x=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',x)
    x=re.sub(r'`([^`]+)`',r'<font name="Body">\1</font>',x)
    return x

def footer(c,doc):
    w,h=letter;c.saveState();c.setStrokeColor(GOLD);c.line(43,37,w-43,37)
    c.setFont('Body',7);c.setFillColor(NAVY)
    c.drawString(43,25,'A HOUSE DIVIDED | For the People | Playtest 0.1.3')
    c.drawRightString(w-43,25,str(doc.page));c.restoreState()

def markdown_story(text,*,skip_title=False):
    story=[];buffer=[]
    def flush():
        if buffer:
            story.append(Paragraph(markup(' '.join(buffer)),STYLES['BodyText']));story.append(Spacer(1,5));buffer.clear()
    lines=text.splitlines();index=0
    while index<len(lines):
        line=lines[index];index+=1
        if not line.strip():flush();continue
        if line.strip().startswith('|'):
            flush();table_lines=[line]
            while index<len(lines) and lines[index].strip().startswith('|'):
                table_lines.append(lines[index]);index+=1
            parsed=[]
            for row in table_lines:
                if re.fullmatch(r'[|:\-\s]+',row):continue
                parsed.append([cell.strip() for cell in row.strip().strip('|').split('|')])
            columns=len(parsed[0])
            if any(len(row)!=columns for row in parsed):raise ValueError('Malformed source Markdown table')
            data=[[Paragraph(markup(cell),STYLES['TableHead' if n==0 else 'SmallBot']) for cell in row] for n,row in enumerate(parsed)]
            widths={2:[360,166],3:[100,150,276]}.get(columns,[526/columns]*columns)
            table=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
                ('GRID',(0,0),(-1,-1),.3,colors.HexColor('#cec7b9')),('LEFTPADDING',(0,0),(-1,-1),7),
                ('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            story.append(table);story.append(Spacer(1,8));continue
        if line.startswith('#'):
            flush();level=len(line)-len(line.lstrip('#'))
            if skip_title and level==1:continue
            style='BotTitle' if level==1 else 'BotH1' if level==2 else 'BotH2'
            story.append(Paragraph(markup(line.lstrip('#').strip()),STYLES[style]));continue
        if re.match(r'^\d+\. ',line) or line.startswith('- '):
            flush();story.append(Paragraph(markup(line),STYLES['BodyText']));story.append(Spacer(1,5))
        else:buffer.append(line)
    flush();return story

class BookmarkedDocument(SimpleDocTemplate):
    def afterFlowable(self,item):
        if not isinstance(item,Paragraph):return
        levels={'BotTitle':0,'BotH1':0,'BotH2':1}
        if item.style.name not in levels:return
        level=levels[item.style.name]
        if not hasattr(self,'outline_count'):self.outline_count=0;self.outline_level=0
        level=min(level,self.outline_level+1)
        key='heading-'+str(self.outline_count);self.outline_count+=1;self.outline_level=level
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(item.getPlainText(),key,level=level,closed=False)

def document(path,story,title):
    doc=BookmarkedDocument(str(path),pagesize=letter,rightMargin=43,leftMargin=43,topMargin=42,bottomMargin=49,
        title=title,author='Unofficial For the People solo supplement')
    doc.build(story,onFirstPage=footer,onLaterPages=footer,canvasmaker=StableCanvas)

def cards_pdf(path,side,cards):
    w,h=letter;card_w=178.5;card_h=239.5;left=(w-3*card_w)/2;top=h-35
    c=StableCanvas(str(path),pagesize=letter);c.setTitle(('Union' if side=='USA' else 'Confederate')+' Dispatch deck - A House Divided')
    for offset in range(0,len(cards),9):
        for index,card in enumerate(cards[offset:offset+9]):
            row,col=divmod(index,3);x=left+col*card_w;y=top-(row+1)*card_h
            c.saveState();c.setStrokeColor(colors.HexColor('#b8b1a2'));c.setFillColor(colors.white)
            c.rect(x,y,card_w,card_h,stroke=1,fill=1)
            c.setFillColor(NAVY);c.rect(x+4,y+card_h-27,card_w-8,23,stroke=0,fill=1)
            c.setFillColor(colors.white);c.setFont('Bold',7.4);c.drawString(x+11,y+card_h-19,card['id']+' | '+('UNION' if side=='USA' else 'CONFEDERATE'))
            def p(text,sy,style='CardBody'):
                par=Paragraph(markup(text),STYLES[style]);aw,ah=par.wrap(card_w-22,card_h)
                par.drawOn(c,x+11,sy-ah);return sy-ah-4
            cy=p(card['title'],y+card_h-36,'CardTitle')
            cy=p(' &gt; '.join(card['purposes']).replace('&gt;','>'),cy)
            cy=p(card['goal'],cy)
            cy=p('Theatre: '+' > '.join({'EAST':'E','CENTER':'C','WEST':'W'}[t] for t in card['theatres']),cy)
            cy=p('Attack: '+str(card['normal_attack_wins_required'])+'/36. '+card['risk'].capitalize()+'.',cy)
            cy=p('Name tie: '+('A to Z' if card['tie_direction']=='ascending' else 'Z to A')+'.',cy)
            if cy<y+63:raise ValueError('Card content overflows '+card['id'])
            c.setStrokeColor(GOLD);c.line(x+10,y+55,x+card_w-10,y+55)
            p(card['reminder'],y+49,'SmallBot')
            c.restoreState()
        c.setFont('Body',7);c.setFillColor(NAVY);c.drawString(40,20,'A HOUSE DIVIDED | Cards 2.48 x 3.33 in | Print at 100%; cut on rules')
        c.showPage()
    c.save()

def card_backs_pdf(path):
    w,h=letter;cw=178.5;ch=239.5;left=(w-3*cw)/2;top=h-35
    c=StableCanvas(str(path),pagesize=letter);c.setTitle('A House Divided - Common Dispatch backs')
    for offset in range(0,24,9):
        for index in range(min(9,24-offset)):
            row,col=divmod(index,3);x=left+col*cw;y=top-(row+1)*ch
            c.setFillColor(colors.HexColor('#f4f0e7'));c.setStrokeColor(GOLD);c.rect(x,y,cw,ch,fill=1,stroke=1)
            c.setStrokeColor(NAVY);c.rect(x+9,y+9,cw-18,ch-18,fill=0,stroke=1)
            c.setFillColor(NAVY);c.setFont('Bold',15)
            c.drawCentredString(x+cw/2,y+ch/2+25,'A HOUSE')
            c.drawCentredString(x+cw/2,y+ch/2+5,'DIVIDED')
            c.setFont('Body',9);c.drawCentredString(x+cw/2,y+ch/2-25,'DISPATCH')
        c.setFont('Body',7);c.drawString(40,20,'Common backs for either faction | 2.48 x 3.33 in | Print at 100%; test duplex alignment first')
        c.showPage()
    c.save()

class EventDocument(BaseDocTemplate):
    def afterFlowable(self,item):
        if hasattr(item,'card_number'):self.card_numbers.append(item.card_number)

def event_page(c,doc):
    doc.card_numbers=[];footer(c,doc)

def event_page_end(c,doc):
    c.saveState();c.setFillColor(NAVY);c.setFont('Body',7)
    label=(f'Strategy cards {min(doc.card_numbers):03d}-{max(doc.card_numbers):03d}'
        if doc.card_numbers else 'Event guide - target routines')
    c.drawRightString(574,766,label);c.restoreState()

def event_guide(path):
    data=json.loads((ROOT/'data/event_policy.json').read_text())
    title=ParagraphStyle(name='EventTitle',parent=STYLES['BotTitle'],fontSize=19,leading=23)
    head=ParagraphStyle(name='EventHead',fontName='Bold',fontSize=9,leading=12,textColor=NAVY,spaceBefore=10,spaceAfter=4,keepWithNext=True)
    body=ParagraphStyle(name='EventBody',fontName='Body',fontSize=8.2,leading=11,textColor=INK,spaceAfter=5)
    small=ParagraphStyle(name='EventSmall',fontName='Italic',fontSize=7.5,leading=10,textColor=INK,spaceAfter=4)
    selectors=selector_numbers(data)
    story=[Paragraph('Event guide',title),Paragraph('A House Divided - original decision policies for the 130 Strategy cards',body),
      Paragraph('Requires the physical game and actual Strategy cards. Find the real card number, check its faction, printed conditions and current official corrections, then use this policy to choose among legal options. This guide does not replace event text. It grants no event, SP or activation.',body),
      Paragraph('For an unavailable or unhelpful event, return to the main legal fallback: check useful OC plays and other eligible held events before a permitted discard. Mandatory Special-card and Union Red River restrictions take precedence. An interrupt spends an actual held card and preserves the next normal Strategy round.',body),
      Paragraph('Playtest 0.1.3. Policies cover all identities; every event has not yet been independently played through. Target routines follow the numbered card entries.',small)]
    for card in data['cards']:
        side={'USA':'Union','CSA':'Confederate','BOTH':'Both'}[card['event_side']]
        heading=Paragraph(markup(f"{card['number']:03d} | {card['title']} | {card['ops']} OPS | {side}"),head)
        heading.card_number=card['number']
        story.append(KeepTogether([
            heading,
            Paragraph(markup(TIMING[card['window']]),small),
            Paragraph(markup(player_text(card['guidance'],selectors)),body),
            Paragraph('Use target routine '+str(selectors[card['target_selector']])+' ('+markup(ROUTINE_NAMES[card['target_selector']])+').',small)]))
    story.append(PageBreak());story.append(Paragraph('Target routines',title))
    story.append(Paragraph('Apply printed eligibility first. These routines rank legal choices only. When a routine still ties, use the current Dispatch theatre and printed name order.',body))
    for name,text in data['selector_definitions'].items():
        story.append(KeepTogether([Paragraph(f'{selectors[name]}. '+markup(ROUTINE_NAMES[name]),head),
            Paragraph(markup(player_text(text,selectors)),body)]))
    doc=EventDocument(str(path),pagesize=letter,title='A House Divided - Event guide',author='Unofficial For the People solo supplement')
    doc.addPageTemplates(PageTemplate(id='EventColumns',frames=[
        Frame(38,47,261,705,id='left',leftPadding=0,rightPadding=8,topPadding=0,bottomPadding=0),
        Frame(313,47,261,705,id='right',leftPadding=6,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=event_page,onPageEnd=event_page_end))
    doc.build(story,canvasmaker=StableCanvas)

def build(out):
    out.mkdir(parents=True,exist_ok=True)
    decks=json.loads((ROOT/'data/dispatch_decks.json').read_text())['cards']
    spec=(ROOT/'docs/DESIGN_SPECIFICATION.md').read_text().split('## 9. Scope and release gates')[0]
    story=[Paragraph('A House Divided',STYLES['BotTitle']),
      Paragraph('Card-driven solo opponents for For the People',STYLES['BotH1']),
      Paragraph('Unofficial Union and Confederate decision rules. Playtest build 0.1.3.',STYLES['BodyText']),Spacer(1,10),
      Paragraph('Requires the physical game. Use the normal Strategy deck, resources and official rules. This original supplement selects bot decisions; it adds no game actions or bonuses.',STYLES['BodyText']),Spacer(1,8),
      Paragraph('The rules below remain under review. Focused code and research checks do not establish complete campaign fidelity, strength or tabletop usability.',STYLES['SmallBot']),Spacer(1,12)]
    story+=markdown_story(spec,skip_title=True)
    force=ROOT/'docs/FORCE_PROCEDURE.md'
    if force.exists():
        story.append(PageBreak())
        story+=markdown_story(re.split(r'^## [A-Z]\. Highest-value validation before integration\s*$',force.read_text(),maxsplit=1,flags=re.MULTILINE)[0])
    responses=ROOT/'docs/REACTIONS.md'
    if responses.exists():
        story.append(PageBreak());story+=markdown_story(responses.read_text())
    rulings=ROOT/'docs/WORKING_ASSUMPTIONS.md'
    if rulings.exists():
        story.append(PageBreak());story+=markdown_story(rulings.read_text())
    document(out/'For_the_People_Bot_Rules.pdf',story,'A House Divided - For the People solo rules')
    for side,name in [('USA','Union'),('CSA','Confederate')]:
        cards_pdf(out/f'For_the_People_{name}_Dispatches.pdf',side,[x for x in decks if x['side']==side])
    card_backs_pdf(out/'For_the_People_Dispatch_Backs.pdf')
    quick_story=markdown_story((ROOT/'docs/QUICK_REFERENCE.md').read_text())
    for item in quick_story:
        if isinstance(item,Paragraph):
            style=item.style
            compact=ParagraphStyle(name='Quick'+style.name,parent=style,
                fontSize=style.fontSize*.95,leading=style.leading*.86,
                spaceBefore=style.spaceBefore*.8,spaceAfter=style.spaceAfter*.8)
            item.style=compact
        elif isinstance(item,Spacer):
            item.height=min(item.height,4)
    quick=BaseDocTemplate(str(out/'For_the_People_Quick_Reference.pdf'),pagesize=letter,
        title='A House Divided - Quick reference',author='Unofficial For the People solo supplement')
    quick.addPageTemplates(PageTemplate(id='TwoColumns',frames=[
        Frame(38,47,261,705,id='left',leftPadding=0,rightPadding=8,topPadding=0,bottomPadding=0),
        Frame(313,47,261,705,id='right',leftPadding=6,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=footer))
    quick.build(quick_story,canvasmaker=StableCanvas)
    event_guide(out/'For_the_People_Event_Guide.pdf')
    from build_battle_aid import build as build_aid
    build_aid(out)
    from build_packet import build as build_packet
    build_packet(out)
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('*.pdf'))}
    print(json.dumps({'outputs':hashes},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'output');args=parser.parse_args();build(args.output)
