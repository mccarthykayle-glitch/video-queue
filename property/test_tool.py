"""Run from the top folder: python3 -m unittest property.test_tool"""
import copy, glob, os, sys, unittest
sys.path.insert(0, os.getcwd())
from property import tool

GOOD = {"format": "short", "facts": ["duty"], "youtube": {"title": "A test title", "description": "One line."},
        "scenes": [{"chapter": "Tax", "title": "Is there duty?", "kind": "points", "beats": [{"say": "Transfer duty is a tax that you pay when you buy a home. " * 4, "show": "Up to R1,210,000: R0"}, {"say": "The line is R1,210,000 and it is 3% above that.", "show": "3% above"}]}], "guide": ["One.", "Two.", "Three."]}

class Checks(unittest.TestCase):
    def ai(self, change=lambda s: None):
        s = copy.deepcopy(GOOD); change(s); return tool.check(tool.tidy(s), True)
    def test_good(self): self.assertEqual(self.ai(), [])
    def test_invented_amount(self): self.assertIn("not in the facts", self.ai(lambda s: s["guide"].append("It costs R45,000."))[0])
    def test_amount_in_words(self): self.assertIn("digits", self.ai(lambda s: s["guide"].append("It costs forty thousand rand."))[0])
    def test_promise(self): self.assertIn("promises", self.ai(lambda s: s["guide"].append("Approval is guaranteed."))[0])
    def test_link(self): self.assertTrue(self.ai(lambda s: s["guide"].append("See https://x.example")))
    def test_unknown_fact(self): self.assertTrue(self.ai(lambda s: s.update(facts=["made-up"])))
    def test_broken(self): self.assertTrue(tool.check({"format": "short"}))
    def test_queue(self):
        for p in glob.glob("property/queue/*.json"): self.assertEqual(tool.check(tool.load(p)), [], p)

if __name__ == "__main__": unittest.main()
