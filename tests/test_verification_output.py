"""Keep verification receipts separate and detect even identical tracked rewrites."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
spec=importlib.util.spec_from_file_location('current_verifier',SCRIPTS/'verify.py')
verifier=importlib.util.module_from_spec(spec);spec.loader.exec_module(verifier)

class VerificationOutput(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.record=self.root/'evidence/published.json'
        self.record.parent.mkdir();self.record.write_text('{"retained": true}\n')
        subprocess.run(['git','init','-q',str(self.root)],check=True)
        subprocess.run(['git','add','evidence/published.json'],cwd=self.root,check=True)
        self.addCleanup(patch.stopall);patch.object(verifier,'ROOT',self.root).start()

    def test_rejects_a_destination_containing_committed_evidence(self):
        original=self.record.read_bytes()
        with self.assertRaisesRegex(ValueError,'must not contain tracked files'):
            verifier.validate_output(self.root/'evidence')
        self.assertEqual(original,self.record.read_bytes())

    def test_child_receipts_follow_the_untracked_output_directory(self):
        output=verifier.validate_output(self.root/'tmp/results');output.mkdir(parents=True)
        patch.object(verifier,'EVIDENCE',output).start();before=verifier.tracked_snapshot()
        verifier.run([sys.executable,'-c',"import os,pathlib; pathlib.Path(os.environ['FTP_VERIFY_OUTPUT'],'child.json').write_text('fresh')"],'child.txt')
        self.assertEqual((output/'child.json').read_text(),'fresh')
        self.assertEqual(verifier.unchanged_tracked_files(before)['tracked_files_changed'],0)

    def test_detects_a_probe_replacing_an_evidence_record(self):
        before=verifier.tracked_snapshot();self.record.write_text('{"retained": false}\n')
        with self.assertRaisesRegex(RuntimeError,'evidence/published.json'):verifier.unchanged_tracked_files(before)

    def test_identical_bytes_do_not_hide_a_rewrite(self):
        before=verifier.tracked_snapshot();stamp=self.record.stat()
        self.record.write_bytes(self.record.read_bytes())
        os.utime(self.record,ns=(stamp.st_atime_ns,stamp.st_mtime_ns+10000000))
        with self.assertRaisesRegex(RuntimeError,'evidence/published.json'):verifier.unchanged_tracked_files(before)
