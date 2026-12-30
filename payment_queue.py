"""The payment queue. Each payment is a GitHub issue titled "Payment: ...".

Every run compares all payment issues with payments.json, then commits what changed.
An open issue is waiting. Closed is paid. Closed as "not planned" is cancelled.
It only keeps records and reminds the owner. It never moves money or messages anyone else.
This repository is public, so a payment has a code and never a name.
"""
import calendar, datetime as dt, hashlib, json, os, re, subprocess, time
from decimal import Decimal

REPO = os.environ.get("GITHUB_REPOSITORY", "")
OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "")
BOT = "github-actions[bot]"
SAST = dt.timezone(dt.timedelta(hours=2))
SOON, AGAIN = 3, 7   # remind this many days before the due date, then this often once overdue
FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d %B %Y", "%d %b %Y")


class GitHub:
    def api(self, path, *args):
        r = subprocess.run(["gh", "api", f"repos/{REPO}/{path}", *args], check=True, text=True, capture_output=True)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def pages(self, path):
        found, page = [], 1
        while True:
            part = self.api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
            found += part
            if len(part) < 100: return found
            page += 1

    def issues(self):
        found = {i["number"]: i for i in self.pages("issues?state=all")}
        n = os.environ.get("ISSUE_NUMBER")   # a brand-new issue can be missing from the list for a moment
        if n: found[int(n)] = self.api(f"issues/{int(n)}")
        return [i for _, i in sorted(found.items()) if "pull_request" not in i]

    def comments(self, n): return self.pages(f"issues/{n}/comments")
    def comment(self, n, body): self.api(f"issues/{n}/comments", "-f", f"body={body}")
    def close(self, n, reason): self.api(f"issues/{n}", "-X", "PATCH", "-f", "state=closed", "-f", f"state_reason={reason}")
    def create(self, title, body): return self.api("issues", "-f", f"title={title}", "-f", f"body={body}", "-f", f"assignees[]={OWNER}")


def money(text):
    """'R1 250,50' -> '1250.50'. Raises ValueError when the amount is unclear."""
    t = re.sub(r"^(ZAR|R)|\s", "", text.strip(), flags=re.I)
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?", t): t = t.replace(",", "")
    t = t.replace(",", ".")
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", t) or Decimal(t) == 0: raise ValueError
    return f"{Decimal(t):.2f}"

def date(text):
    for f in FORMATS:
        try: return dt.datetime.strptime(" ".join(text.split()), f).date()
        except ValueError: pass
    raise ValueError

def shown(p): return total([p], p["currency"])
def total(ps, currency):
    t = f"{sum((Decimal(p['amount']) for p in ps), Decimal(0)):,.2f}"
    return f"${t} USD" if currency == "USD" else "R" + t.replace(",", " ")
def nice(iso): d = dt.date.fromisoformat(iso); return f"{d.day} {d:%B %Y}"

def paypal():
    """The public PayPal.Me link in paypal.txt, or None."""
    try: text = open("paypal.txt", encoding="utf-8").read().strip()
    except FileNotFoundError: return None
    m = re.fullmatch(r"(?:https://)?(?:www\.)?paypal\.(?:me|com/paypalme)/([A-Za-z0-9]{1,20})/?", text, re.I)
    if text and not m: print("paypal.txt does not hold a PayPal.Me link, so it is ignored")
    return f"https://paypal.me/{m.group(1)}" if m else None

def request(p, when, again=True):
    """A message for the owner to copy to the person who owes the money."""
    pay = f"\nPay with PayPal: {paypal()}/{p['amount']}USD" if paypal() and p["currency"] == "USD" else ""
    thanks = "\nIf you have already paid, thank you, and please ignore this." if again else ""
    return f"A message you can copy and send:\n```text\nHi, {shown(p)} for {p['code']} {when}.{pay}{thanks}\n```"

def parse(body):
    """Reads the issue form. Returns (payment, problems)."""
    parts = re.split(r"^### +(.+?) *$", (body or "").replace("\r", ""), flags=re.M)
    f = {k.strip().lower(): v.strip() for k, v in zip(parts[1::2], parts[2::2])}
    f = {k: "" if v == "_No response_" else v for k, v in f.items()}
    p, bad = {}, []
    p["code"] = f.get("code", "").upper()
    if not re.fullmatch(r"(?=.*\d)[A-Z0-9-]{2,20}", p["code"]):
        bad.append("use a code like LESSON-01, with letters, numbers and dashes and at least one number, and never a name")
    try: p["amount"] = money(f.get("amount", ""))
    except ValueError: bad.append("write the amount like 25.00")
    p["currency"] = "ZAR" if "rand" in f.get("currency", "").lower() else "USD"
    try: p["due"] = date(f.get("due date", "")).isoformat()
    except ValueError: bad.append("write the due date like 2027-01-15")
    p["repeat"] = "monthly" if "month" in f.get("repeat", "").lower() else "once"
    m = re.search(r"<!-- after #(\d+), day (\d+) -->", body or "")
    p["after"] = int(m.group(1)) if m else None
    if "due" in p: p["day"] = int(m.group(2)) if m else int(p["due"][8:])
    return p, bad

def next_month(due, day):
    d = dt.date.fromisoformat(due)
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return dt.date(y, m, min(day, calendar.monthrange(y, m)[1])).isoformat()

def next_body(n, p):
    fields = [("Code", p["code"]), ("Amount", p["amount"]), ("Currency", "Rand (paid another way)" if p["currency"] == "ZAR" else "US dollars (PayPal)"),
              ("Due date", next_month(p["due"], p["day"])), ("Repeat", "Every month")]
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in fields) + f"\n\n<!-- after #{n}, day {p['day']} -->"

def reminder(p, today):
    """The reminder that is due today, or None."""
    due, last = dt.date.fromisoformat(p["due"]), p.get("reminded")
    last = dt.date.fromisoformat(last) if last else None
    left = (due - today).days
    if left > SOON or last == today: return None
    if left > 0:
        if last and last >= due - dt.timedelta(days=SOON): return None
    elif left < 0 and last and last >= due and (today - last).days < AGAIN: return None
    when = f"is due on {nice(p['due'])}" if left > 0 else "is due today" if left == 0 else f"was due on {nice(p['due'])}"
    text = f"@{OWNER} {shown(p)} for {p['code']} {when}.\n\n{request(p, when)}"
    return text + "\n\nWhen the money is in your account, reply `paid` here. To drop it, reply `cancel`."

def command(text):
    m = re.match(r"\s*(paid|cancel(?:led)?)[.!]?[ \t\r]*(?:\n|$)", text or "", re.I)   # the first line, so an email signature is fine
    return m and ("completed" if m.group(1).lower() == "paid" else "not_planned")

def sync(data, hub, today):
    """Brings data up to date with the issues. Returns short notes for the commit message."""
    notes, pay, rejected = [], data["payments"], data["rejected"]
    issues = [i for i in hub.issues() if i["title"].lower().startswith("payment:") and i["user"]["login"] in (OWNER, BOT)]
    followed = {parse(i["body"])[0]["after"] for i in issues}
    for i in issues:
        n, key, state = i["number"], str(i["number"]), i["state"]
        reason = i.get("state_reason")
        dropped = state == "closed" and reason in ("not_planned", "duplicate")
        old, mark = pay.get(key), hashlib.sha256((i["body"] or "").encode()).hexdigest()[:12]
        if not old and dropped: continue
        if not old or (old["body"] != mark and old["status"] == "waiting"):
            p, bad = parse(i["body"])
            if bad:
                if rejected.get(key) != mark and state == "open":
                    hub.comment(n, ("Not changed: " if old else "Not in the queue yet: ") + "; ".join(bad) + ". Edit the first message above and I will check it again.")
                    rejected[key] = mark
                if not old: continue
            else:
                rejected.pop(key, None)
                if old and old["due"] == p["due"]: p["reminded"] = old.get("reminded")
                pay[key] = {**p, "status": "waiting", "reminded": p.get("reminded"), "body": mark, "command": old["command"] if old else 0, "closed": None}
                notes.append(f"{'Change' if old else 'Add'} #{n}")
                if not old and state == "open":
                    hub.comment(n, f"In the queue: {shown(p)} for {p['code']}, due {nice(p['due'])}{', every month' if p['repeat'] == 'monthly' else ''}.\n\n{request(p, 'is due on ' + nice(p['due']), False)}\n\nReply `paid` when the money is in your account, or `cancel` to drop it.")
                    if (dt.date.fromisoformat(p['due']) - today).days <= SOON: pay[key]["reminded"] = today.isoformat()   # this message is the reminder
        p = pay[key]
        if state == "open" and i["comments"]:
            orders = [(c["id"], command(c["body"])) for c in hub.comments(n) if c["user"]["login"] == OWNER and c["id"] > p["command"]]
            orders = [o for o in orders if o[1]]
            if orders:
                p["command"], reason = orders[-1]
                hub.close(n, reason); state = "closed"
        status = "waiting" if state == "open" else "cancelled" if reason in ("not_planned", "duplicate") else "paid"
        if status != p["status"]:
            closed = i.get("closed_at")
            p["closed"] = None if status == "waiting" else (dt.datetime.fromisoformat(closed.replace("Z", "+00:00")).astimezone(SAST).date() if closed else today).isoformat()
            p["status"] = status
            notes.append(f"{ {'paid': 'Paid', 'cancelled': 'Cancel', 'waiting': 'Reopen'}[status]} #{n}")
        if status == "paid" and p["repeat"] == "monthly" and n not in followed:
            new = hub.create(i["title"], next_body(n, p)); followed.add(n)
            q, _ = parse(new["body"])
            pay[str(new["number"])] = {**q, "status": "waiting", "reminded": None, "body": hashlib.sha256(new["body"].encode()).hexdigest()[:12], "command": 0, "closed": None}
            notes.append(f"Add #{new['number']}")
        if status == "waiting":
            text = reminder(p, today)
            if text: hub.comment(n, text); p["reminded"] = today.isoformat(); notes.append(f"Remind #{n}")
    return notes

def overview(data, today):
    rows = sorted(data["payments"].items(), key=lambda x: (x[1]["due"], int(x[0])))
    wait = [(n, p) for n, p in rows if p["status"] == "waiting"]
    late = [p for _, p in wait if p["due"] < today.isoformat()]
    paid = sorted(((n, p) for n, p in rows if p["status"] == "paid"), key=lambda x: (x[1]["closed"], int(x[0])), reverse=True)
    out = ["# Payments", "", "Made automatically from the payment issues. Don't edit this page by hand.", "", "| | US dollars | Rand |", "|---|---|---|"]
    for name, ps in (("Waiting", [p for _, p in wait]), ("Overdue", late), ("Paid", [p for _, p in paid])):
        out.append(f"| {name} | " + " | ".join(total([p for p in ps if p["currency"] == c], c) for c in ("USD", "ZAR")) + " |")
    if wait:
        out += ["", "## Waiting", "", "| Due | Code | Amount | |", "|---|---|---|---|"]
        out += [f"| {nice(p['due'])}{' **overdue**' if p in late else ''} | {p['code']}{' (monthly)' if p['repeat'] == 'monthly' else ''} | {shown(p)} | [#{n}](../../issues/{n}) |" for n, p in wait]
    if paid:
        out += ["", "## Paid (latest 30)", "", "| Paid | Code | Amount | |", "|---|---|---|---|"]
        out += [f"| {nice(p['closed'])} | {p['code']} | {shown(p)} | [#{n}](../../issues/{n}) |" for n, p in paid[:30]]
    return "\n".join(out) + "\n"

def sponsor():
    """Keeps GitHub's Sponsor button pointing at the link in paypal.txt."""
    path = ".github/FUNDING.yml"
    if paypal():
        with open(path, "w", encoding="utf-8") as f: f.write(f'custom: ["{paypal()}"]\n')
    elif os.path.exists(path): os.remove(path)

def commit(message):
    git = lambda *a: subprocess.run(["git", *a], check=True)
    git("add", "-A", "payments.json", "PAYMENTS.md", ".github")
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0: return print("nothing changed")
    me = ("-c", f"user.name={BOT}", "-c", f"user.email=41898282+{BOT}@users.noreply.github.com")
    git(*me, "commit", "-qm", message)
    for wait in (2, 5, 10, 0):   # the video jobs may be pushing at the same moment
        git(*me, "pull", "-q", "--rebase")
        if subprocess.run(["git", "push", "-q"]).returncode == 0: return print("committed:", message)
        time.sleep(wait)
    raise SystemExit("could not push; the next run will try again")

def main():
    today = dt.datetime.now(SAST).date()
    data = json.load(open("payments.json", encoding="utf-8"))
    try: notes = sync(data, GitHub(), today)
    except subprocess.CalledProcessError as e: raise SystemExit(f"GitHub refused a request: {e.stderr}")
    with open("payments.json", "w", encoding="utf-8") as f: f.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    with open("PAYMENTS.md", "w", encoding="utf-8") as f: f.write(overview(data, today))
    sponsor()
    commit(", ".join(notes)[:200] or "Update the overview")

if __name__ == "__main__": main()
