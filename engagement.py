"""The engagement queue. Commands: post (send the next challenge to copy), comments (YouTube starter comments and a list of new viewer comments), request (save an issue as a file in requests/), check (read the channel and post nothing)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
import queue_tool as q

API = "https://www.googleapis.com/youtube/v3/"
STATE = "engagement_state.json"
NS = {"a": "http://www.w3.org/2005/Atom", "y": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}

def state():
    s = q.load(STATE) if os.path.exists(STATE) else {}
    return {"sent": s.get("sent", []), "commented": s.get("commented", {}), "seen": s.get("seen", [])}

def post():
    s, posts = state(), q.load("engagement.json")["posts"]
    waiting = [p for p in posts if p["title"] not in s["sent"]]
    if waiting:
        p = waiting[0]
        q.tell("Engagement posts to copy", "A practice challenge arrives here three times a week. Leave this issue open.",
               f"@{q.OWNER} **{p['title']}**\n\n**1. Post this** in a Skool group where IT is on topic, or on LinkedIn\n```text\n{p['post']}\n```\n"
               f"**2. A day later, reply to it with the answer**\n```text\n{p['answer']}\n```\nReply to people who answer before you post it. Read the group's rules first.")
        s["sent"].append(p["title"]); q.save(STATE, s); q.commit("Record engagement post sent")
    if len(waiting) <= 3:
        q.tell("Engagement posts are running low", "Add more challenges to `engagement.json`.",
               f"@{q.OWNER} {max(len(waiting) - 1, 0)} challenges are left. Ask Claude or Copilot: \"Read AGENTS.md, then add 12 new challenges to engagement.json in a pull request.\"")

def feed():
    """The channel's newest public videos that belong to 15-Minute Fix."""
    req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={q.CHANNEL}", headers={"User-Agent": "Mozilla/5.0"})
    found = []
    for e in ET.fromstring(urllib.request.urlopen(req, timeout=30).read()).findall("a:entry", NS):
        if q.MARK.lower() not in e.findtext("m:group/m:description", "", NS).lower(): continue
        link = e.find("a:link", NS)
        found.append({"id": e.findtext("y:videoId", "", NS), "title": e.findtext("a:title", "", NS).strip(), "short": "/shorts/" in (link.get("href", "") if link is not None else "")})
    return found

def text_for(video, book, questions):
    """Your own text for this video, or its practice question from the queue, or the general one."""
    return book["videos"].get(video["id"]) or questions.get(video["title"]) or book["short" if video["short"] else "tutorial"]

def sign_in():
    form = {"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"], "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}
    return json.load(q.http("https://oauth2.googleapis.com/token", urllib.parse.urlencode(form).encode()))["access_token"]

def call(token, path, body=None, **params):
    req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params), json.dumps(body).encode() if body else None,
                                 {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))

def author(thread): return thread["snippet"]["topLevelComment"]["snippet"].get("authorChannelId", {}).get("value")

def comments():
    s, book, token, problems = state(), q.load("engagement.json")["comments"], sign_in(), []
    questions = {}
    for folder in ("early", "done"):
        for path in q.glob.glob(f"{folder}/*.json"):
            spec = q.load(path); questions[spec["youtube"]["title"].strip()] = spec["skool"]["post"]
    for v in feed():
        if v["id"] in s["commented"]: continue
        try:
            mine = [t["id"] for t in call(token, "commentThreads", part="snippet", videoId=v["id"], maxResults=100)["items"] if author(t) == q.CHANNEL]
            if not mine:
                body = {"snippet": {"channelId": q.CHANNEL, "videoId": v["id"], "topLevelComment": {"snippet": {"textOriginal": text_for(v, book, questions)}}}}
                mine = [call(token, "commentThreads", body, part="snippet")["id"]]; print("commented on", v["id"])
            s["commented"][v["id"]] = mine[0]; q.save(STATE, s); q.commit(f"Record comment on {v['id']}")   # saved one by one, so none is posted twice
        except urllib.error.HTTPError as e:
            problems.append(f"{v['id']}: {e.code} {e.read().decode(errors='replace')[:300]}")
    try:
        threads = call(token, "commentThreads", part="snippet", allThreadsRelatedToChannelId=q.CHANNEL, order="time", maxResults=100)["items"]
        new = [t for t in threads if t["id"] not in s["seen"] and author(t) != q.CHANNEL]
        if new:
            # Links only: this repository is public, so names and words of viewers stay on YouTube.
            links = "\n".join(f"- https://www.youtube.com/watch?v={t['snippet'].get('videoId', '')}&lc={t['id']}" for t in new)
            q.tell("YouTube comments to answer", "New viewer comments are listed here once a day. Leave this issue open.",
                   f"@{q.OWNER} {len(new)} new. Open each link and answer in your own words.\n\n{links}")
            s["seen"] = (s["seen"] + [t["id"] for t in new])[-1000:]; q.save(STATE, s); q.commit("Record new YouTube comments")
    except urllib.error.HTTPError as e:
        problems.append(f"reading comments: {e.code} {e.read().decode(errors='replace')[:300]}")
    if problems: sys.exit("YouTube refused:\n" + "\n".join(problems))

def request():
    """Save the owner's issue as a file that an agent can work from."""
    number, title = int(os.environ["ISSUE_NUMBER"]), " ".join(os.environ["ISSUE_TITLE"].split(":", 1)[-1].split())
    name = f"{number:04d}.md"
    if os.path.exists(f"requests/done/{name}"): return print("already done")
    first = not os.path.exists(f"requests/{name}")
    os.makedirs("requests", exist_ok=True)
    open(f"requests/{name}", "w", encoding="utf-8").write(f"# {title or 'Request'}\n\nIssue: #{number}. Received: {q.today}\n\n{os.environ['ISSUE_BODY'].strip()}\n")
    q.commit(f"Save request {number}")
    if first:
        q.gh("issue", "comment", str(number), "-R", q.REPO, "--body", f"Saved as `requests/{name}`. It waits there until you start the agent:\n\n1. Open https://codespaces.new/{q.REPO}\n2. In Copilot Chat choose **Agent** and send: `Read AGENTS.md, then do the oldest request in requests/`\n3. Read the pull request and merge it if you are happy.")

def check():
    """Used by the health check. It reads the public channel and changes nothing."""
    videos = feed()
    if not videos: sys.exit("The channel feed answered, but it holds no 15-Minute Fix videos.")
    for v in videos: print("Short   " if v["short"] else "Tutorial", v["id"], v["title"])

if __name__ == "__main__": {"check": check, "post": post, "comments": comments, "request": request}[sys.argv[1]]()
