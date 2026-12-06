"""The human gate. A decision for a gated mandate must come from a person at a terminal.

Limit: this stops an agent that runs commands without a terminal, which is how agent shells run.
A program that makes its own pseudo-terminal can pass. This is a guard against relay, not a security boundary.
"""
import os
import secrets
import termios

from .contract import clean
from .ledger import Refused


def ask(lines):
    """Show the request on the controlling terminal and return the typed decision."""
    try:
        fd = os.open("/dev/tty", os.O_RDWR)
    except OSError:
        raise Refused("no terminal is attached to this process, so no human is present",
                      "a human must run this command in a terminal window")
    try:
        def prompt(text):
            try:
                termios.tcflush(fd, termios.TCIFLUSH)  # keys that were typed before the question do not count
            except termios.error:
                pass
            os.write(fd, text.encode("utf-8", "replace"))
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = os.read(fd, 1024)
                if not chunk:
                    break
                buf += chunk
            return clean(buf.decode("utf-8", "replace")).strip()

        # The mandate text comes from an agent. Nothing from it can move the cursor or hide a line.
        text = prompt("\n".join(clean(x) for x in lines) + "\n\nYour decision for the delegate (one line): ")
        if not text:
            raise Refused("the decision was empty, nothing was sent", "run the command again and type a decision")
        code = "%04d" % secrets.randbelow(10000)
        if prompt('You typed: "%s"\nType %s to send this decision. Type anything else to stop: ' % (text, code)) != code:
            raise Refused("the confirmation code did not match, nothing was sent", "run the command again")
        return text
    finally:
        os.close(fd)
