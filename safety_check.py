# SPDX-FileCopyrightText: 2026 Kayle Matthew McCarthy
# SPDX-License-Identifier: MIT
"""Looks for passwords, keys, private details and unlisted software before anything is published.

python3 safety_check.py            checks every file in the repository
python3 safety_check.py --history  checks everything ever committed

It cannot prove that work is original or that no patent applies. PUBLISHING.md covers those.
"""
import os, re, subprocess, sys

ALLOWED_EMAILS = re.compile(r"(?:^|\.|@)(?:example\.(?:com|org)|users\.noreply\.github\.com|anthropic\.com|github\.com|[a-z.-]*example)$", re.I)
SECRET_FILES = re.compile(r"(?:^|/)(?:\.env(?:\.(?!example$)[^/]+)?|id_(?:rsa|dsa|ecdsa|ed25519)|[^/]+\.(?:pem|key|p12|pfx|jks|keystore)|client_secret[^/]*\.json|credentials\.json)$", re.I)
SECRETS = {
    "a private key": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY",
    "a GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})",
    "a Google key": r"\bAIza[0-9A-Za-z_-]{35}|\bGOCSPX-[A-Za-z0-9_-]{20,}|\b1//0[A-Za-z0-9_-]{30,}",
    "an AWS key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "an AI service key": r"\bsk-[A-Za-z0-9_-]{24,}",
    "a payment key": r"\b[rs]k_live_[A-Za-z0-9]{16,}",
    "a Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "a written-in password": r"(?i)\b(?:password|passwd|secret|api_?key|token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s${}<>]{12,}[\"']",
}


def luhn(digits):
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def problems(line):
    """What is wrong with one line of text. The value itself is never returned, so logs stay clean."""
    found = [name for name, pattern in SECRETS.items() if re.search(pattern, line)]
    for email in re.findall(r"[A-Za-z0-9._%+-]+@((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})\b", line):
        if not ALLOWED_EMAILS.search(email): found.append("an email address")
    for number in re.findall(r"(?<![\w.%/=-])\d(?:[ -]?\d){12,18}(?![\w%/-])", line):
        digits = re.sub(r"\D", "", number)
        if len(digits) == 13 and re.match(r"\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{4}[01]", digits) and luhn(digits): found.append("a South African ID number")
        elif len(digits) >= 14 and digits[0] in "3456" and luhn(digits): found.append("a bank card number")
    if re.search(r"(?<![\w.%/=-])(?:\+27|0)[ -]?[6-8]\d(?:[ -]?\d){7}(?![\w-])", line): found.append("a phone number")
    return sorted(set(found))


def unlisted(requirements, notices):
    names = re.findall(r"^([A-Za-z0-9_.-]+)==", requirements, re.M)
    return [n for n in names if not re.search(rf"^\| {re.escape(n)} \|", notices, re.M | re.I)]


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout.decode("utf-8", "replace")


def main(history):
    bad = []
    if history:
        where = "?"
        for line in git("log", "--all", "-p", "--no-color", "--unified=0", "--format=commit %h").splitlines():
            if line.startswith("commit "): commit = line[7:]
            elif line.startswith("+++ "): where = line[6:]
            elif line.startswith("+"): bad += [f"{where} in commit {commit}: {p}" for p in problems(line[1:])]
        files = set(git("log", "--all", "--format=", "--name-only").splitlines())
    else:
        files = git("ls-files", "-z").strip("\0").split("\0")
        for path in files:
            raw = open(path, "rb").read()
            if b"\0" in raw: continue
            for n, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
                bad += [f"{path} line {n}: {p}" for p in problems(line)]
        read = lambda path: open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        missing = unlisted(read("requirements.txt"), read("THIRD-PARTY.md"))
        bad += [f"requirements.txt: {name} is not listed in THIRD-PARTY.md with its licence" for name in missing]
    bad += [f"{path}: a file that usually holds a secret" for path in files if SECRET_FILES.search(path)]
    for b in sorted(set(bad)): print(f"STOP  {b}")
    print("Not safe to publish yet." if bad else "No passwords, keys, private details or unlisted software found.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main("--history" in sys.argv))
