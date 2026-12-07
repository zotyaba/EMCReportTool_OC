# -*- coding: utf-8 -*-
"""GUI füstteszt futtatása külön folyamatban, időkorláttal."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(sys.platform == "win32" or os.environ.get("DISPLAY"),
                     "Nincs kijelző a GUI teszthez.")
class GuiSmokeTest(unittest.TestCase):
    def test_smoke(self):
        tmp = tempfile.mkdtemp(prefix="emc_gui_test_")
        try:
            sys.path.insert(0, ROOT)
            from make_sample_docx import make_sample_batch
            sample = make_sample_batch(tmp)[0]
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.run(
                [sys.executable, os.path.join(ROOT, "tests", "gui_smoke.py"), sample],
                cwd=ROOT, capture_output=True, text=True, timeout=120, env=env)
            output = (proc.stdout or "") + (proc.stderr or "")
            self.assertEqual(proc.returncode, 0, output)
            self.assertIn("OK", proc.stdout or "")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
