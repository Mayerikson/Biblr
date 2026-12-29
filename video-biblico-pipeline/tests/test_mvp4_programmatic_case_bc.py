"""Offline plan and negative launch checks; no encoding or external calls."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from labs.mvp4 import programmatic_case_bc as bc

class TestCaseBC(unittest.TestCase):
    def test_all_frames_and_continuity(self):
        plan=bc.validate()
        self.assertEqual(plan['frames_planned'],480)
        self.assertEqual(bc.case_b(0)['pot'],bc.BASE['pot'])
        self.assertEqual(bc.case_b(239)['grip'],bc.case_c(0)['grip'])
        self.assertEqual(bc.case_c(239)['pot'],bc.BASE['pot'])
    def test_alternating_speakers(self):
        self.assertEqual(bc.case_b(40)['speaker'],'leo')
        self.assertIsNone(bc.case_b(96)['speaker'])
        self.assertEqual(bc.case_b(130)['speaker'],'maya')
        self.assertIsNone(bc.case_b(200)['speaker'])
    def test_contact_before_light(self):
        self.assertEqual(bc.case_c(bc.CONTACT)['grip'],bc.SWITCH)
        self.assertFalse(bc.case_c(bc.LIGHT_START-1)['lamp_on'])
        self.assertTrue(bc.case_c(bc.LIGHT_START)['lamp_on'])
        self.assertEqual(bc.case_c(239)['lamp_intensity'],1)
    def test_detail_then_wide(self):
        self.assertEqual(bc.case_c(123)['camera'],'wide')
        self.assertEqual(bc.case_c(124)['camera'],'detail')
        self.assertEqual(bc.case_c(192)['camera'],'wide')
    def test_preflight_does_not_encode(self):
        with patch.object(sys,'argv',['programmatic_case_bc','--preflight']),patch.object(bc,'render_scene',side_effect=AssertionError('render forbidden')),contextlib.redirect_stdout(io.StringIO()) as s:
            bc.main()
        self.assertEqual(json.loads(s.getvalue())['frames_planned'],480)
    def test_invalid_a_stops_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'bad.mp4';a.write_bytes(b'wrong')
            out=Path(tmp)/'output'
            with patch.object(sys,'argv',['bc','--execute-once','--input-a',str(a),'--output',str(out)]):
                with self.assertRaisesRegex(ValueError,'exact preserved P2'):
                    bc.main()
            self.assertFalse(out.exists())

if __name__=='__main__':unittest.main()
