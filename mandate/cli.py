"""Command line. Each command prints one JSON line. Exit 0: done. Exit 1: failed. Exit 2: a guard refused, see "fix".

Two exceptions: -h and --version print plain text for a person.
"""
import argparse
import json
import sys

from . import __version__, contract, gate, runner
from .ledger import NAME, Refused, agents, new_id, reduce, save_agents, task, task_ids


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("bad command line: " + message, "run: mandate -h")


def _mandate(a):
    try:
        raw = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
        m = json.loads(raw)
    except OSError as e:
        raise Refused("the mandate file cannot be read: %s" % e, "give the path of a JSON file, or - for stdin")
    except ValueError as e:
        raise Refused("the mandate is not JSON: %s" % e, "repair the JSON syntax")
    return m, contract.lint(m)


def _lint_error(errs):
    return 2, {"ok": False, "problem": "the mandate did not pass lint", "errors": errs, "fix": errs[0]["fix"]}


def c_lint(a):
    m, errs = _mandate(a)
    return _lint_error(errs) if errs else (0, {"ok": True, "human_gate": contract.human_gate(m)})


def c_new(a):
    m, errs = _mandate(a)
    if errs:
        return _lint_error(errs)
    tid = a.id or new_id()
    with task(tid, create=True) as (events, append):
        append("created", id=tid, mandate=m)
        return 0, runner.view(tid, events)


def c_agent(a):
    data = agents()
    if a.action == "list":
        return 0, {"ok": True, "agents": data}
    if not a.argv or not NAME.fullmatch(a.name or ""):
        raise Refused("agent add needs a plain name (a-z, 0-9, - and _) and a command", "mandate agent add <name> -- <command> [args...]")
    data[a.name] = {"argv": a.argv, "timeout": a.timeout, "card": contract.clean(a.card or ""), "cwd": a.cwd or ""}
    save_agents(data)
    return 0, {"ok": True, "agent": a.name, "argv": a.argv}


def c_answer(a):
    text = contract.clean(" ".join(a.text)).strip()
    if not text:
        raise Refused("the answer is empty", "mandate answer <id> <text>")
    with task(a.id) as (events, append):
        s = reduce(events)
        if s["state"] != "input-required":
            raise Refused("the task is %s, not input-required" % s["state"], runner.hint(a.id, s))
        if contract.human_gate(s["mandate"]):
            raise Refused("this mandate names actions that need a human approval, so an agent cannot answer for the human",
                          "show the question to the human. The human runs in a terminal: mandate approve %s" % a.id)
        append("answered", turn=s["turn"], text=text, by="agent")
        return 0, runner.view(a.id, events)


def c_approve(a):
    with task(a.id) as (events, _):
        s = reduce(events)
    if s["state"] != "input-required":
        raise Refused("the task is %s, not input-required" % s["state"], runner.hint(a.id, s))
    r = s["report"]
    lines = ["mandate %s, turn %d. The delegate '%s' asks:" % (a.id, s["turn"], s["agent"]), "", r["question"]]
    lines += ["  %d. %s" % (i, o) for i, o in enumerate(r.get("options") or [], 1)]
    lines += ["", "Task: " + s["mandate"]["goal"], "Needs your approval: " + "; ".join(s["mandate"].get("needs_approval") or ["(nothing named)"])]
    text = gate.ask(lines)
    with task(a.id) as (events, append):
        now = reduce(events)
        if now["state"] != "input-required" or now["turn"] != s["turn"]:
            raise Refused("the task changed while you decided", "run: mandate status %s" % a.id)
        append("answered", turn=s["turn"], text=text, by="human-tty")
        return 0, runner.view(a.id, events)


def c_show(a):
    with task(a.id) as (events, _):
        return 0, {"ok": True, "id": a.id, "events": events}


def c_list(a):
    rows = []
    for tid in task_ids():
        try:
            s = reduce(runner.settle(tid))
            rows.append({"id": tid, "state": s["state"], "turn": s["turn"], "agent": s["agent"], "goal": s["mandate"].get("goal", "")[:80]})
        except Refused as e:  # one damaged ledger must not hide the other tasks
            rows.append({"id": tid, "state": "unreadable", "problem": e.problem})
    return 0, {"ok": True, "tasks": rows}


def main(argv=None):
    try:
        p = Parser(prog="mandate", description="Hand one task to another agent. Get back a state that you can trust.")
        p.add_argument("--version", action="version", version=__version__)
        sub = p.add_subparsers(dest="cmd")
        for name in ("lint", "new"):
            x = sub.add_parser(name)
            x.add_argument("--file", required=True, help="mandate JSON file, or - for stdin")
            if name == "new":
                x.add_argument("--id")
        x = sub.add_parser("run")
        x.add_argument("id")
        x.add_argument("--to")
        x.add_argument("--retry", action="store_true")
        x.add_argument("--timeout", type=int)
        x = sub.add_parser("answer")
        x.add_argument("id")
        x.add_argument("text", nargs="+")
        for name in ("approve", "verify", "cancel", "status", "show"):
            sub.add_parser(name).add_argument("id")
        sub.add_parser("list")
        x = sub.add_parser("agent")
        x.add_argument("action", choices=("add", "list"))
        x.add_argument("name", nargs="?")
        x.add_argument("--timeout", type=int, default=900)
        x.add_argument("--card", help="what this agent can and cannot do")
        x.add_argument("--cwd", help="directory where the agent command runs")
        argv = list(sys.argv[1:] if argv is None else argv)
        command = []
        if argv[:1] == ["agent"] and "--" in argv:  # everything after -- is the command of the agent
            cut = argv.index("--")
            argv, command = argv[:cut], argv[cut + 1:]
        a = p.parse_args(argv)
        a.argv = command
        if a.cmd == "run":
            code, o = runner.run_turn(a.id, a.to, a.retry, a.timeout)
        elif a.cmd == "verify":
            code, o = runner.verify(a.id)
        elif a.cmd == "cancel":
            code, o = runner.cancel(a.id)
        elif a.cmd == "status":
            code, o = 0, runner.view(a.id, runner.settle(a.id))
        elif a.cmd in ("lint", "new", "agent", "answer", "approve", "show", "list"):
            code, o = globals()["c_" + a.cmd](a)
        else:
            raise Refused("no command", "run: mandate -h")
    except Refused as e:
        code, o = 2, {"ok": False, "problem": e.problem, "fix": e.fix}
    except KeyboardInterrupt:
        code, o = 130, {"ok": False, "problem": "interrupted by a stop signal", "fix": "run: mandate list"}
    except Exception as e:  # the one-JSON-line promise holds for bugs too
        code, o = 1, {"ok": False, "problem": "internal error: %s: %s" % (type(e).__name__, e), "fix": "report this with the command that you ran"}
    print(json.dumps(o, ensure_ascii=False))
    return code
