import contextlib, io, os, subprocess, tempfile, unittest, urllib.error
from unittest import mock
from http.client import IncompleteRead
import engagement as e, queue_tool as q

REAL_COMMIT = q.commit
ROOT = os.path.dirname(os.path.abspath(__file__))
def thread(id, who): return {"id": id, "snippet": {"videoId": "V", "topLevelComment": {"snippet": {"authorChannelId": {"value": who}}}}}

class Engagement(unittest.TestCase):
    def setUp(self):
        book = q.load(os.path.join(ROOT, "engagement.json")); self.posts = book["posts"]
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)
        self.addCleanup(os.chdir, os.getcwd()); os.chdir(self.dir.name); q.save("engagement.json", book)
        for name in ("tell", "commit"):
            p = mock.patch.object(q, name); setattr(self, name, p.start()); self.addCleanup(p.stop)

    def test_content(self):
        self.assertEqual(len({p["title"] for p in self.posts}), len(self.posts))
        for p in self.posts:
            self.assertTrue(p["title"] and p["post"] and p["answer"]); self.assertNotIn("```", p["post"] + p["answer"])

    def test_each_post_goes_once_and_then_stops(self):
        for _ in range(len(self.posts) + 2): e.post()
        sent = [c for c in self.tell.call_args_list if c[0][0] == "Engagement posts to copy"]
        self.assertEqual(len(sent), len(self.posts)); self.assertEqual(e.state()["sent"], [p["title"] for p in self.posts])

    def test_text_choice(self):
        book = {"short": "S", "tutorial": "T", "videos": {"1": "own"}}
        self.assertEqual([e.text_for(dict(id=i, title=t, short=s), book, {"known": "Q"}) for i, t, s in (("1", "known", True), ("2", "known", True), ("3", "x", True), ("4", "x", False))], ["own", "Q", "S", "T"])

    def comments(self, existing, fail=False):
        posted = []
        def call(token, path, body=None, **k):
            if body:
                if fail: raise urllib.error.HTTPError("u", 403, "no", {}, io.BytesIO(b"commentsDisabled"))
                posted.append(body); return {"id": "new"}
            return {"items": existing if "videoId" in k else [thread("mine", q.CHANNEL), thread("viewer", "someone")]}
        with mock.patch.object(e, "call", call), mock.patch.object(e, "sign_in", return_value="t"), mock.patch.object(e, "feed", return_value=[{"id": "V", "title": "x", "short": True}]):
            try: e.comments(); e.comments()
            except SystemExit as x: return posted, str(x)
        return posted, ""

    def test_comments_once_and_lists_viewers_once(self):
        posted, error = self.comments([]); self.assertEqual((len(posted), error), (1, ""))
        self.assertEqual(self.tell.call_count, 1); self.assertIn("lc=viewer", self.tell.call_args[0][2]); self.assertNotIn("lc=mine", self.tell.call_args[0][2])

    def test_skips_a_video_that_already_has_my_comment(self):
        self.assertEqual(self.comments([thread("old", q.CHANNEL)])[0], []); self.assertEqual(e.state()["commented"], {"V": "old"})

    def test_refusal_is_reported_and_not_recorded(self):
        self.assertIn("commentsDisabled", self.comments([], fail=True)[1]); self.assertEqual(e.state()["commented"], {})

    def test_two_jobs_saving_at_once(self):
        def sh(cmd): subprocess.run(["bash", "-ec", cmd], check=True, capture_output=True)
        me = "git config user.name t; git config user.email t@t; "; nobody = "git config --unset user.name; git config --unset user.email; git config user.useConfigOnly true"
        sh(f"git init -q --bare -b main r.git; git clone -q r.git a; cd a; {me} git checkout -qb main; echo 1 > one; git add -A; git commit -qm one; git push -qu origin main; cd ..; git clone -q r.git b; cd b; {me} cd ../a; {nobody}")
        real, beaten = q.run, []
        def run(*a, **k):
            result = real(*a, **k)
            if "pull" in a and not beaten: beaten.append(1); sh("cd ../b; echo 2 > two; git add -A; git commit -qm two; git push -q")
            return result
        os.chdir("a"); open("three", "w").close()
        with mock.patch.object(q, "run", run), mock.patch.object(q.time, "sleep"): REAL_COMMIT("mine")
        self.assertEqual(subprocess.run(["git", "log", "--format=%s", "origin/main"], capture_output=True, text=True).stdout.split(), ["mine", "two", "one"])

    def read_feed(self, *answers):
        """Read a pretend channel feed. Each answer is bytes that YouTube sends or an error. The last one repeats."""
        left = list(answers)
        def urlopen(*a, **k):
            x = left.pop(0) if len(left) > 1 else left[0]
            if isinstance(x, Exception): raise x
            return io.BytesIO(x)
        with mock.patch.object(q.time, "sleep") as sleep, mock.patch.object(q.urllib.request, "urlopen", side_effect=urlopen) as u:
            try: return q.channel_feed().tag, u.call_count, sleep
            except SystemExit as x: return str(x), u.call_count, sleep

    def test_feed_is_tried_again(self):
        busy = lambda: urllib.error.HTTPError("u", 503, "busy", {}, io.BytesIO())
        for bad in (busy(), TimeoutError("slow"), urllib.error.URLError("no network"), IncompleteRead(b"<fe"), b"", b"<feed>", b"<html/>"):
            with self.subTest(bad=bad): self.assertEqual(self.read_feed(bad, bad, b"<feed/>")[:2], ("feed", 3))

    def test_feed_gives_up_with_a_plain_message(self):
        said, tries, sleep = self.read_feed(urllib.error.HTTPError("u", 503, "busy", {}, io.BytesIO()))
        self.assertIn("503", said); self.assertIn("run this again later", said); self.assertEqual(tries, 8)
        waited = sum(c[0][0] for c in sleep.call_args_list)
        self.assertGreaterEqual(waited, 14 * 60); self.assertLess(waited + tries * 30, 20 * 60)   # the jobs that read the feed stop after 25 minutes

    def check(self, answer):
        """Run the real check on a pretend answer. Gives back what it prints and why it stopped, if it did."""
        with mock.patch.object(q.time, "sleep"), mock.patch.object(q.urllib.request, "urlopen", side_effect=lambda *a, **k: self.answer(answer)), contextlib.redirect_stdout(io.StringIO()) as out:
            try: e.check()
            except SystemExit as x: return out.getvalue(), str(x)
        return out.getvalue(), ""

    def answer(self, x):
        if isinstance(x, Exception): raise x
        return io.BytesIO(x.encode())

    def test_check_lists_only_my_videos(self):
        entry = lambda id, path, by: f'<entry><y:videoId>{id}</y:videoId><title>About {id}</title><link href="https://www.youtube.com/{path}{id}"/><m:group><m:description>{by}</m:description></m:group></entry>'
        head = "<feed " + " ".join(f'xmlns{":" + k if k != "a" else ""}="{v}"' for k, v in e.NS.items()) + ">"
        self.assertEqual(self.check(head + entry("A1", "shorts/", q.MARK) + entry("B2", "watch?v=", q.MARK) + entry("C3", "watch?v=", "other") + "</feed>"), ("Short    A1 About A1\nTutorial B2 About B2\n", ""))
        self.assertIn("holds no 15-Minute Fix videos", self.check(head + "</feed>")[1])

    def test_check_warns_when_youtube_is_down(self):
        out, stopped = self.check(urllib.error.HTTPError("u", 503, "busy", {}, io.BytesIO()))
        self.assertEqual(stopped, ""); self.assertIn("::warning title=YouTube was not checked::", out); self.assertIn("503", out)

    def test_request_is_saved_and_answered_once(self):
        env = {"ISSUE_NUMBER": "12", "ISSUE_TITLE": "Jarvis: more printers", "ISSUE_BODY": "Add `$(x)` please"}
        with mock.patch.dict(os.environ, env), mock.patch.object(q, "gh") as gh:
            e.request(); e.request(); self.assertEqual(gh.call_count, 1)
        text = open("requests/0012.md", encoding="utf-8").read()
        self.assertTrue(text.startswith("# more printers")); self.assertIn("Add `$(x)` please", text)

if __name__ == "__main__": unittest.main()
