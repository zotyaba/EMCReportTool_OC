# -*- coding: utf-8 -*-
"""Könyvjelző-beszúrás teszt."""
from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from emc_analyzer.bookmarks import add_bookmarks
from emc_analyzer.docx_parser import W, parse_docx
from make_sample_docx import make_sample_batch


class BookmarkInsertTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="emc_bm_")
        self.src = make_sample_batch(self.tmp)[0]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _hash(self, path):
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()

    def test_copy_and_parse(self):
        before = self._hash(self.src)
        out = add_bookmarks(self.src)
        self.assertTrue(os.path.exists(out))
        self.assertTrue(out.endswith("_konyvjelzos.docx"))
        self.assertEqual(before, self._hash(self.src))
        with zipfile.ZipFile(out) as zf:
            self.assertIsNone(zf.testzip())
            document = ET.fromstring(zf.read("word/document.xml"))
            names = [b.get(W + "name") for b in document.iter(W + "bookmarkStart")]
            self.assertTrue(any(name.startswith("EMC_P") for name in names))
            self.assertEqual(len(names), len(set(names)))
        original = parse_docx(self.src)
        copy = parse_docx(out)
        self.assertEqual(len(original.measurements), len(copy.measurements))
        self.assertEqual(len(original.chapters), len(copy.chapters))

    def test_custom_output(self):
        out = os.path.join(self.tmp, "custom.docx")
        result = add_bookmarks(self.src, out_path=out)
        self.assertEqual(result, out)
        self.assertTrue(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
