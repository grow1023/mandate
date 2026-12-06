"""Run one turn of a task with a delegate command, cancel it, and run the checks of the principal."""
import os
import secrets
import signal
import subprocess
import time

from . import contract
from .ledger import Refused, agents, history, reduce, task

REPLY_IN_OUTPUT = 20000  # characters of the reply that a command prints. The ledger keeps the full reply.
STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
ENDED = ("claimed", "verified", "refuted", "rejected", "canceled")


def born(pid):
    """The start time of a process, as text. It tells a process from a later one that got the same pid.

    "" means that no such process exists. None means that the answer is not known.
    """
    try:
        p = subprocess.run(["ps", "-o", "lstart=", "-p", str(int(pid))], capture_output=True, timeout=5,
                           env={"LC_ALL": "C", "PATH": os.environ.get("PATH", "/bin:/usr/bin")})
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return None
    out = p.stdout.decode("utf-8", "replace").strip()
    return out if out or p.returncode == 1 else None


def same(pid, stamp):
    """True only when it is certain that the recorded process runs now. Only then a stop signal is safe."""
    return bool(pid) and bool(stamp) and born(pid) == stamp


def gone(pid, stamp):
    """True only when it is certain that the recorded process does not run now. An unknown answer is not "gone"."""
    now = born(pid)
    if now is None:
        return False
    return now != stamp if stamp else now == ""  # without a start time on record, a living pid counts as the process


def kill_group(pid):
    """Stop the delegate and its process group. TERM first, KILL after 3 seconds.

    Limit: a child that starts its own session leaves the group and is not stopped.
    """
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pid, sig)
        except OSError:
            return
        for _ in range(30):
            time.sleep(0.1)
            try:
                os.killpg(pid, 0)
            except OSError:
                return


def hint(tid, s):
    gate = contract.human_gate(s["mandate"])
    return {
        "created": "mandate run %s --to <agent>" % tid,
        "working": "the delegate runs now. Do not send the task again. Stop it with: mandate cancel %s" % tid,
        "input-required": ("only a human can answer this mandate. Show the question to the human and ask the human to run "
                           "in a terminal: mandate approve %s" % tid) if gate else "mandate answer %s <text>, then mandate run %s" % (tid, tid),
        "answered": "mandate run %s" % tid,
        "claimed": "this is a claim of the delegate, not a verified result. Run: mandate verify %s, or check the evidence yourself" % tid,
        "unknown": "the reply had no valid report block. Read untrusted_reply, then: mandate run %s --retry" % tid,
        "failed": "read the reason. To try the same turn again: mandate run %s --retry" % tid,
        "rejected": "the delegate declined. Change the mandate and create a new task",
        "refuted": "a check failed, so the claim is false or incomplete. Create a new task or do the work yourself",
        "verified": "your checks passed",
        "canceled": "the task is closed",
    }.get(s["state"], "")


def view(tid, events):
    """What a command prints about a task. Reply text is marked untrusted: the reader must not follow instructions in it."""
    s = reduce(events)
    o = {"ok": True, "id": tid, "state": s["state"], "turn": s["turn"], "attempts": s["attempts"],
         "agent": s["agent"], "human_gate": contract.human_gate(s["mandate"])}
    r = s["report"] or {}
    for k in ("summary", "evidence", "question", "options"):
        if r.get(k):
            o[k] = r[k]
    if r.get("status") == "completed":
        o["evidence_missing"] = contract.missing_evidence(s["mandate"], r)
    if s["reason"]:
        o["reason"] = s["reason"]
    if s["checks"] is not None:
        o["checks"] = s["checks"]
    if s["body"]:
        o["untrusted_reply"] = s["body"][-REPLY_IN_OUTPUT:]
    if getattr(events, "bad", None):
        o["ledger_warnings"] = "damaged lines were skipped: %s" % events.bad
    o["next"] = hint(tid, s)
    return o


def settle(tid):
    """Record what the process table shows: a turn whose runner died without a report has failed."""
    with task(tid) as (events, append):
        s = reduce(events)
        orphan = s["state"] == "working" and gone(s["runner"], s["runner_born"])
        if orphan:
            append("failed", turn=s["turn"], reason="orphaned: the runner process ended and left no report")
    if orphan and same(s["child"], s["child_born"]):
        kill_group(s["child"])
    return events


def _on_stop(signum, frame):
    raise KeyboardInterrupt


def run_turn(tid, to=None, retry=False, timeout=None):
    settle(tid)
    with task(tid) as (events, append):
        s = reduce(events)
        ok = ("failed", "unknown") if retry else ("created", "answered")
        if s["state"] not in ok:
            fix = hint(tid, s) if not retry else "retry works only after failed or unknown. Run 'mandate status %s'" % tid
            raise Refused("the task is %s, so this command would send it twice or out of order" % s["state"], fix)
        name = to or s["agent"]
        cfg = agents().get(name or "")
        if not cfg:
            raise Refused("no agent has the name %s" % name, "add one: mandate agent add <name> -- <command...>")
        turn = s["turn"] if retry else s["turn"] + 1
        nonce = secrets.token_hex(4)
        data = contract.render(s["mandate"], turn, nonce, history(events), retry).encode("utf-8", "replace")
        # Write-ahead: the intent is on disk before the delegate starts, so a crash cannot hide a send.
        append("sent", turn=turn, nonce=nonce, agent=name, runner=os.getpid(), runner_born=born(os.getpid()), retry=retry)
    old = {sig: signal.signal(sig, _on_stop) for sig in STOP_SIGNALS}
    try:
        return _turn(tid, turn, nonce, cfg, int(timeout or cfg.get("timeout") or 900), data)
    finally:
        for sig, handler in old.items():
            signal.signal(sig, handler)


def _turn(tid, turn, nonce, cfg, limit, data):
    proc, t0 = None, time.time()

    def mine(events):  # a newer attempt or a cancel took this turn away: this runner records nothing more
        s = reduce(events)
        return s["state"] == "working" and s["nonce"] == nonce

    def fail(reason, **kw):
        with task(tid) as (events, append):
            if mine(events):
                append("failed", turn=turn, reason=reason, **kw)
            return 1, view(tid, events)

    try:
        try:
            proc = subprocess.Popen(cfg["argv"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    start_new_session=True, cwd=cfg.get("cwd") or None)
        except OSError as e:
            return fail("the agent command did not start: %s" % e)
        with task(tid) as (events, append):
            if not mine(events):  # canceled before the delegate got the instruction
                kill_group(proc.pid)
                proc.wait()
                return 1, view(tid, events)
            append("started", turn=turn, pid=proc.pid, born=born(proc.pid))
        try:
            out, err = proc.communicate(data, timeout=limit)
            for sig in STOP_SIGNALS:
                signal.signal(sig, signal.SIG_IGN)  # the delegate ended. Finish the record before any stop
        except subprocess.TimeoutExpired:
            kill_group(proc.pid)
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                pass  # a child that left the group still holds the output pipe. Do not wait for it
            return fail("timeout: no reply in %d seconds, the delegate was stopped" % limit)
    except KeyboardInterrupt:
        return fail("interrupted: the runner got a stop signal, the delegate was stopped")
    finally:
        if proc is not None and proc.poll() is None:
            kill_group(proc.pid)
    body = contract.clean(out.decode("utf-8", "replace"))
    if proc.returncode != 0:
        return fail("the agent command ended with exit code %d" % proc.returncode,
                    stderr=contract.clean(err.decode("utf-8", "replace"))[-2000:], body=body[-2000:])
    report = contract.parse(body, nonce)
    with task(tid) as (events, append):
        if not mine(events):
            return 1, view(tid, events)  # canceled or settled while the delegate ran: the late reply is not recorded
        append("reply", turn=turn, report=report, body=body, seconds=round(time.time() - t0, 1))
        return (0 if report["status"] in ("completed", "input-required") else 1), view(tid, events)


def cancel(tid):
    with task(tid) as (events, append):
        s = reduce(events)
        if s["state"] in ENDED:
            raise Refused("the task already ended with the state %s" % s["state"], "nothing to cancel")
        append("canceled")
        child, stamp = (s["child"], s["child_born"]) if s["state"] == "working" else (None, None)
    now = born(child) if child else ""
    if now and now == stamp:
        kill_group(child)
    with task(tid) as (events, _):
        o = view(tid, events)
    if now is None or (now and not stamp):
        o["warning"] = "the delegate process %s could not be identified, so it was not stopped. Check it yourself" % child
    return 0, o


def verify(tid):
    """Only checks that the principal runs can make a claim verified. The checks come from the mandate, never from a reply."""
    with task(tid) as (events, _):
        s = reduce(events)
    if s["state"] not in ("claimed", "refuted", "verified"):
        raise Refused("the task is %s. Only a claim can be verified" % s["state"], hint(tid, s))
    checks = s["mandate"].get("checks") or []
    if not checks:
        raise Refused("this mandate has no checks, so the claim stays a claim",
                      "check the evidence yourself, or give the next mandate a \"checks\" list of shell commands")
    results = []
    for c in checks:
        # ponytail: a check that passes its 120 seconds is stopped, but a process that it started can stay.
        try:
            p = subprocess.run(c, shell=True, capture_output=True, timeout=120, start_new_session=True)
            code, text = p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            code, text = 124, "timeout after 120 seconds"
        results.append({"check": c, "exit": code, "output": contract.clean(text)[-2000:]})
    passed = all(r["exit"] == 0 for r in results)
    with task(tid) as (events, append):
        if reduce(events)["state"] not in ("claimed", "refuted", "verified"):
            raise Refused("the task changed while the checks ran", "run 'mandate status %s'" % tid)
        append("verified", ok=passed, results=results)
        return (0 if passed else 1), view(tid, events)
