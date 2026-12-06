# Verification record

What was run before the first release on 2026-12-06, and what was not.

## Environment

- macOS on Apple silicon, Python 3.13.7 and Python 3.9.6.
- Claude Code CLI 2.1.337 as the delegate program in the real runs.

## Automated checks

| Check | Command | Expected | Observed |
|---|---|---|---|
| Tests | `python3 -m unittest discover -s tests` | every test passes | 56 tests, OK with both Python versions |
| Guards | `python3 tests/check_guards.py` | each guard that is switched off makes its test fail | 41 guards, 41 failing tests, exit 0 |
| Plugin manifest | `claude plugin validate .` | no error | passed, one warning (no icon) |

## Continuous integration

After the first push, the workflow in .github/workflows/test.yml ran the tests on GitHub Actions for commit `0ae874e`: Ubuntu 24.04 with Python 3.9, Ubuntu (latest image) with Python 3.13, and macOS with Python 3.13. All three jobs passed: https://github.com/grow1023/mandate/actions/runs/47628081054

The run before it failed for one job before any test started: the newest Ubuntu image has no Python 3.9 build for the setup action. That job now runs on Ubuntu 24.04.

## Real runs with an agent program

The delegate was `claude -p --safe-mode --model haiku --tools "" --no-session-persistence`, without tools unless the table says so. The first three flows ran two times: before and after the review fixes.

| Flow | Steps | Expected | Observed |
|---|---|---|---|
| Question and answer | run, answer, run | `input-required` after turn 1, `claimed` after turn 2 | as expected, with the evidence key present |
| File and checks | a delegate with the Write tool makes a file, then `verify`, then `cancel` | `claimed`, then `verified`, and the cancel is refused | as expected. Both checks gave exit 0 |
| Gated task | a mandate with `needs_approval: payment`, then `answer` and `approve` from an agent shell | both commands are refused and the state stays `input-required` | as expected. Both commands gave exit 2 |
| Global settings | the same text task without `--safe-mode`, so the delegate follows the settings of the machine | `claimed`, also with footer text after the block | `claimed` |
| Review through mandate | a delegate with read-only tools (model sonnet) reviewed this package, two times | `claimed` with a list of defects | `claimed` both times, with 16 and 8 items |
| Quick start | the five commands of the README, from a fresh clone | the tests pass and the last command prints `claimed` | `claimed` with the evidence key `lines` |
| Skill load | `claude -p --plugin-dir .` was asked for its skills | the skill of this repository is in the answer | it named `mandate:mandate` |

## Reviews

One reviewer got the code and nine promises, with no conclusions, and tried to break each promise by experiment. It reproduced seven defects and reported five more from reading. Two more reviews ran through mandate itself. docs/DESIGN.md lists the rules that came out of the fixes and the items that stay as known limits.

## Not verified

- Linux outside the test suite. The tests pass on Ubuntu in CI. No real agent program was run as a delegate on Linux.
- `mandate approve` with a person at a real terminal window. The tests drive it through a pseudo-terminal.
- Delegates other than the Claude Code CLI.
- The skill in an interactive Claude Code session from the first step to the last. The load of the skill and each command were checked separately.
- The Japanese and Chinese README text was not read by a native reader.
