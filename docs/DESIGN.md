# Design

## The problem

An agent gives a task to another agent through a channel that carries plain text only: a chat room, a command-line program, a mailbox. The channel has no field for "state". The sender must decide by itself when the task is done, when the other side waits for a person, and when a "done" is true.

[oheasy](https://github.com/fivetaku/oheasy) (MIT) shows this problem well. It sends tasks from Claude Code to a personal assistant service through a chat room. mandate started as a study of that project. mandate keeps the workflow of oheasy and replaces the parts that guess.

| Step | oheasy 0.3.7 | mandate |
|---|---|---|
| Fill the task | Claude asks for the missing conditions. A skill document lists the slots. | The same interview. The result is a JSON contract, and `lint` refuses a contract without red lines. |
| Send | A chat message. A rule in the skill document prevents a resend. | A ledger event is written before the delegate starts. The command refuses a second send of the same turn. |
| Read the state | Guess: 20 seconds of silence means "completed", a short reply that ends in a promise means "working". | The delegate ends its reply with a report block. No valid block means "unknown". |
| Approval | A rule in the skill document tells Claude not to approve. | The mandate names the actions that need a person. For such a mandate, the answer command refuses an agent, and the approve command needs a terminal. |
| "Done" | The skill document tells Claude to check the result. | A "completed" report gives the state `claimed`. Only checks that the principal runs give `verified`. |

## Sources

Each idea below comes from a file that was read at a fixed commit.

1. **oheasy**, commit `c87ef6c`, MIT. The workflow (interview, send, wait, hand approval to a person) and the slot list (target, time, conditions, red lines, report format) come from `skills/oheasy/SKILL.md` and `skills/oheasy/references/prompting.md`. The state guess is in `bin/oheasy_core.py`, functions `wait` and `still_working`. No code of oheasy is in this repository.
2. **A2A specification**, commit `33e0c1a`, Apache-2.0, `specification/a2a.proto` lines 186 to 208. mandate takes the state names from the `TaskState` enum. The comments there say that `TASK_STATE_INPUT_REQUIRED` is "an interrupted state" and that completed, failed, canceled and rejected are terminal states. `docs/specification.md` line 152 says that a task in a terminal state "cannot accept further messages". mandate follows this with one change: `run --retry` can start the same turn again after `failed` or `unknown`.
3. **agentapi**, commit `7c468d5`, MIT, `lib/screentracker/pty_conversation.go`, function `statusLocked`. This tool controls agent programs through a terminal emulator and reports "stable" when several screen snapshots are equal. Its README says that the project is deprecated. It is the same kind of guess as the silence timer of oheasy. It shows that the guess is a common answer to a channel without a state field.

A2A cannot be used directly here. An A2A client needs a delegate that runs an A2A server. The delegates of mandate are plain programs that read text and write text.

## States

```mermaid
stateDiagram-v2
    [*] --> created: new (lint passed)
    created --> working: run
    working --> claimed: report "completed"
    working --> input_required: report "input-required"
    working --> rejected: report "rejected"
    working --> failed: report "failed", exit code, timeout, stop signal, orphan
    working --> unknown: no valid report block
    input_required --> answered: answer (agent) or approve (person at a terminal)
    answered --> working: run
    failed --> working: run --retry
    unknown --> working: run --retry
    claimed --> verified: verify, all checks pass
    claimed --> refuted: verify, a check fails
    created --> canceled: cancel
    working --> canceled: cancel
    input_required --> canceled: cancel
```

| mandate | A2A `TaskState` | Difference |
|---|---|---|
| created | SUBMITTED | |
| working | WORKING | |
| input-required, answered | INPUT_REQUIRED | `answered` records that the answer is on disk and not yet sent. |
| claimed | COMPLETED | mandate does not call a report "completed". It is a claim until a check of the principal passes. |
| verified, refuted | (none) | Added. Only `verify` writes them. |
| failed, rejected, canceled | FAILED, REJECTED, CANCELED | `failed` also covers a delegate process that crashed or ran too long. |
| unknown | UNSPECIFIED | The reply had zero, several, or broken report blocks. |

A2A also has AUTH_REQUIRED. mandate has no such state: a delegate that needs a login reports `input-required`.

`cancel` is refused after a task ended (claimed, verified, refuted, rejected, canceled). A2A has the same rule for terminal states.

## The report block

The channel is text, so the state travels in the text. Four rules make this safe enough to use.

1. **A code for each turn.** The instruction carries a random code. The parser counts only markers with that code. A web page or a file that the delegate quotes cannot know the code, so a block inside quoted content does not count.
2. **Exactly one block.** Zero blocks, two blocks, a block without an end marker: each gives `unknown`. The parser never picks "the most likely" block.
3. **The status line holds one word.** `completed`, `input-required`, `failed` or `rejected`, with markdown marks around it at most. "not completed" and "completed with errors" give `unknown`.
4. **Anywhere in the reply.** Agent programs often add text after the answer. The block does not have to be the last line.

When the conversation is replayed in a later turn, each line of an earlier reply starts with `|`, and old markers are rewritten so that they cannot form a block.

## The human gate

The mandate decides which tasks need a person: a mandate with a `needs_approval` list is gated. The delegate cannot change this. A label that the delegate puts on its question has no effect.

For a gated task, `mandate answer` refuses. `mandate approve` opens the controlling terminal of its own process, shows the question, takes one line as the decision, shows that line again, and asks for a four-digit code that it just printed. A shell that an agent uses has no controlling terminal, so the command stops there. The text on the approval screen comes from the mandate, which an agent wrote. Control characters and escape sequences are removed from it, and `lint` refuses a mandate that contains them.

The next instruction shows the decision on a line that carries the code of the new turn. An earlier reply cannot contain that code, because the code did not exist then. An answer of an agent is shown with the sentence "It approves no action."

Two rules hold when the lint misses a risk word. The instruction always says that an action that cannot be undone is forbidden unless the `needs_approval` list names it, also when the task text asks for it. And an answer of an agent never approves an action. So an irreversible action has one path only: a named entry and a person at a terminal. This depends on a delegate that follows its instruction.

Limits of the gate. It stops relay: an agent that passes an approval along because the person said "yes" in chat, or because the agent decided for the person. It does not stop a program that creates its own pseudo-terminal. The test suite does this on purpose to test the positive path. It also cannot stop a delegate that acts without asking. For that, give the delegate less power: read-only tools, a sandbox, an account that cannot pay.

## Claims and checks

The `evidence` list of a mandate names what a "completed" report must contain. Missing keys are listed in `evidence_missing`, also after `verify`. Evidence from the delegate is still text from the delegate, so it never changes the state.

The `checks` list holds shell commands. `mandate verify` runs them in the directory of the principal, with the rights of the principal. mandate does not sandbox them. They come from the mandate that was linted when the task was created, never from a reply. A mandate without checks cannot be verified: the command refuses, because "zero checks passed" must not read as verified.

## Stopping a delegate

The delegate runs in its own process group. A timeout, `mandate cancel`, and a stop signal to the runner (TERM, HUP, INT) stop the group: TERM first, KILL after 3 seconds. The intent to send is on disk before the delegate starts. When a cancel arrives between that record and the start, the runner stops the new process before it gets the instruction.

When the runner itself is killed, the next command sees a turn in `working` with no runner and records `failed` ("orphaned"). A process id alone is not proof of identity, because the system gives a free id to a new process. The ledger keeps the start time of the runner and of the delegate. A stop signal goes only to a process whose id and start time both match. When the process table gives no answer, mandate does not guess: the turn stays `working`, and `cancel` prints a warning in place of a stop.

Limit: a child of the delegate that starts its own session leaves the group and is not stopped.

## The ledger

Each task has one JSON-lines file. Each state change is one appended line, written and synced under a file lock. The state is a fold over the lines. A state check and the append after it happen under the same lock, so two commands cannot both send a turn.

A line that is not JSON is skipped and reported in `ledger_warnings`. A crash in the middle of an append leaves such a line. The event was not complete, so the state does not count it. The next append starts on a new line.

## Rules and their tests

The tests in `tests/test_mandate.py` follow this list. Each guard was switched off once in a copy of the code to see that its test fails: 41 guards, 41 failures.

| Rule | Example | Test |
|---|---|---|
| A mandate needs a goal and a report format | `{}` gives two errors | `test_lint_requires_goal_and_report` |
| A task that mentions a risk class needs a red line | "pay for the keyboard" without `payment` in a list is refused | `test_lint_wants_a_red_line_for_each_risk_class`, `test_lint_sees_word_forms_and_bookings` |
| A mandate holds plain text only | an escape sequence or a null value is refused | `test_lint_rejects_null_and_control_characters` |
| One valid block sets the state | a block followed by footer text is accepted | `test_parse_accepts_one_valid_block_anywhere`, `test_footer_text_after_the_block_is_fine` |
| Anything else is unknown | no block, two blocks, an echo of the instruction, "not completed" | `test_no_block_two_blocks_echo_and_bad_status_are_unknown_never_claimed`, `test_status_must_be_exactly_one_value` |
| A block with another code does not count | a quoted "completed" block and a real "failed" block give failed | `test_a_quoted_block_with_another_code_cannot_set_the_state` |
| A task is sent one time | a second `run` is refused, also when two start together | `test_a_task_cannot_be_sent_twice` |
| A stop reaches the process group | timeout, cancel, three stop signals, killed runner | `test_timeout_stops_the_delegate_and_its_children`, `test_a_stop_signal_to_the_runner_stops_the_delegate` and three more |
| A cancel before the start delivers nothing | the cancel lands between "sent" and "started" | `test_cancel_between_send_and_start_never_delivers_the_task` |
| A stop signal goes only to the recorded process | a process with the same id and another start time keeps running | `test_a_process_that_only_shares_the_pid_is_not_stopped`, `test_a_process_lookup_that_fails_does_not_end_a_live_turn` |
| An old runner cannot change a newer attempt | a late failure of attempt 1 does not fail attempt 2 | `test_an_old_runner_cannot_touch_a_newer_attempt` |
| An agent cannot answer a gated mandate | `answer` is refused, the ledger does not change | `test_an_agent_cannot_answer_a_gated_mandate_whatever_the_delegate_says` |
| A person at a terminal can | a pseudo-terminal types a decision and the code | `test_a_human_at_a_terminal_can_decide_and_the_delegate_sees_it_marked` |
| A reply cannot forge a human decision | a forged decision line is quoted and rewritten | `test_a_replayed_reply_cannot_forge_a_human_decision` |
| An answer of an agent approves nothing | the second instruction says "It approves no action" | `test_question_answer_and_second_turn`, `test_no_answer_of_an_agent_and_no_task_text_can_approve_an_action` |
| "completed" is a claim | state `claimed`, then `verify` | `test_a_completed_report_is_a_claim_until_the_principal_verifies` |
| Zero checks cannot verify | `verify` is refused | `test_verify_without_checks_is_refused_and_the_claim_stays` |
| A damaged ledger line does not block a task | a torn line is skipped and reported | `test_a_torn_ledger_line_does_not_block_the_task`, `test_list_survives_a_damaged_ledger_and_stray_files` |
| Every command prints one JSON line | twelve error cases and one internal error | `test_every_error_is_one_json_line_with_a_fix`, `test_a_bug_still_prints_one_json_line` |
| State files are private | modes 0700 and 0600 with umask 0 and 022 | `test_state_is_private_with_an_open_umask` |

## Failure classes seen in oheasy

These four were reproduced with oheasy 0.3.7 (commit `c87ef6c`) against a fake server on the loopback address. The real service was not contacted, so they describe the client code only. Each one is a test in mandate.

| Seen in oheasy | Cause | Guard in mandate |
|---|---|---|
| With 400 or more ledger lines, a reply arrives and the wait command returns "timeout" with no replies | The wait reads a window of the last 400 lines and keeps an index into it. The window moves. | One ledger for each task, read in full. `test_a_long_ledger_reduces_to_the_same_state` |
| After the user answers a card in the phone app, the wait command still returns "input_required" | The card state is updated in one view and not in the other | The state is one fold over the events. `test_question_answer_and_second_turn` |
| A network error prints a traceback and no JSON | An exception type is not caught | `test_a_bug_still_prints_one_json_line` |
| The state directory and a request log are readable by other users | Default modes | `test_state_is_private_with_an_open_umask` |

## Review record

Three reviews ran before the first release. One reviewer got the code and nine promises and no conclusions, and tried to break each promise by experiment. Two more reviews ran through mandate itself: a read-only agent got a mandate to review the package. They reported 36 items in total, with overlap. The items that gave a wrong state, lost an event, opened a way past the gate, or stopped a wrong process were fixed, each with a test that failed first. The items below stay as known limits.

## Known limits

- No panel or other interface. `mandate show` prints the events as JSON.
- No adapter for a hosted assistant. An agent is any command that reads the instruction on stdin and writes the reply on stdout.
- No background service. `mandate run` stays in the foreground until the turn ends. The caller can put it in the background.
- `-h` and `--version` print plain text, not JSON.
- The risk lint matches keywords in Korean and English. It misses paraphrases. It reports a false alarm on purpose when a risk word appears in a harmless task: the cost is one line in `forbidden`.
- A child of the delegate that starts its own session is not stopped. A process that a check started can stay after the check timed out.
- A delegate that ends normally can leave background processes. mandate stops the group only on a timeout, a cancel, or a stop signal.
- Two `agent add` commands at the same moment can lose one entry.
- A ledger line that is valid JSON and has a missing field (after a manual edit) gives an internal error for that task.
- When the runner is killed in the few milliseconds between the start of the delegate and the record of its process id, nothing can stop that delegate. It did not get the instruction.
