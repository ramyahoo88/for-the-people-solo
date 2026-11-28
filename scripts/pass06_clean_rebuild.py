#!/usr/bin/env python3
"""Validate packaged-source reproducibility in an isolated extraction.

Same implementation and environment, independent working tree; not a second
rules engine. Commercial originals and transient research are unavailable.
"""
from pathlib import Path
import tempfile,zipfile,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]

def main():
    archive=ROOT.parent/'For_the_People_A_House_Divided_Development.zip'
    report_dir=ROOT/(sys.argv[1] if len(sys.argv)>1 else 'evidence/pass06')
    report_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ftp-clean-',dir=ROOT/'tmp') as directory:
        with zipfile.ZipFile(archive) as z:
            manifest=json.loads(z.read('for-the-people/PACKAGE_MANIFEST.json'))
            for name,digest in manifest.items():
                assert hashlib.sha256(z.read('for-the-people/'+name)).hexdigest()==digest,name
            z.extractall(directory)
        clean=Path(directory)/'for-the-people'
        assert not (clean/'research/module_card_text_internal.json').exists()
        assert not list((clean/'research').glob('*.pdf'))
        #The expanded 711-method suite alone takes roughly80seconds here.
        #Allow the complete artifact/replay checks their own execution time.
        result=subprocess.run([sys.executable,str(clean/'scripts/verify.py')],cwd=clean,text=True,capture_output=True,timeout=300)
        (report_dir/'clean_rebuild_output.txt').write_text(result.stdout+result.stderr)
        #Keep the actual isolated unit log, not just its count in the summary.
        #The temporary extraction is removed when this helper exits.
        unit_log=clean/'evidence/unit_test_output.txt'
        if unit_log.exists():
            (report_dir/'clean_unit_test_output.txt').write_bytes(unit_log.read_bytes())
        if result.returncode:
            failed={f.name:f.read_text() for f in (clean/'evidence').glob('*output.txt') if 'Traceback' in f.read_text()}
            (report_dir/'clean_rebuild_failed_sublogs.json').write_text(json.dumps(failed,indent=2)+'\n')
            raise RuntimeError('Clean verification failed; see retained log')
        verified=json.loads(result.stdout)
        receipt={'scope':'Isolated extraction of packaged source, same runtime and implementation; no commercial original rules/maps/transcripts; not an independent rules engine','candidate_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'manifest_files_validated':len(manifest),'verification_passed':True,'full_campaigns':verified['full_campaigns'],'checks':verified['checks'],'source_hashes':verified['source_hashes'],'limits':['Final archive also includes this later receipt; candidate code and player artifacts remain unchanged','Not a different machine/runtime or second implementation','No browser/physical/strength result']}
        (report_dir/'clean_rebuild.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps({k:v for k,v in receipt.items() if k not in ('checks','source_hashes')}))
if __name__=='__main__':main()
