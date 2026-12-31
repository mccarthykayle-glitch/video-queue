"""First Door SA: one property Short and guide a day. Run from the top folder of the repository.
make: make the next due video and publish the website. build: rebuild the website. verify: check every waiting script.
write: ask Copilot for one script. accept: check it and queue it. add: queue a script from the form."""
import datetime as dt, glob, html, json, os, re, shutil, subprocess, sys
from email.utils import format_datetime
sys.path.insert(0, os.getcwd())
from queue_tool import OWNER, REPO, commit, day, gh, load, now, run, save, tell, today

HOME = "https://mccarthykayle-glitch.github.io/video-queue/property/"
MARK = "Kayle McCarthy, First Door SA"
COLORS = {"BG": "#17193a", "PANEL": "#252855", "SOFT": "#b3b6d6", "MINT": "#ffc83d"}
FACTS = load("property/data/facts.json")
TAIL = f"\n\nFree guide and calculator: {HOME}\n\nGeneral information, not financial or legal advice.\n\n#FirstTimeBuyer #SouthAfrica #Property\n\n© {now.year} {MARK}. Please don't re-upload."
STALE = 120   # days before the facts must be checked again

def paths(*folders): return [p for f in folders for p in sorted(glob.glob(f"property/{f}/*.json"))]
def slug(p): return os.path.basename(p)[11:-5]
def shown(t): return re.sub(r"\{([^|}]*)\|[^}]*\}", r"\1", t)
def spoken(t): return re.sub(r"\{[^|}]*\|([^}]*)\}", r"\1", t)
def numbers(text): return {re.sub(r"\D", "", n).lstrip("0") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}

def check(s, strict=False):
    """Reasons that a script cannot be used. strict: written by an AI, so every amount must come from facts.json."""
    try:
        yt, beats = s["youtube"], [b for c in s["scenes"] for b in c["beats"]]
        text = [yt["title"], yt["description"], *s["guide"], *(c["title"] for c in s["scenes"]), *(c["chapter"] for c in s["scenes"]), *(b["say"] for b in beats)]
        if not all(isinstance(t, str) and t.strip() for t in text): return ["some text is empty"]
        text += [b["show"] for b in beats if b.get("show")]
        bad = []
        if s.get("format") != "short": bad.append('"format" must be "short"')
        if len(yt["title"]) > 60: bad.append("the title is over 60 characters")
        if re.search("[<>]", " ".join(text)): bad.append("remove < and >")
        if any(b.get("audio") for b in beats): bad.append("recordings are not supported")
        n = len(" ".join(spoken(b["say"]) for b in beats).split())
        if not 45 <= n <= 130: bad.append(f"{n} spoken words; aim for 60 to 100")
        if not s["facts"] or set(s["facts"]) - set(FACTS): bad.append('"facts" must name entries in facts.json')
        if not 3 <= len(s["guide"]) <= 8: bad.append('"guide" must have 3 to 8 paragraphs')
        if strict and not bad:
            every = " ".join(text).replace(yt["description"], yt["description"].replace(TAIL, ""))
            extra = {x for x in numbers(every) - numbers(" ".join(FACTS[f]["text"] for f in s["facts"])) if len(x) > 1}
            if extra: bad.append("these numbers are not in the facts: " + ", ".join(sorted(extra)))
            if re.search(r"\b(hundred|thousand|million|per ?cent)\b", every, re.I): bad.append("write amounts in digits, exactly as in the facts")
            if re.search(r"https?://|www\.|guarantee|get rich|risk.free", every, re.I): bad.append("remove links and promises")
        return bad
    except (KeyError, TypeError, AttributeError) as e: return [f"a part is missing or in the wrong place: {e}"]

def frames(path):
    os.makedirs("tmp", exist_ok=True)
    r = subprocess.run([sys.executable, "make_video.py", path, "tmp/check.mp4", "--frames"], capture_output=True, text=True)
    return r.stderr.strip().split("\n")[-1][:300] if r.returncode else ""

def verify():
    failed, days, titles = False, [day(p) for p in paths("queue", "done")], [load(p)["youtube"]["title"].lower() for p in paths("queue", "done")]
    for p in paths("queue"):
        s = load(p); bad = check(s, bool(s.get("by")))
        if days.count(day(p)) > 1: bad.append("another script has this date")
        if titles.count(s["youtube"]["title"].lower()) > 1: bad.append("another script has this title")
        if not bad and os.path.exists("kokoro-v1.0.onnx") and (f := frames(p)): bad.append(f)
        print(p, "; ".join(bad) or "OK"); failed |= bool(bad)
    sys.exit(failed)

# --- website -------------------------------------------------------------
def rich(t): return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(t))

def build():
    """Write one page for each guide, the list on the home page, and the sitemap."""
    guides = [(slug(p), load(p)) for p in paths("done", "queue") if check(load(p), bool(load(p).get("by"))) == [] and (not load(p).get("by") or day(p) <= today)]
    shell = open("property/data/guide.html", encoding="utf-8").read()
    channel = open("property/data/channel.txt").read().strip()
    os.makedirs("property/guides", exist_ok=True)
    for name, s in guides:
        yt = s["youtube"]; blurb = yt["description"].split("\n")[0]
        src = "".join(f'<li><a href="{html.escape(FACTS[f]["url"])}">{html.escape(FACTS[f]["source"])}</a>, checked {FACTS[f]["checked"]}</li>' for f in s["facts"])
        watch = f'<p><a class="button" href="https://github.com/{REPO or "mccarthykayle-glitch/video-queue"}/releases/tag/property-{name}">Get the short video</a></p>' if s.get("made") else ""
        page = shell
        for k, v in {"TITLE": html.escape(yt["title"]), "BLURB": html.escape(blurb), "BODY": "\n".join(f"<p>{rich(t)}</p>" for t in s["guide"]), "SOURCES": src, "WATCH": watch, "URL": f"{HOME}guides/{name}.html"}.items(): page = page.replace(f"[[{k}]]", v)
        open(f"property/guides/{name}.html", "w", encoding="utf-8").write(page)
    cards = "\n".join(f'<li><a href="guides/{n}.html"><b>{html.escape(s["youtube"]["title"])}</b><span>{html.escape(s["youtube"]["description"].split(chr(10))[0])}</span></a></li>' for n, s in guides)
    p = "property/index.html"; t = open(p, encoding="utf-8").read()
    t = re.sub(r"(<!--guides-->).*?(<!--/guides-->)", lambda m: f"{m[1]}\n{cards}\n{m[2]}", t, flags=re.S)
    link = f'<a href="{html.escape(channel)}">Watch on YouTube</a>' if channel.startswith("https://www.youtube.com/") else ""
    t = re.sub(r"(<!--channel-->).*?(<!--/channel-->)", lambda m: m[1] + link + m[2], t, flags=re.S)
    open(p, "w", encoding="utf-8").write(t)
    urls = [HOME] + [f"{HOME}guides/{n}.html" for n, _ in guides]
    open("property/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>\n")
    print(len(guides), "guides on the website")

def publish():
    """A commit made by a workflow does not always refresh GitHub Pages, so ask for it."""
    r = subprocess.run(["gh", "api", "-X", "POST", f"repos/{REPO}/pages/builds"], capture_output=True, text=True)
    print("website refresh:", "asked" if r.returncode == 0 else r.stderr.strip()[:200])

# --- video ---------------------------------------------------------------
def feed(s, name, size):
    e = html.escape; yt = s["youtube"]; tag = f"property-{name}"; f = "property/feed.xml"
    item = f'<item><title>{e(yt["title"])}</title><description>{e(yt["description"])}</description><link>{HOME}guides/{name}.html</link><guid isPermaLink="false">{tag}</guid><pubDate>{format_datetime(now)}</pubDate><enclosure url="https://github.com/{REPO}/releases/download/{tag}/{tag}.mp4" length="{size}" type="video/mp4"/></item>'
    old = re.findall(r"<item>.*?</item>", open(f, encoding="utf-8").read(), re.S) if os.path.exists(f) else []
    open(f, "w", encoding="utf-8").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>First Door SA</title><link>{HOME}</link><description>Free help for first-time home buyers in South Africa</description>\n' + "\n".join([item] + old[:14]) + "\n</channel></rss>\n")

def make():
    due = [p for p in paths("queue") if day(p) <= today]
    if not due or any(load(p).get("made") == today for p in paths("done")): print("nothing is due"); build(); commit("Refresh the property website"); return publish()
    p = due[0]; s = load(p); name = slug(p); tag = f"property-{name}"
    if bad := check(s, bool(s.get("by"))): sys.exit(f"{p}: " + "; ".join(bad))
    save("tmp-property.json", s | {"colors": COLORS})
    run(sys.executable, "make_video.py", "tmp-property.json", f"{tag}.mp4"); os.remove("tmp-property.json")
    open("notes.md", "w", encoding="utf-8").write(s["youtube"]["description"])
    subprocess.run(["gh", "release", "delete", tag, "-R", REPO, "--yes", "--cleanup-tag"], capture_output=True)
    gh("release", "create", tag, f"{tag}.mp4", f"{tag}.srt", "-R", REPO, "--title", s["youtube"]["title"], "--notes-file", "notes.md", "--latest=false")
    feed(s, name, os.path.getsize(f"{tag}.mp4"))
    s["made"] = today; os.makedirs("property/done", exist_ok=True); os.remove(p); save(f"property/done/{os.path.basename(p)}", s)
    build(); commit(f"Make {tag}"); publish(); print("made", tag)

# --- new scripts ---------------------------------------------------------
def topics(): return [t.strip() for t in open("property/data/topics.txt", encoding="utf-8") if t.strip()]
def titles(): return [load(p)["youtube"]["title"] for p in paths("done", "queue")]
def request(topic, keys):
    facts = "\n".join(f"- {k}: {FACTS[k]['text']}" for k in keys)
    return f"""Write one YouTube Short script and one short guide for First Door SA. It gives free, honest help to South Africans who struggle to buy their first home.

Topic: {topic}

FACTS. These are the only facts, amounts, rates and dates that you may use. Do not add any others. Write amounts in digits, exactly as below:
{facts}

Rules:
- 60 to 100 spoken words. A strong first line, 2 or 3 useful steps, then one question for the viewer.
- Plain British or South African English. Short sentences. Kind, not salesy. Many readers are under money pressure, so never shame them.
- Never promise approval, savings or profit. Never tell anyone to borrow, invest or sign. No invented people, stories or results. No links.
- "say" is spoken. "show" is short text on screen, up to 34 characters.
- For letters that a voice reads wrongly, write {{SARS|sars}} or {{PPRA|P P R A}} in "say".
- "guide" is 4 or 5 short paragraphs for the website. **Bold** is allowed.
- Do not repeat these titles: {"; ".join(titles())}

Answer with only this JSON, filled in:
{{"format":"short","facts":{json.dumps(keys)},
 "youtube":{{"title":"under 60 characters","description":"One sentence."}},
 "scenes":[{{"chapter":"One word","title":"Short heading","kind":"points","beats":[{{"say":"...","show":"..."}}]}}],
 "guide":["...","...","...","..."]}}"""

def next_topic():
    line = (topics() or ["One small step towards a first home that is not in the list of titles | " + " ".join(FACTS)])[0]
    topic, _, keys = line.partition("|")
    return topic.strip(), [k for k in keys.split() if k in FACTS] or list(FACTS)

def tidy(raw):
    s = {k: raw[k] for k in ("format", "facts", "youtube", "scenes", "guide")} | {"footer": "First Door SA", "by": "ai"}
    s["youtube"] = {"title": s["youtube"]["title"].strip(), "description": s["youtube"]["description"].split("\n")[0].strip() + TAIL}
    return s

def write():
    if len(paths("queue")) >= 10: return print("ten or more scripts are waiting, so none is needed")
    old = [k for k, f in FACTS.items() if (now.date() - dt.date.fromisoformat(f["checked"])).days > STALE]
    if old: sys.exit("facts are too old to use: " + ", ".join(old))
    out, problem, (topic, keys) = "new-property.json", "", next_topic()
    for _ in range(2):
        if os.path.exists(out): os.remove(out)
        subprocess.run(["copilot", "-p", f"Create one file, {out}. Change no other file.\n\n" + request(topic, keys) + problem, "--allow-tool=write", "--no-ask-user"], timeout=600)
        try: bad = check(tidy(load(out)), True)
        except (OSError, json.JSONDecodeError, KeyError, TypeError, AttributeError) as e: bad = [f"no usable JSON file was written: {e}"]
        if not bad: return print("written")
        print("not usable:", "; ".join(bad)); problem = "\n\nYour last try was not usable: " + "; ".join(bad)
    os.path.exists(out) and os.remove(out); sys.exit("Copilot did not write a usable script")

def queue(raw):
    """Check an AI script, give it the next free date (never sooner than two days away) and save it. Returns (path, problem)."""
    try: s = tidy(raw)
    except (KeyError, TypeError, AttributeError) as e: return "", f"a part is missing: {e}"
    if bad := check(s, True): return "", "; ".join(bad)
    if s["youtube"]["title"].lower() in [t.lower() for t in titles()]: return "", "this title was used before"
    d = max([now.date() + dt.timedelta(days=1)] + [dt.date.fromisoformat(day(p)) for p in paths("queue", "done")]) + dt.timedelta(days=1)
    name = re.sub(r"[^a-z0-9]+", "-", s["youtube"]["title"].lower()).strip("-")[:40].strip("-") or "guide"
    if name in [slug(p) for p in paths("queue", "done")]: name += f"-{d:%m%d}"
    path = f"property/queue/{d}-{name}.json"; save(path, s)
    if f := frames(path): os.remove(path); return "", f + ". Use shorter text on screen"
    return path, ""

def announce(path):
    s = load(path); said = "\n".join("- " + shown(b["say"]) for c in s["scenes"] for b in c["beats"])
    tell("Property: read these before they post", "An AI wrote these. Its amounts were checked against facts.json, but nobody has checked the rest. Read each one. Leave this issue open.",
         f"@{OWNER} **{s['youtube']['title']}** posts on {day(path)}.\n\n{said}\n\n**The guide**\n\n" + "\n\n".join(s["guide"]) + f"\n\n**Not right?** [Open the file](https://github.com/{REPO}/blob/main/{path}) and delete it before {day(path)}.")

def accept():
    path, bad = queue(load("incoming/new-property.json"))
    if bad: sys.exit(bad)
    rest = topics()[1:]; open("property/data/topics.txt", "w", encoding="utf-8").write("".join(t + "\n" for t in rest))
    shutil.rmtree("incoming"); commit(f"Queue {os.path.basename(path)[:-5]}"); announce(path)

def add():
    number = os.environ["ISSUE_NUMBER"]; m = re.search(r"\{.*\}", os.environ["ISSUE_BODY"], re.S)
    try: path, bad = queue(json.loads(m[0])) if m else ("", "I found no script")
    except json.JSONDecodeError as e: path, bad = "", f"the script is not complete JSON (line {e.lineno})"
    if bad: return gh("issue", "comment", number, "-R", REPO, "--body", f"Not queued: {bad}. Paste that sentence back to the AI, then edit this issue with its new answer.")
    commit(f"Queue {os.path.basename(path)[:-5]}"); announce(path)
    gh("issue", "comment", number, "-R", REPO, "--body", f"Queued for {day(path)}."); gh("issue", "close", number, "-R", REPO)

def prompt():
    """Write ask-any-ai.txt, for ChatGPT, Gemini, Manus or Claude."""
    open("property/ask-any-ai.txt", "w", encoding="utf-8").write(request("[type your topic here]", list(FACTS)) + '\n\nIn "facts", keep only the names of the facts that you used.\n')

def failed():
    tell("Property: a job needs a look", "The property queue writes here when a job fails. Leave this issue open.",
         f"@{OWNER} a property job failed on {today}. Videos that are already queued are not lost. If it says that facts are too old, ask Claude to check property/data/facts.json. If Copilot failed, this month's free credits may be used up. Details: https://github.com/{REPO}/actions/runs/{os.environ['GITHUB_RUN_ID']}")

if __name__ == "__main__": {f.__name__: f for f in (make, build, verify, write, accept, add, prompt, failed)}[sys.argv[1]]()
