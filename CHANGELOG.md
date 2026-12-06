# Changelog

## 0.1.0 (2026-12-06)

First version.

- `lint`, `new`: a mandate is a JSON contract. A task that mentions a risk class without a red line is refused.
- `run`: one turn with a delegate command. The state comes from one report block that carries the code of the turn.
- `answer`, `approve`: an agent can answer an ungated task. A gated task needs a person at a terminal.
- `verify`: only checks that the principal runs give the state `verified`.
- `cancel`, `status`, `show`, `list`, `agent add`, `agent list`.
- A stop (timeout, cancel, TERM, HUP, INT) reaches the process group of the delegate. A stop signal goes only to a process whose id and start time match the ledger.
- 56 tests on Python 3.9 and 3.13. Each of 41 guards was switched off once to see that a test fails.
