import os, tempfile, unittest
from unittest import mock
import queue_tool as q, tutorial as t

def script(title="A long lesson", words=60):
    say = " ".join(["word"] * (words // 2)) + "."
    return {"format": "wide", "footer": "15-Minute Fix",
            "youtube": {"title": title, "description": "About it.\n\n{chapters}\n\n© 2027 Kayle McCarthy, 15-Minute Fix. Please don't re-upload."},
            "skool": {"title": "Q", "post": "P"},
            "scenes": [{"chapter": f"Part {n // 3}", "title": f"Scene {n}", "kind": "points", "beats": [{"say": say}, {"say": say}]} for n in range(20)]}

class Tutorial(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)
        self.addCleanup(os.chdir, os.getcwd()); os.chdir(self.dir.name)
        for f in (t.QUEUE, t.DONE, "queue"): os.makedirs(f)
        open(t.TOPICS, "w").write("First topic\nSecond topic\n")
        for name in ("gh", "commit", "tell", "run"):
            p = mock.patch.object(q, name, return_value=""); setattr(self, name, p.start()); self.addCleanup(p.stop)

    def add(self, body):
        with mock.patch.dict(os.environ, {"ISSUE_NUMBER": "5", "ISSUE_BODY": "### Topic or script\n\n" + body}), mock.patch.object(t, "drawn", return_value=[]): t.add()
        return self.gh.call_args_list[0][0][-1]

    def test_check(self):
        self.assertEqual(t.check(script()), [])
        self.assertIn("spoken words", t.check(script(words=20))[0]); self.assertIn("wide", t.check(dict(script(), format="short"))[0])
        self.assertTrue(t.check({})); self.assertTrue(t.check([]))

    def test_a_topic_goes_to_the_top(self):
        self.assertIn("top of the list", self.add("Printer jams\r\n")); self.assertEqual(t.topics(), ["Printer jams", "First topic", "Second topic"])

    def test_a_script_is_queued_once_and_never_for_tomorrow(self):
        import json
        self.assertIn("Queued for", self.add("```json\n" + json.dumps(script()) + "\n```"))
        path, = t.files(t.QUEUE); self.assertGreaterEqual((t.dt.date.fromisoformat(q.day(path)) - q.now.date()).days, 2)
        self.gh.reset_mock(); self.assertIn("already exists", self.add(json.dumps(script())))

    def test_broken_script_is_refused(self): self.assertIn("Not queued", self.add('{"scenes": [')) ; self.assertEqual(t.files(t.QUEUE), [])

    def plain(self, title="A plain lesson"):
        scenes = "\n".join(f"=== Part {n // 3} || Scene {n} || {'terminal' if n == 1 else 'points'}\n- {'word ' * 30}{{DNS|D N S}}. || > ipconfig\n- {'word ' * 30}? [pause]" for n in range(18))
        return f"```\nTOPIC: Second topic\nTITLE: {title}\nABOUT: About it.\nTAGS: #One #Two\nSKOOL: Q\nPOST: P\n{scenes}\n```"

    def test_a_plain_answer_is_queued_and_its_topic_is_done(self):
        self.assertIn("Queued for", self.add("Here it is:\n" + self.plain() + "\nI hope this helps!")); path, = t.files(t.QUEUE); spec = q.load(path); one = spec["scenes"][1]
        self.assertEqual((one["kind"], one["beats"][0]["show"], one["beats"][1]["pause"]), ("terminal", "> ipconfig", 3)); self.assertEqual(t.topics(), ["First topic"])

    def test_a_plain_answer_with_faults_is_refused(self):
        for text in (self.plain().replace("ABOUT: About it.\n", ""), self.plain().replace("=== Part 5", "Now the end:\n=== Part 5", 1), "TITLE: Cut off"):
            self.gh.reset_mock(); self.assertIn("Not queued", self.add(text))
        self.assertEqual(t.files(t.QUEUE), [])

    def test_daily_sends_a_topic_that_copilot_is_not_about_to_write(self):
        open("ask-claude-daily.txt", "w").write("Topic: [type your topic here]\n"); t.daily(); self.assertIn("Topic: Second topic", self.tell.call_args[0][2])

    def test_chapters(self):
        open("c.txt", "w").write("0:00 Start\n0:04 Too soon\n1:30 Middle"); spec = script(); t.with_chapters(spec, "c.txt")
        self.assertIn("0:00 Start\n1:30 Middle\n\n©", spec["youtube"]["description"])

    def make(self):
        def render(path, out): open(out, "w").write("v"); open(out[:-4] + "-chapters.txt", "w").write("0:00 Start")
        with mock.patch.object(t, "render", side_effect=render) as r, mock.patch.object(t.subprocess, "run"): t.make()
        return r.call_count

    def test_one_a_day_and_only_when_due(self):
        for d in ("2000-01-01", "2000-01-02", "2999-01-01"): q.save(f"{t.QUEUE}/{d}-tutorial-x.json", script(d))
        self.assertEqual((self.make(), self.make()), (1, 0)); self.assertEqual(len(t.files(t.QUEUE)), 2)
        feed = open("feed.xml").read(); self.assertIn("2000-01-01-tutorial-x.mp4", feed); self.assertIn("0:00 Start", feed); self.assertNotIn("{chapters}", feed)

if __name__ == "__main__": unittest.main()
