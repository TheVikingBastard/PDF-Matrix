# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from test_fixture import sample
import engine as e
from test_exports import fixture

class SaveTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'Wniosek Łódź.pdf'
        self.field=e.Field(0,40,220,12,'Wpis testowy')
        self.original=sample()
        self.path.write_bytes(self.original)

    def test_edit_signed_in_place(self):
        raw=fixture('noflags')
        self.path.write_bytes(raw)
        for n in range(2):
            new=e.snapshot(raw,[self.field._replace(y=220+n*20)],consent=True)
            self.assertTrue(new.startswith(raw))
            with self.assertRaises(ValueError):e.save_original(self.path,raw,new)
            self.assertEqual(self.path.read_bytes(),raw)
            e.save_original(self.path,raw,new,consent=True)
            self.assertEqual(list(self.root.iterdir()),[self.path])
            raw=self.path.read_bytes()
            with e.load(raw) as d:
                self.assertEqual(d.reader98_report.signatures,1)
                self.assertTrue(d.reader98_report.later_data)
                self.assertEqual(d[0].get_text().count('Wpis testowy'),n+1)
    def test_noop(self):
        with patch.object(e.os,'replace') as replace:
            e.save_original(self.path,self.original,self.original)
            replace.assert_not_called()
    def test_normal(self):
        result=e.snapshot(self.original,[self.field])
        e.save_original(self.path,self.original,result)
        self.assertEqual(self.path.read_bytes(),result)
        self.assertEqual(list(self.root.iterdir()),[self.path])
    def test_disk_change(self):
        other=e.extract(self.original,'1')
        result=e.snapshot(self.original,[self.field])
        self.path.write_bytes(other)
        with self.assertRaises(e.FileChanged):e.save_original(self.path,self.original,result)
        self.assertEqual(self.path.read_bytes(),other)
        self.assertEqual(list(self.root.iterdir()),[self.path])
        self.path.unlink()
        with self.assertRaises(e.FileChanged):e.save_original(self.path,self.original,result)
        self.assertFalse(list(self.root.iterdir()))
    def test_denied(self):
        result=e.snapshot(self.original,[self.field])
        with patch.object(e.os,'replace',side_effect=PermissionError()):
            with self.assertRaises(PermissionError):e.save_original(self.path,self.original,result)
        self.assertEqual(self.path.read_bytes(),self.original)
        self.assertEqual(list(self.root.iterdir()),[self.path])
    def test_merge_and_extract(self):
        raw=fixture('noflags')
        with self.assertRaises(InterruptedError):e.merge([raw,self.original],approve=lambda *args:False)
        with e.load(e.merge([raw,self.original],approve=lambda *args:True)) as d:
            self.assertEqual(len(d),3)
        with e.load(e.extract(raw,'1',consent=True)) as d:self.assertEqual(len(d),1)

if __name__=='__main__':unittest.main()
