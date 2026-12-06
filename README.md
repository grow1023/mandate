# mandate

Hand one task to another agent program. Get back a state you can trust: declared by the delegate, checked by you, approved by a person where the mandate says so.

**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

![mandate: Explanatory diagram, not an application screenshot](assets/hero.png)

0.1.0 · MIT

## Why use it

| | |
| --- | --- |
| The delegate declares its state | Each instruction carries a random code. The reply must hold exactly one report block with that code and one of four status words. No block, two blocks, or "not completed": the state is unknown. Nothing is guessed from silence. |
| A person approves what cannot be undone | The mandate names the actions that need approval, such as a payment. Then the answer command refuses an agent, and the approve command needs a terminal and a confirmation code. This stops relay. It is not a security boundary. |
| A claim is not a result | A "completed" report gives the state claimed. Only mandate verify, with your own shell checks, gives the state verified. A mandate without checks cannot be verified. |

## Quick start

macOS or Linux, Python 3.9 or later (run with 3.9.6 and 3.13.7), and one agent program that reads a prompt on stdin and prints its answer. The example uses the Claude Code CLI (checked with version 2.1.337). The agent program has its own cost. Type the commands in a shell. The tests run on macOS and, in CI, on Ubuntu.

```text
git clone https://github.com/grow1023/mandate.git && cd mandate
python3 -m unittest discover -s tests
bin/mandate agent add reader --card "Text only. No tools." -- claude -p --safe-mode --model haiku --tools "" --no-session-persistence
echo '{"goal": "Write one haiku about an append-only ledger.", "report": "The haiku in three lines.", "evidence": ["lines: number of lines"]}' | bin/mandate new --file - --id first-task
bin/mandate run first-task --to reader
```

The tests end with OK. The last command prints one JSON line with "state": "claimed" and the evidence that the delegate gave. The state stays claimed because this mandate has no checks.

## How it works

A command-line program and a Claude Code skill. The skill tells the principal agent how to fill a mandate. The program does what must not depend on a prompt.

![How it works: Explanatory diagram, not an application screenshot](assets/architecture.png)

### Write and send

mandate new checks the contract. mandate run records the intent, starts the agent command, and reads one report block from the reply. A second send of the same turn is refused.

### Answer or approve

When the delegate asks, the task waits. An agent can answer an ungated mandate, and that answer approves no action. For a gated mandate, only mandate approve at a terminal records a decision.

### Check the claim

A "completed" report makes the task claimed. mandate verify runs your shell checks: all pass gives verified, one failure gives refuted. The checks never come from a reply.

## Use cases

### Give a read-only review to another agent

A delegate with read-only tools gets a mandate with a report format and an evidence key for the files that it read. This repository was reviewed this way two times before the first release.

### Let an agent make a file, then test the file yourself

The mandate names the file and holds checks such as test -s report.md. The delegate claims completion. mandate verify decides.

### A task that can cost money

Put "payment" in needs_approval. The delegate must stop and ask before it pays. The agent that sent the task cannot answer for you. You decide with mandate approve in a terminal.

![The delegate declares its state: Explanatory diagram, not an application screenshot](assets/gallery-1.png)

![A person approves what cannot be undone: Explanatory diagram, not an application screenshot](assets/gallery-2.png)

![A claim is not a result: Explanatory diagram, not an application screenshot](assets/gallery-3.png)

## Limits and privacy

- mandate cannot stop a delegate that acts without asking. Give such a delegate less power: read-only tools, a sandbox, an account that cannot pay.

- The human gate stops relay from a shell without a terminal. A program that creates its own pseudo-terminal can pass. The gate is not a security boundary.

- macOS and Linux only: the program uses file locks, process groups, a controlling terminal and ps. The tests pass on macOS and, in CI, on Ubuntu. A real agent program was run as a delegate on macOS only. Windows is not supported.

- The ledger keeps each mandate, each full reply and each answer as plain text in ~/.mandate (or MANDATE_HOME), with modes 0700 and 0600. mandate itself sends nothing over the network. The agent program that you register sends the instruction to its own service.

- A mandate without a needs_approval list has no human step. The risk lint asks for a red line when the task text holds a risk word. It matches keywords in Korean and English and misses paraphrases. The rule that holds when it misses a word is in the instruction: an action that cannot be undone is forbidden unless needs_approval names it. That rule depends on a delegate that follows its instruction.

- No panel, no background service, and no adapter for a hosted assistant. An agent is any command that reads the instruction on stdin and prints the reply. Each run starts that command one time, and its cost is yours.

## Verification

- **Execution verified**: 56 tests pass with Python 3.9.6 and Python 3.13.7 on macOS. In CI they pass on Ubuntu with Python 3.9 and 3.13, and on macOS with Python 3.13.
- **Execution verified**: Each of 41 guards was switched off in a copy of the code, and each time a named test failed. Run python3 tests/check_guards.py to repeat this.
- **Execution verified**: Three flows ran with the Claude Code CLI as the delegate: question and answer, file and checks, and a gated task in which the answer and the approval of an agent were refused. The quick start above also ran from a fresh clone.
- **Documented**: One independent review and two reviews through mandate itself ran before the release. The fixed items have tests. The open items are listed as known limits.
- **Documented**: Not verified: a real agent program as the delegate on Linux, a person who types mandate approve in a real terminal window, delegates other than the Claude Code CLI, the skill in an interactive Claude Code session from the first step to the last, and the Japanese and Chinese text by a native reader.

## Next steps

Read docs/DESIGN.md for the state machine, the report block, and the limits of the human gate. Load the skill in Claude Code with claude --plugin-dir and the path of this repository. Report a defect with the exact command and the JSON line that it printed. mandate started as a study of oheasy by fivetaku (MIT). No code of oheasy is in this repository.

<details>
<summary>Source map</summary>

[JSON](docs/showcase/sources.json)

- `ev-problem`: `docs/DESIGN.md`, L3–L15 (Documented)
- `ev-sources`: `docs/DESIGN.md`, L17–L25 (Documented)
- `ev-states`: `docs/DESIGN.md`, L27–L61 (Documented)
- `ev-report-block`: `docs/DESIGN.md`, L63–L72 (Documented)
- `ev-gate-design`: `docs/DESIGN.md`, L74–L84 (Documented)
- `ev-claims`: `docs/DESIGN.md`, L86–L90 (Documented)
- `ev-stop`: `docs/DESIGN.md`, L92–L98 (Documented)
- `ev-review`: `docs/DESIGN.md`, L144–L146 (Documented)
- `ev-limits`: `docs/DESIGN.md`, L148–L159 (Documented)
- `ev-lint`: `mandate/contract.py`, L76–L107 (Execution verified)
- `ev-render`: `mandate/contract.py`, L124–L175 (Execution verified)
- `ev-parse`: `mandate/contract.py`, L182–L218 (Execution verified)
- `ev-gate-code`: `mandate/gate.py`, L14–L45 (Execution verified)
- `ev-answer-refusal`: `mandate/cli.py`, L59–L71 (Execution verified)
- `ev-run`: `mandate/runner.py`, L118–L193 (Execution verified)
- `ev-verify`: `mandate/runner.py`, L213–L237 (Execution verified)
- `ev-ledger`: `mandate/ledger.py`, L61–L106 (Execution verified)
- `ev-tests`: `tests/test_mandate.py`, L1–L5 (Execution verified)
- `ev-guards`: `tests/check_guards.py`, L2–L7 (Execution verified)
- `ev-verification`: `docs/VERIFICATION.md`, L10–L36 (Execution verified)
- `ev-not-verified`: `docs/VERIFICATION.md`, L42–L48 (Documented)
- `ev-skill`: `skills/mandate/SKILL.md`, L6–L17 (Documented)
- `ev-version`: `mandate/__init__.py`, L2–L2 (Source inspected)
- `ev-license`: `LICENSE`, L1–L3 (Source inspected)
- `ev-ci`: `docs/VERIFICATION.md`, L18–L22 (Execution verified)

- `declared-state` → `ev-parse`, `ev-report-block`, `ev-tests`
- `human-gate` → `ev-gate-code`, `ev-answer-refusal`, `ev-gate-design`
- `claim-not-result` → `ev-verify`, `ev-claims`, `ev-tests`
- `send` → `ev-lint`, `ev-run`, `ev-ledger`
- `answer` → `ev-answer-refusal`, `ev-gate-code`, `ev-render`
- `verify` → `ev-verify`, `ev-claims`, `ev-states`
- `review` → `ev-verification`, `ev-review`
- `file` → `ev-verification`, `ev-verify`
- `money` → `ev-verification`, `ev-gate-design`
- `cooperative` → `ev-gate-design`, `ev-limits`
- `gate-scope` → `ev-gate-design`
- `platform` → `ev-ci`, `ev-not-verified`
- `privacy` → `ev-ledger`
- `lint` → `ev-lint`, `ev-gate-design`
- `scope` → `ev-limits`
- `tests` → `ev-tests`, `ev-verification`, `ev-ci`
- `guards` → `ev-guards`, `ev-verification`
- `real-runs` → `ev-verification`
- `reviews` → `ev-review`, `ev-limits`
- `not-verified` → `ev-not-verified`
- `quickstart` → `ev-verification`, `ev-tests`

</details>
