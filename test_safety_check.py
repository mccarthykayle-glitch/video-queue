# SPDX-FileCopyrightText: 2026 Kayle Matthew McCarthy
# SPDX-License-Identifier: MIT
"""The made-up values are joined at run time, so this file does not trip its own check."""
import unittest
from safety_check import SECRET_FILES, luhn, problems, unlisted


class SafetyCheck(unittest.TestCase):
    def test_finds_secrets(self):
        for line in ("ghp" + "_" + "a1" * 18, "-----BEGIN " + "RSA PRIVATE KEY-----", "AKIA" + "ABCDEFGH12345678", "pass" + 'word = "correct-horse-battery"'):
            self.assertTrue(problems(line), line[:6])

    def test_finds_private_details(self):
        self.assertEqual(problems("mail someone" + "@gmail.com"), ["an email address"])
        self.assertEqual(problems("call 082 " + "123 4567"), ["a phone number"])
        self.assertEqual(problems("card 4111 1111 " + "1111 1111"), ["a bank card number"])
        self.assertEqual(problems("id 800101" + "5009087"), ["a South African ID number"])

    def test_leaves_normal_text_alone(self):
        for line in ("Ping 192.168.0.1 at 2027-01-01T15:00:00Z", "sha256:" + "0123456789" * 6 + "abcd", "GH_TOKEN: ${{ github.token }}", "ends 169.254.10.20", "you@example.com"):
            self.assertEqual(problems(line), [], line)

    def test_never_shows_the_secret(self):
        self.assertNotIn("a1a1", " ".join(problems("ghp" + "_" + "a1" * 18)))

    def test_files_and_licences(self):
        self.assertTrue(SECRET_FILES.search("keys/upload.jks") and SECRET_FILES.search(".env"))
        self.assertFalse(SECRET_FILES.search(".env.example") or SECRET_FILES.search("README.md"))
        self.assertEqual(unlisted("numpy==1.0 \\\nnew-thing==2.0", "| numpy | BSD |"), ["new-thing"])
        self.assertTrue(luhn("4111" + "1111" * 3))


if __name__ == "__main__":
    unittest.main()
