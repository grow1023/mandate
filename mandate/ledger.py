"""One append-only JSON-lines ledger for each task. The state of a task is a fold over its events."""
import fcntl
import json
import os
import re
import secrets
import time
from contextlib import contextmanager

ID = re.compile(r"[a-z0-9][a-z0-9-]{2,40}")
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,40}")


class Refused(Exception):
    """A guard stopped the command. fix says what to do next."""

    def __init__(self, problem, fix):
        super().__init__(problem)
        self.problem, self.fix = problem, fix


class Events(list):
    """The events of one ledger. bad holds the numbers of the lines that are not JSON."""

    def __init__(self):
        super().__init__()
        self.bad = []


def _private_dir(d):
    try:
        os.makedirs(d, mode=0o700)
    except FileExistsError:
        if os.stat(d).st_mode & 0o077:
            raise Refused("the state directory %s is open to other users" % d, "run: chmod 700 %s" % d)


def home():
    h = os.path.abspath(os.environ.get("MANDATE_HOME") or os.path.join(os.path.expanduser("~"), ".mandate"))
    _private_dir(h)
    _private_dir(os.path.join(h, "tasks"))
    return h


def new_id():
    return "m%s-%s" % (time.strftime("%m%d"), secrets.token_hex(3))


def path(task_id):
    if not ID.fullmatch(task_id or ""):
        raise Refused("the task id is not valid", "use the id that 'mandate new' printed: a-z, 0-9 and -, 3 to 41 characters")
    return os.path.join(home(), "tasks", task_id + ".jsonl")


def task_ids():
    names = os.listdir(os.path.join(home(), "tasks"))
    return sorted(n[:-6] for n in names if n.endswith(".jsonl") and ID.fullmatch(n[:-6]))


@contextmanager
def task(task_id, create=False):
    """Exclusive access to one ledger. Yields (events, append). A state check and the append after it are atomic.

    A line that is not JSON is skipped and reported in events.bad. A crash in the middle of an append
    leaves such a line. That event was not complete, so the state does not count it.
    """
    p = path(task_id)
    try:
        fd = os.open(p, os.O_RDWR | os.O_APPEND | (os.O_CREAT | os.O_EXCL if create else 0), 0o600)
    except FileExistsError:
        raise Refused("a task with the id %s exists" % task_id, "choose another id")
    except FileNotFoundError:
        raise Refused("no task has the id %s" % task_id, "run 'mandate list'")
    with os.fdopen(fd, "r+", encoding="utf-8", errors="replace") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        events, tail = Events(), ["\n"]
        try:
            for n, line in enumerate(f, 1):
                tail[0] = line
                if line.strip():
                    try:
                        e = json.loads(line)
                        if not isinstance(e, dict):
                            raise ValueError
                        events.append(e)
                    except ValueError:
                        events.bad.append(n)
            if not create and not any(e.get("type") == "created" for e in events):
                raise Refused("the ledger %s has no readable 'created' event" % p,
                              "the file is damaged. Move it to another place and create the task again")

            def append(kind, **kw):
                e = dict({"t": round(time.time(), 3), "type": kind}, **kw)
                f.seek(0, os.SEEK_END)
                f.write(("" if tail[0].endswith("\n") else "\n") + json.dumps(e, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
                tail[0] = "\n"
                events.append(e)
                return e

            yield events, append
        finally:
            if create and not events:
                os.unlink(p)  # nothing was recorded: do not leave an empty ledger behind
            fcntl.flock(f, fcntl.LOCK_UN)


def reduce(events):
    """Fold the events into the current state. Nothing here guesses: a state changes only on a recorded event."""
    s = {"state": None, "turn": 0, "attempts": 0, "mandate": None, "report": None, "body": None, "agent": None,
         "runner": None, "runner_born": None, "child": None, "child_born": None, "nonce": None, "reason": None, "checks": None}
    for e in events:
        k = e.get("type")
        if k == "created":
            s.update(state="created", mandate=e["mandate"])
        elif k == "sent":
            s.update(state="working", turn=e["turn"], nonce=e["nonce"], agent=e["agent"], runner=e["runner"],
                     runner_born=e.get("runner_born"), child=None, child_born=None, report=None, body=None, reason=None,
                     attempts=s["attempts"] + 1)
        elif k == "started":
            s.update(child=e["pid"], child_born=e.get("born"))
        elif k == "reply":
            status = e["report"]["status"]
            s.update(state="claimed" if status == "completed" else status, report=e["report"], body=e.get("body"),
                     reason=e["report"].get("reason"))
        elif k == "failed":
            s.update(state="failed", reason=e.get("reason"))
        elif k == "answered":
            s.update(state="answered")
        elif k == "verified":
            s.update(state="verified" if e["ok"] else "refuted", checks=e["results"])
        elif k == "canceled":
            s["state"] = "canceled"
            break
    return s


def history(events):
    """The replies and answers of each turn, oldest first. A retry replaces the reply of its turn."""
    turns = {}
    for e in events:
        if e.get("type") == "reply":
            turns.setdefault(e["turn"], {})["reply"] = e
        elif e.get("type") == "answered":
            turns.setdefault(e["turn"], {})["answer"] = e
    return [dict(v, turn=t) for t, v in sorted(turns.items())]


def agents():
    try:
        with open(os.path.join(home(), "agents.json"), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except ValueError:
        raise Refused("agents.json is not JSON", "repair the file or remove it")


def save_agents(data):
    # ponytail: no lock. Two "agent add" commands at the same moment can lose one entry. Add a lock file if that happens.
    p = os.path.join(home(), "agents.json")
    tmp = "%s.tmp-%d" % (p, os.getpid())
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)
