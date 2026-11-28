#!/usr/bin/env python3
"""Create a deterministic development ZIP without commercial source assets."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parent / 'For_the_People_A_House_Divided_Development.zip'
excluded = {'.git', '__pycache__', '.pytest_cache', 'tmp', '.overnight.lock'}
files = []
for path in sorted(ROOT.rglob('*')):
    if not path.is_file() or any(p in excluded for p in path.relative_to(ROOT).parts):
        continue
    rel = path.relative_to(ROOT).as_posix()
    if rel.startswith('evidence/') and path.suffix.lower() in {'.png','.jpg','.jpeg','.webp'}:
        continue
    if rel.startswith('research/') and (path.suffix.lower() in {'.pdf','.png','.jpg','.jpeg'} or '_raw.' in rel or '_layout.' in rel or '_internal.' in rel or '_diff.' in rel or rel.endswith('_qa_text.txt') or rel.endswith('manifest.txt')):
        continue
    if rel in {'PACKAGE_MANIFEST.json', 'LIBRARY_IDENTITY.json'}:
        continue
    files.append((path, rel))
manifest = {r: hashlib.sha256(p.read_bytes()).hexdigest() for p,r in files}
manifest_bytes = (json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
with zipfile.ZipFile(OUTPUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for path, rel in files:
        info=zipfile.ZipInfo('for-the-people/'+rel,date_time=(2026,11,25,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,path.read_bytes())
    info=zipfile.ZipInfo('for-the-people/PACKAGE_MANIFEST.json',date_time=(2026,11,25,0,0,0))
    info.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(info,manifest_bytes)
print(json.dumps({'path':str(OUTPUT),'files':len(files)+1,'bytes':OUTPUT.stat().st_size,'sha256':hashlib.sha256(OUTPUT.read_bytes()).hexdigest()}))
