"""Independent packet index/contents review; not a replacement for visual review."""
import hashlib,json,re,sys
from pathlib import Path
import fitz
root=Path(__file__).resolve().parents[1]
path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'output/For_the_People_Print_and_Play.pdf'
doc=fitz.open(path);out=path.parent
components=[('Bot rules','For_the_People_Bot_Rules.pdf'),('Union Dispatches','For_the_People_Union_Dispatches.pdf'),('Confederate Dispatches','For_the_People_Confederate_Dispatches.pdf'),('Quick reference','For_the_People_Quick_Reference.pdf'),('Battle prospect aid','For_the_People_Battle_Aid.pdf'),('Event guide','For_the_People_Event_Guide.pdf')]
checks=[];ranges=[];nextpage=2;expected_toc=[[1,'Start here',1]];cover=doc[0].get_text()
def check(name,test):
 checks.append({'name':name,'passed':bool(test)})
 assert test,name
for title,name in components:
 with fitz.open(out/name) as part: count=len(part)
 last=nextpage+count-1
 ranges.append({'title':title,'pages':count,'first':nextpage,'last':last})
 expected_toc.append([1,title,nextpage]);printed=str(nextpage) if nextpage==last else f'{nextpage}-{last}'
 check(title+' cover packet-page range',printed in cover)
 if title in ['Union Dispatches','Confederate Dispatches']:
  side='USA' if title.startswith('Union') else 'CSA'
  text='\n'.join(doc[p].get_text() for p in range(nextpage-1,last))
  ids=re.findall(r'\b'+side+r'-\d{2}\b',text)
  check(side+' contains exactly24 unique numbered cards',len(ids)==24 and set(ids)=={f'{side}-{i:02d}' for i in range(1,25)})
 nextpage=last+1
check('total page count matches cover plus six components',len(doc)==nextpage-1)
check('bookmarks match actual section starts',doc.get_toc()==expected_toc)
for name,text in [('physical game','Use your actual For the People game'),('normal hands','Strategy cards and normal hands'),('no extra resources','no extra game resources'),('130-card profile','2024 core / 130-card profile'),('24cards faction','cut its 24 cards'),('setup reveal','reveal a setup Dispatch'),('normal reveal','each normal bot Strategy round'),('open bot hand','paper bot hand is open'),('human hand boundary','Do not inspect the human hand'),('helper limit','does not run the board or conceal'),('section page number warning','retain their original page numbers')]:
 check(name,text in cover)
report={'scope':'Independent packet cover/index/numbered-card checks; component pixel/text parity checked separately by root','artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'page_count':len(doc),'components':ranges,'passed':len(checks),'total':len(checks),'checks':checks,'physical_trials':0,'browser_trials':0}
print(json.dumps(report,indent=2))
