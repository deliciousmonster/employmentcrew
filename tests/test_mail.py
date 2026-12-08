import email.message
import imaplib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from crewkit import app
from crewkit.workspace import mail as ck
from employmentcrew.tools import inbox

ROOT = Path(__file__).resolve().parents[1]


def raw(sender, subject, body, html=False, to="pat@example.com"):
    m = email.message.EmailMessage()
    m["From"], m["To"], m["Subject"] = sender, to, subject
    if html:
        m.set_content("")
        m.add_alternative(f"<html><style>p{{x:1}}</style><body><p>{body}</p></body></html>", subtype="html")
        m.get_payload().pop(0)  # html alone
    else:
        m.set_content(body)
    return m.as_bytes()


MESSAGES = {
    b"7": (1001, 9001, "03-Dec-2026 10:00:00 -0700", raw("Acme Recruiting <no-reply@greenhouse-mail.io>",
                                                         "Thank you for applying to Acme", "We received your application for Staff Engineer.")),
    b"9": (1002, 9002, "04-Dec-2026 09:30:00 -0700", raw('"Globex" <jobs@globex.example.com>', "Next steps with Globex",
                                                         "We'd like to schedule an interview &amp; chat", html=True)),
}


class FakeImap:
    """Gmail's IMAP as this module uses it: LIST with an \\All folder, EXAMINE, UID SEARCH X-GM-RAW, UID FETCH."""

    def __init__(self, host, port, ssl_context=None, password="right"):
        self.calls, self.readonly, self.password = [], None, password

    def login(self, user, secret):
        if secret != self.password:
            raise imaplib.IMAP4.error("AUTHENTICATIONFAILED")

    def list(self):
        return "OK", [b'(\\HasNoChildren) "/" "INBOX"', b'(\\All \\HasNoChildren) "/" "[Gmail]/All Mail"']

    def select(self, name, readonly=False):
        self.calls.append(("select", name, readonly))
        self.readonly = readonly
        return "OK", [str(len(MESSAGES)).encode()]

    def uid(self, command, *args):
        self.calls.append((command, *args))
        if command == "SEARCH":
            return "OK", [b" ".join(MESSAGES)]
        out = []
        for u in args[0].encode().split(b","):
            msgid, thrid, when, body = MESSAGES[u]
            meta = (f'1 (X-GM-MSGID {msgid} X-GM-THRID {thrid} INTERNALDATE "{when}" UID {u.decode()} '
                    f'BODY[]<0> {{{len(body)}}}').encode()
            out += [(meta, body), b")"]
        return "OK", out

    def logout(self):
        pass


class Inbox(unittest.TestCase):
    """crewkit.workspace.mail reads the mailbox (its tests are crewkit's); these are the job search's legs over it."""

    def setUp(self):
        self.m = FakeImap("h", 993)

    def test_check_files_what_an_inbox_run_would_and_writes_nothing(self):
        log = [{"company": "Acme", "role": "Staff Engineer", "status": "applied", "applied": "2026-12-01"},
               {"company": "Globex", "role": "Director", "status": "applied", "applied": "2026-12-01"}]
        n, filed = inbox.mail_check(self.m, log, owner="pat@example.com")
        self.assertEqual(n, 2)
        self.assertEqual([(f["company"], f["kind"]) for f in filed], [("Acme", "confirmation"), ("Globex", "interview")])
        self.assertEqual(log[0].get("emails"), None)  # the log in memory is untouched too

    def test_pull_and_check_are_commands_beside_crewkits_own(self):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            app.run("employmentcrew", "mail", "crewkit.workspace.mail", ["--help"], root=ROOT)
        for word in ("setup", "search", "status", "pull", "check"):
            self.assertIn(word, out.getvalue())
        self.assertEqual(ck.Box("employmentcrew").service, "employmentcrew-mail")  # the Keychain item a connected owner already has


if __name__ == "__main__":
    unittest.main()
