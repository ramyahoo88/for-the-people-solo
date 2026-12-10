#!/usr/bin/env python3
"""Deterministic assembled print packet; original component PDFs remain authoritative."""
from pathlib import Path
from io import BytesIO
import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib import colors

PARTS=[('Bot rules','For_the_People_Bot_Rules.pdf'),('Union Dispatches','For_the_People_Union_Dispatches.pdf'),('Confederate Dispatches','For_the_People_Confederate_Dispatches.pdf'),('Common Dispatch backs','For_the_People_Dispatch_Backs.pdf'),('Quick reference','For_the_People_Quick_Reference.pdf'),('Battle prospect aid','For_the_People_Battle_Aid.pdf'),('Event guide','For_the_People_Event_Guide.pdf')]

def build(out):
    out=Path(out);ranges=[];page=2
    for title,name in PARTS:
        with fitz.open(out/name) as part:n=len(part)
        ranges.append((title,name,page,page+n-1));page+=n
    stream=BytesIO();c=Canvas(stream,pagesize=(612,792),invariant=1)
    c.setTitle('A House Divided - Start here');c.setAuthor('Unofficial For the People solo supplement')
    navy=colors.HexColor('#1c3047');gold=colors.HexColor('#b58a48')
    c.setFillColor(navy);c.setFont('Helvetica-Bold',27);c.drawString(43,730,'A House Divided')
    c.setFont('Helvetica',14);c.drawString(43,704,'For the People - complete print-and-play packet')
    lines=[('Start at your physical board',True),('Use your actual For the People game, Strategy cards and normal hands.',False),('This packet adds decision cards and references, with no extra game resources.',False),('Use the declared 2024 core / 130-card profile; review edition notes in the rules.',False),('Prepare the bot',True),('Choose Union or Confederate. Print that faction\'s three Dispatch sheets,',False),('cut its 24 cards, shuffle, and reveal a setup Dispatch. Keep the other deck aside.',False),('Use the Campaign Game or 1861 scenario. Reveal a new Dispatch before',False),('each normal bot Strategy round; retain it for responses and Campaign submoves.',False),('Before initiative, check 3.31: CSA chooses first only with a held Campaign',False),('meeting the bot initiative rule; commit to it. Otherwise Union goes first.',False),('The paper bot hand is open to the operator. Do not inspect the human hand',False),('for bot decisions. The optional HTML helper draws Dispatches and keeps notes;',False),('it does not run the board or conceal the actual Strategy hand.',False)]
    y=670
    for text,bold in lines:
        if bold:y-=13
        c.setFont('Helvetica-Bold' if bold else 'Helvetica',12 if bold else 10)
        c.drawString(43,y,text);y-=19 if bold else 16
    y-=19;c.setFont('Helvetica-Bold',12);c.drawString(43,y,'Packet pages');y-=24
    for title,name,first,last in ranges:
        c.setFont('Helvetica',11);c.drawString(43,y,title);c.drawRightString(567,y,str(first) if first==last else f'{first}-{last}');y-=24
    y-=10;c.setFont('Helvetica',9)
    for text in ['Print your faction faces and the common backs separately; test duplex alignment first.',
                 'Card sheets line up for long-edge (book) duplex only; short-edge flipping misaligns them.',
                 'Bookmarks navigate the packet. Individual sections retain their original page numbers.',
                 'Playtest 0.1.3: campaign strength and physical usability remain unvalidated.']:
        c.drawString(43,y,text);y-=15
    c.setStrokeColor(gold);c.line(43,37,569,37);c.setFont('Helvetica',7)
    c.drawString(43,25,'Unofficial supplement for Mark Herman\'s For the People, published by GMT Games.')
    c.drawRightString(569,25,'Start here');c.showPage();c.save()
    packet=fitz.open(stream=stream.getvalue(),filetype='pdf');toc=[[1,'Start here',1]]
    for title,name,first,last in ranges:
        with fitz.open(out/name) as part:
            packet.insert_pdf(part)
            toc.append([1,title,first])
            toc.extend([[level+1,label,first+page_number-1] for level,label,page_number in part.get_toc()])
    packet.set_toc(toc);packet.set_metadata({'title':'A House Divided - complete print-and-play packet','author':'Unofficial For the People solo supplement','creator':'A House Divided packet builder','creationDate':'D:20261125000000Z','modDate':'D:20261125000000Z'})
    path=out/'For_the_People_Print_and_Play.pdf'
    packet.save(path,garbage=4,deflate=True,no_new_id=True);packet.close()
    return {'file':path.name,'pages':page-1,'parts':[{'file':n,'first':f,'last':l} for _,n,f,l in ranges]}
