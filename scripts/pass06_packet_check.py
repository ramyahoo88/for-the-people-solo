#!/usr/bin/env python3
"""Compare assembled packet pages to six original PDFs, without changing either."""
from pathlib import Path
import fitz,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from build_packet import PARTS

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    path=ROOT/'output/For_the_People_Print_and_Play.pdf';packet=fitz.open(path)
    index=1;rows=[];expected_toc=[[1,'Start here',1]]
    for title,name in PARTS:
      expected_toc.append([1,title,index+1]);original=fitz.open(ROOT/'output'/name)
      for i,p in enumerate(original):
        q=packet[index]
        assert p.rect==q.rect and p.get_text()==q.get_text(),(name,i)
        a=p.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
        b=q.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
        assert a.samples==b.samples,(name,i,'render')
        rows.append({'component':name,'original_page':i+1,'packet_page':index+1,'render_sha256':hashlib.sha256(a.samples).hexdigest()})
        index+=1
      original.close()
    assert len(packet)==index and packet.get_toc()==expected_toc
    receipt={'scope':'Exact text, page geometry and72dpiRGBpixel parity of every copied page, plus bookmarks/count; cover visually reviewed separately','packet_sha256':sha(path),'packet_pages':len(packet),'copied_pages_compared':len(rows),'bookmarks_match':True,'rows':rows,'source_hashes':{n:sha(ROOT/'output'/n) for _,n in PARTS}}
    (ROOT/'evidence/pass06/packet_parity.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ('rows','source_hashes')}))
if __name__=='__main__':main()
