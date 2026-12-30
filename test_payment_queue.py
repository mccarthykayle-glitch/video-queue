import datetime as dt, unittest
import payment_queue as q

q.OWNER = "owner"
D = dt.date

def form(code="LESSON-01", amount="R1 250,50", due="2027-01-31", repeat="Once", currency="US dollars (PayPal)"):
    return f"### Code\n\n{code}\n\n### Amount\n\n{amount}\n\n### Currency\n\n{currency}\n\n### Due date\n\n{due}\n\n### Repeat\n\n{repeat}"

class Fake:
    def __init__(self): self.all, self.said, self.cid = {}, {}, 0
    def add(self, body, user="owner", title="Payment: x"):
        n = len(self.all) + 1
        self.all[n] = {"number": n, "title": title, "body": body, "user": {"login": user}, "state": "open", "state_reason": None, "comments": 0, "closed_at": None}
        self.said[n] = []; return n
    def say(self, n, body, user="owner"):
        self.cid += 1; self.said[n].append({"id": self.cid, "body": body, "user": {"login": user}}); self.all[n]["comments"] += 1
    def issues(self): return [dict(i) for i in self.all.values()]
    def comments(self, n): return self.said[n]
    def comment(self, n, body): self.say(n, body, q.BOT)
    def close(self, n, reason): self.all[n].update(state="closed", state_reason=reason)
    def create(self, title, body): return self.all[self.add(body, q.BOT, title)]

class Queue(unittest.TestCase):
    def setUp(self):
        self.h, self.d = Fake(), {"payments": {}, "rejected": {}}
        self.link = None; q.paypal = lambda: self.link
    def go(self, day=D(2027, 1, 1)): return q.sync(self.d, self.h, day)
    def p(self, n=1): return self.d["payments"][str(n)]

    def test_amounts(self):
        for a, b in {"R1 250,50": "1250.50", "1,250": "1250.00", "1,250.5": "1250.50", "99": "99.00", "ZAR 10": "10.00"}.items(): self.assertEqual(q.money(a), b)
        for a in ("", "0", "-5", "1.250", "lots", "1e5"): self.assertRaises(ValueError, q.money, a)

    def test_add_then_quiet(self):
        self.h.add(form()); self.assertEqual(self.go(), ["Add #1"]); self.assertEqual(self.p()["amount"], "1250.50")
        self.assertEqual(self.go(), [])

    def test_catches_up_on_missed_runs(self):
        for _ in range(3): self.h.add(form())
        self.assertEqual(len(self.go()), 3)

    def test_paid_cancel_reopen(self):
        a, b = self.h.add(form()), self.h.add(form()); self.go()
        self.h.say(a, "Paid.\r\n\r\nSent from my phone"); self.h.say(b, "cancel"); self.go()
        self.assertEqual((self.p(a)["status"], self.p(b)["status"]), ("paid", "cancelled"))
        self.h.all[a].update(state="open", state_reason="reopened"); self.go()
        self.assertEqual(self.p(a)["status"], "waiting"); self.assertEqual(self.go(), [])

    def test_other_words_and_people_do_nothing(self):
        n = self.h.add(form()); self.go()
        self.h.say(n, "not paid yet"); self.h.say(n, "paid", "stranger"); self.go()
        self.assertEqual(self.p()["status"], "waiting")
        self.h.add(form(), "stranger"); self.assertEqual(self.go(), [])

    def test_bad_form_says_so_once_then_recovers(self):
        n = self.h.add(form(amount="lots")); self.go(); self.go()
        self.assertEqual(len(self.h.said[n]), 1); self.assertEqual(self.d["payments"], {})
        self.h.all[n]["body"] = form(); self.assertEqual(self.go(), ["Add #1"])

    def test_monthly_keeps_the_day(self):
        self.h.add(form(repeat="Every month")); self.go(); self.h.say(1, "paid"); self.go(); self.go()
        self.assertEqual(len(self.h.all), 2); self.assertEqual(self.p(2)["due"], "2027-02-28")
        self.h.say(2, "paid"); self.go(); self.assertEqual(self.p(3)["due"], "2027-03-31")

    def test_reminder_days(self):
        self.h.add(form(due="2027-01-10")); sent = []
        for k in range(30):
            day = D(2027, 1, 1) + dt.timedelta(days=k)
            if "Remind #1" in self.go(day): sent.append(day.day)
            self.assertNotIn("Remind #1", self.go(day))
        self.assertEqual(sent, [7, 10, 17, 24])

    def test_edit_changes_payment(self):
        n = self.h.add(form()); self.go(); self.h.all[n]["body"] = form(amount="80")
        self.assertEqual(self.go(), ["Change #1"]); self.assertEqual(self.p()["amount"], "80.00")

    def test_new_payment_due_soon_gets_one_message(self):
        n = self.h.add(form(due="2027-01-03")); self.go(); self.go(D(2027, 1, 2)); self.assertEqual(len(self.h.said[n]), 1)
        self.go(D(2027, 1, 3)); self.assertEqual(len(self.h.said[n]), 2)

    def test_overview(self):
        self.h.add(form(due="2026-12-01")); self.h.add(form(currency="Rand (paid another way)", amount="100")); self.go()
        page = q.overview(self.d, D(2027, 1, 1))
        self.assertIn("| Overdue | $1,250.50 USD | R0.00 |", page); self.assertIn("| Waiting | $1,250.50 USD | R100.00 |", page)

    def test_names_and_emails_are_refused(self):
        for code in ("Sam", "sam@mail.example", "Sam Smith 1", ""): self.h.add(form(code=code))
        self.go(); self.assertEqual(self.d["payments"], {})

    def test_paypal_link_only_for_dollars(self):
        self.link = "https://paypal.me/example"
        self.h.add(form(amount="25")); self.h.add(form(currency="Rand (paid another way)")); self.go()
        self.assertIn("https://paypal.me/example/25.00USD", self.h.said[1][0]["body"]); self.assertNotIn("paypal.me", self.h.said[2][0]["body"])

    def test_ordinary_issues_are_ignored(self):
        self.h.add(form(), title="Skool post: Payments"); self.assertEqual(self.go(), [])

if __name__ == "__main__": unittest.main()
