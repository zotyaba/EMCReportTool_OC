# -*- coding: utf-8 -*-
"""Python 3.8 kompatibilitás és külső csomagok tiltásának ellenőrzése."""
from __future__ import annotations

import ast
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED_EXTRA = {"emc_analyzer", "tests", "tools", "make_sample_docx", "gui_smoke"}
FORBIDDEN_MODULES = {
    "openpyxl", "PIL", "docx", "lxml", "pandas", "numpy", "matplotlib",
    "reportlab", "pytest", "click", "yaml", "requests",
}
NOT_IN_38 = {"zoneinfo", "graphlib", "tomllib", "tkinter.ttk"}


def source_files():
    for base in ("emc_analyzer", "tests", "tools"):
        directory = os.path.join(ROOT, base)
        for root, _dirs, files in os.walk(directory):
            for name in files:
                if name.endswith(".py"):
                    yield os.path.join(root, name)


class CompatTests(unittest.TestCase):
    def test_no_forbidden_syntax(self):
        problems = []
        for path in source_files():
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            tree = ast.parse(source, filename=path)
            for node in ast.walk(tree):
                if hasattr(ast, "Match") and isinstance(node, ast.Match):
                    problems.append("%s: match utasítás" % path)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr in ("removeprefix", "removesuffix"):
                        problems.append("%s: %s" % (path, node.func.attr))
                    if node.func.attr == "cache" and getattr(node.func.value, "id", "") == "functools":
                        problems.append("%s: functools.cache" % path)
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "zip":
                    if any(kw.arg == "strict" for kw in node.keywords):
                        problems.append("%s: zip(strict=)" % path)
                if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
                    if node.value.id in ("list", "dict", "set", "tuple"):
                        problems.append("%s: futásidejű %s[...] generikus" %
                                        (path, node.value.id))
                annotation = None
                if isinstance(node, ast.arg):
                    annotation = node.annotation
                elif isinstance(node, (ast.AnnAssign,)):
                    annotation = node.annotation
                if annotation is not None:
                    for sub in ast.walk(annotation):
                        if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.BitOr):
                            problems.append("%s: PEP 604 (X | Y) annotáció" % path)
                        if isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name):
                            if sub.value.id in ("list", "dict", "set", "tuple"):
                                problems.append("%s: %s[...] annotáció" %
                                                (path, sub.value.id))
        self.assertEqual(problems, [], "\n".join(problems))

    def test_imports_are_stdlib(self):
        problems = []
        stdlib = getattr(sys, "stdlib_module_names", set())
        for path in source_files():
            with open(path, "r", encoding="utf-8") as handle:
                tree = ast.parse(handle.read(), filename=path)
            for node in ast.walk(tree):
                modules = []
                if isinstance(node, ast.Import):
                    modules = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    modules = [node.module.split(".")[0]]
                for module in modules:
                    if module in ALLOWED_EXTRA or module in ("__future__",):
                        continue
                    if module in FORBIDDEN_MODULES:
                        problems.append("%s: tiltott csomag: %s" % (path, module))
                    elif stdlib and module not in stdlib:
                        problems.append("%s: nem stdlib import: %s" % (path, module))
                    if module in NOT_IN_38 and module != "tkinter.ttk":
                        problems.append("%s: Python 3.8-ban nem elérhető: %s" %
                                        (path, module))
        self.assertEqual(problems, [], "\n".join(problems))

    def test_no_todo_markers(self):
        problems = []
        for path in source_files():
            if path.endswith("test_py38_compat.py"):
                continue
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            for marker in ("TODO", "FIXME", "XXX"):
                if marker in text:
                    problems.append("%s: %s" % (path, marker))
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
