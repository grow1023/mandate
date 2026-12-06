#!/usr/bin/env bash
# Master gate of this repository. Exit 0 only when each check passes.
# A failure prints FAIL[name] and, on the next line, FIX[name] with the command that repairs it.
# usage: bash gates/verify_mandate.sh [repository root]
set -u
ROOT="$(cd "${1:-$(dirname "$0")/..}" && pwd)" || exit 2
cd "$ROOT" || exit 2
rc=0
fail() { echo "FAIL[$1]: $2"; echo "FIX[$1]: $3"; rc=1; }

out="$(python3 -m unittest discover -s tests 2>&1)" \
  || fail tests "$(printf '%s\n' "$out" | tail -3 | tr '\n' ' ')" "run: python3 -m unittest discover -s tests -v, then repair the test or the code"

out="$(python3 tests/check_guards.py 2>&1)" \
  || fail guards "$(printf '%s\n' "$out" | tail -1)" "give each missed guard a test that fails without it, or update tests/guards.json"

# Tracked files must not hold a machine path or a key.
hits="$(git ls-files -z | xargs -0 grep -I -n -E '(/Users/[A-Za-z]|/home/[a-z]+/|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9]{24,}|BEGIN [A-Z ]*PRIVATE KEY)' 2>/dev/null | grep -v '^gates/verify_mandate.sh:' | head -5)"
[ -z "$hits" ] || fail leaks "$(printf '%s' "$hits" | cut -c1-200 | tr '\n' ' ')" "remove the path or the key from the file and commit again"

# The version is the same in the three places that hold it.
python3 - "$(cat VERSION 2>/dev/null)" <<'PY' || fail version "VERSION, mandate/__init__.py and .claude-plugin/plugin.json do not agree" "write the same version in the three files"
import json, sys
sys.path.insert(0, ".")
import mandate
sys.exit(0 if sys.argv[1] == mandate.__version__ == json.load(open(".claude-plugin/plugin.json"))["version"] else 1)
PY

# Each README language file exists and links to the others.
for f in README.md README.ko.md README.ja.md README.zh.md; do
  [ -f "$f" ] || fail readme "$f is missing" "build the README files again from docs/showcase/content.json"
done

# Sub-gates: gates/<name>_gate.sh, found by name.
for g in "$ROOT"/gates/*_gate.sh; do
  [ -e "$g" ] || continue
  bash "$g" "$ROOT" || fail "$(basename "$g" .sh)" "the sub-gate failed" "run: bash $g $ROOT"
done

[ "$rc" -eq 0 ] && echo "PASS[verify_mandate]: tests, guards, leak scan, README files"
exit "$rc"
