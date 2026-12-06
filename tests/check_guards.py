#!/usr/bin/env python3
"""Switch each guard off in a copy of the code and see that its test fails.

A test that still passes without its guard does not test the guard.
tests/guards.json lists, for each guard, the line to change and the test that must fail.
Run: python3 tests/check_guards.py     Exit 0: every guard has a failing test.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(job):
    tmp, number, g = job
    copy = os.path.join(tmp, str(number))
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "assets", "docs", ".github"))
    path = os.path.join(copy, g["file"])
    with open(path, encoding="utf-8") as f:
        source = f.read()
    if g["old"] not in source:
        return g["name"], "the code changed: update tests/guards.json"
    with open(path, "w", encoding="utf-8") as f:
        f.write(source.replace(g["old"], g["new"], 1))
    run = subprocess.run([sys.executable, "-m", "unittest", "tests.test_mandate." + g["test"]], cwd=copy,
                         capture_output=True, start_new_session=True, timeout=600)
    shutil.rmtree(copy, ignore_errors=True)
    return g["name"], None if run.returncode else "the test %s still passes without the guard" % g["test"]


def main():
    with open(os.path.join(ROOT, "tests", "guards.json"), encoding="utf-8") as f:
        guards = json.load(f)
    with tempfile.TemporaryDirectory(prefix="mandate-guards-") as tmp:
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(check, [(tmp, n, g) for n, g in enumerate(guards)]))
    missed = [[name, why] for name, why in results if why]
    print(json.dumps({"ok": not missed, "guards": len(guards), "caught": len(guards) - len(missed), "missed": missed}))
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
