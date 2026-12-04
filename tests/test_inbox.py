import re
import unittest
from datetime import date

from employmentcrew.tools import inbox

LOG = [
    {"company": "Example Labs", "role": "Field CTO", "date": "2026-01-10", "applied": "2026-01-10", "status": "applied"},
    {"company": "Acme Industries", "role": "Director, Solutions Engineering", "date": "2026-01-10", "status": "applied"},
    {"company": "Acme Industries", "role": "Solutions Architect", "date": "2026-01-10", "status": "applied"},
    {"company": "Brightco", "role": "Regional Director, Forward Deployed Engineering", "date": "2026-01-11", "status": "applied"},
    {"company": "Chalkline", "role": "Director, Forward Deployed Engineering", "date": "2026-01-11", "status": "applied"},
    {"company": "Oldco", "role": "Field CTO", "date": "2026-01-01", "status": "declined 2026-01-01"},
]


def msg(id, sender, subject, snippet, day="2026-01-12T10:00:00Z"):
    return {"id": id, "date": day, "sender": sender, "subject": subject, "snippet": snippet,
            "toRecipients": ["owner@example.com"]}


class Inbox(unittest.TestCase):
    def test_a_receipt_confirms_and_a_rejection_closes_the_application(self):
        rows = [{"messages": [msg("1", "no-reply@us.greenhouse-mail.io", "Thank you for applying to Example Labs",
                                  "We&#39;ve received your application and will be in touch about next steps.")]},
                msg("2", "no-reply@ashbyhq.com", "Example Labs Application Update",
                    "After reviewing your application, we've determined it's not the right fit at this time.", "2026-01-20")]
        filed = inbox.file(rows, LOG, "owner@example.com")
        self.assertEqual([(f["kind"], f["company"]) for f in filed], [("confirmation", "Example Labs"), ("rejection", "Example Labs")])
        log = inbox.apply(filed, [dict(a) for a in LOG])
        self.assertEqual(log[0]["confirmed"], "2026-01-12")
        self.assertEqual(log[0]["status"], "rejected 2026-01-20")
        self.assertEqual(len(inbox.apply(filed, log)[0]["emails"]), 2)  # filing twice adds nothing

    def test_a_security_code_is_never_kept(self):
        m = inbox.messages([msg("1", "no-reply@greenhouse.io", "Security code",
                                "Copy and paste this code into the security code field on your application: Ab12Cd34 After")])[0]
        self.assertNotIn("Ab12Cd34", m["snippet"])

    def test_kinds(self):
        cases = {"interview": ("Next steps with Example Labs", "Please share your availability for a 30 minute call"),
                 "assessment": ("Example Labs take-home", "Here is your HackerRank assessment link"),
                 "offer": ("Example Labs", "We are pleased to extend an offer"),
                 "code": ("Security code for your application to Example Labs", "Copy this code"),
                 "confirmation": ("Your Journey Begins Here - Next Steps for Your Application",
                                  "Thank you for taking the first step towards a career at Example Labs by applying! We will contact you to discuss next steps."),
                 "message": ("Example Labs and your application", "Could you tell us more about your role at Harbor?")}
        for want, (subject, snippet) in cases.items():
            self.assertEqual(inbox.kind(inbox.messages([msg("x", "a@b.c", subject, snippet)])[0]), want, want)

    def test_the_role_picks_between_two_applications_at_one_company(self):
        m = inbox.messages([msg("1", "no-reply@greenhouse.io", "Acme", "Thanks for applying for the Solutions Architect role")])[0]
        self.assertEqual(inbox.match(m, LOG), (2, False))
        m = inbox.messages([msg("1", "no-reply@greenhouse.io", "Acme", "Thanks for applying to Acme")])[0]
        self.assertEqual(inbox.match(m, LOG)[1], True)

    def test_a_board_under_another_name_matches_on_the_longest_role(self):
        m = inbox.messages([msg("1", "no-reply@ashbyhq.com", "Thanks for applying to Parentco!",
                                "Thank you for applying for the Regional Director, Forward Deployed Engineering role at Parentco!")])[0]
        self.assertEqual(inbox.match(m, LOG), (3, True))
        filed = inbox.file([m], LOG)
        self.assertEqual(inbox.apply(filed, [dict(a) for a in LOG])[3].get("emails"), None)  # ambiguous is left to the Lead

    def test_hiring_mail_for_no_application_is_reported_and_closed_ones_are_skipped(self):
        rows = [msg("1", "no-reply@myworkday.com", "We've received your application", "You have officially applied for Field CTO at Zedco"),
                msg("2", "news@oldco.example.com", "Oldco newsletter", "Our Field CTO talks about the new release"),
                msg("3", "news@examplelabs.example.com", "Example Labs product update", "Release notes for January")]
        filed = inbox.file(rows, LOG)
        self.assertEqual([(f["id"], f["index"]) for f in filed], [("1", None)])

    def test_mail_already_filed_under_a_closed_application_stays_with_it(self):
        log = [dict(a) for a in LOG]
        log[0] = dict(log[0], status="rejected 2026-01-20",
                      emails=[{"id": "9", "date": "2026-01-20", "kind": "rejection", "subject": "Your application", "archived": "2026-01-20"}])
        rows = [msg("9", "no-reply@us.greenhouse-mail.io", "Your application with Example Labs",
                    "We've decided to move forward with another candidate.", "2026-01-20")]
        filed = inbox.file(rows, log)
        self.assertEqual([(f["index"], f["kind"], f["ambiguous"]) for f in filed], [(0, "rejection", False)])
        self.assertEqual(inbox.apply(filed, log)[0]["status"], "rejected 2026-01-20")
        self.assertEqual(len(log[0]["emails"]), 1)

    def test_an_ignored_sender_is_neither_filed_nor_reported(self):
        rows = [msg("1", "shortlist@jobs-board.example.com", "Next Steps for Your Job Application: CTO at Jobs Board",
                    "Thank you for applying to CTO. Your profile is under review."),
                msg("2", "no-reply@us.greenhouse-mail.io", "Thank you for applying to Example Labs", "We've received your application.")]
        self.assertEqual([f["company"] for f in inbox.file(rows, LOG, ignore=("jobs-board.example.com",))], ["Example Labs"])
        self.assertEqual(len(inbox.file(rows, LOG)), 2)

    def test_unconfirmed_and_query(self):
        log = [dict(a) for a in LOG]
        log[0]["confirmed"] = "2026-01-12"
        self.assertEqual([a["company"] for a in inbox.unconfirmed(log, date(2026, 1, 13))],
                         ["Acme Industries", "Acme Industries", "Brightco", "Chalkline"])
        self.assertEqual(inbox.unconfirmed(log, date(2026, 1, 11)), [])
        log[1]["date"] = "2026-01-1x"
        self.assertEqual([a["role"] for a in inbox.unconfirmed(log, date(2026, 1, 11))], ["Director, Solutions Engineering"])
        qs = inbox.query(LOG)
        self.assertTrue(all(q.startswith("after:2026/01/09 {") and "} -in:sent -in:drafts -from:" in q for q in qs))
        self.assertTrue(all("-from:jobalerts-noreply@linkedin.com" in q for q in qs))
        self.assertTrue(any('"acme"' in q for q in qs))
        self.assertFalse(any("oldco" in q for q in qs))
        for q in qs:  # a group holds senders or names, never both, and at most GROUP terms
            group = q[q.index("{"):q.index("}") + 1]
            self.assertFalse("from:" in group and '"' in group)
            self.assertLessEqual(len(re.findall(r'from:\S+|"[^"]+"', group)), inbox.GROUP)
        # after a run, the searches start two days before the newest mail filed, never before the oldest application
        ran = [dict(a) for a in LOG]
        ran[0]["emails"] = [{"id": "m", "date": "2026-03-05T10:00:00Z", "kind": "confirmation"}]
        self.assertTrue(all(q.startswith("after:2026/03/03 ") for q in inbox.query(ran)))
        self.assertTrue(all(q.startswith("after:2026/01/09 ") for q in inbox.query(ran, full=True)))
        self.assertTrue(all(q.startswith("after:2026/02/01 ") for q in inbox.query(ran, since="2026-02-01")))
        ran[0]["emails"][0]["date"] = "2026-01-02"
        self.assertTrue(all(q.startswith("after:2026/01/09 ") for q in inbox.query(ran)))
        many = [dict(LOG[0], company=f"Firm {i:02d}") for i in range(40)]
        self.assertEqual(len([q for q in inbox.query(many) if '"' in q]), 3)


class Archive(unittest.TestCase):
    def test_only_filed_auto_responses_are_archived_once(self):
        rows = [msg("1", "no-reply@greenhouse-mail.io", "Thank you for applying to Example Labs", "We've received your application."),
                msg("2", "no-reply@ashbyhq.com", "Example Labs Application Update", "Unfortunately we will not be moving forward.", "2026-01-20")]
        log = inbox.apply(inbox.file(rows, LOG, "owner@example.com"), [dict(a) for a in LOG])
        self.assertEqual([e["id"] for e in inbox.to_archive(log)], ["1"])  # the rejection stays in the inbox
        self.assertEqual(inbox.mark_archived(log, ["1"], "2026-01-21"), 1)
        self.assertEqual(inbox.to_archive(log), [])
        self.assertEqual(inbox.mark_archived(log, ["1"]), 0)


    def test_the_owner_can_archive_rejections_and_notices_too(self):
        rows = [msg("1", "no-reply@greenhouse-mail.io", "Thank you for applying to Example Labs", "We've received your application."),
                msg("2", "no-reply@ashbyhq.com", "Example Labs Application Update", "Unfortunately we will not be moving forward.", "2026-01-20"),
                dict(msg("3", "no-reply@ashbyhq.com", "EEO survey for Example Labs", "Example Labs invites you to fill in a form.", "2026-01-20"), kind="notice")]
        log = inbox.apply(inbox.file(rows, LOG, "owner@example.com"), [dict(a) for a in LOG])
        self.assertEqual(sorted(e["id"] for e in inbox.to_archive(log, ("confirmation", "code", "rejection", "notice"))), ["1", "2", "3"])

    def test_a_kind_the_lead_sets_overrides_the_keyword_guess(self):
        rows = [dict(msg("1", "no-reply@greenhouse-mail.io", "Thanks for applying to Example Labs- Update", "Thank you for considering us. While we appreciate"), kind="rejection")]
        self.assertEqual([f["kind"] for f in inbox.file(rows, LOG, "owner@example.com")], ["rejection"])

    def test_refiling_with_the_leads_kind_corrects_the_log_and_a_guess_does_not(self):
        row = msg("1", "no-reply@greenhouse-mail.io", "Thanks for applying to Example Labs- Update", "Thank you for applying.")
        log = inbox.apply(inbox.file([row], LOG, "owner@example.com"), [dict(a) for a in LOG])
        log = inbox.apply(inbox.file([dict(row, kind="rejection")], log, "owner@example.com"), log)
        self.assertEqual([e["kind"] for e in log[0]["emails"]], ["rejection"])
        self.assertTrue(log[0]["status"].startswith("rejected"))


class Tracker(unittest.TestCase):
    def test_lists_applied_positions_newest_first_and_skips_declined(self):
        from employmentcrew.tools import tracker
        log = [dict(a) for a in LOG] + [{"company": "Pipe|Co", "role": "VP", "status": "rejected 2026-01-15",
                                          "applied": "2026-01-12", "url": "https://x.test/1"}]
        md = tracker.render(log, date(2026, 1, 21))
        self.assertNotIn("Oldco", md)
        self.assertIn("| 2026-01-12 | Pipe\\|Co | [VP](https://x.test/1) | rejected | 2026-01-15 |", md)
        self.assertLess(md.index("Pipe"), md.index("Example Labs"))
        self.assertIn("5 applied, 1 rejected", md)
