# Safety check

A free check to run before you put code on GitHub. It looks for passwords, secret keys, email addresses, phone numbers, South African ID numbers, bank card numbers and Python packages with no licence listed. It never prints the secret it found, only the file and line.

It needs Python 3 and git, and nothing else.

## Use it in your own repository

1. Copy `safety_check.py`, `test_safety_check.py` and `LICENSE-MIT.txt` into the top folder.
2. Copy `.github/workflows/17-safety-check.yml` into your own `.github/workflows` folder. GitHub then runs it on every pull request and every morning.
3. To run it yourself:

```
python3 safety_check.py
python3 safety_check.py --history
```

The second line checks everything ever committed.

If you have a `requirements.txt` with fixed versions, list each package and its licence in `THIRD-PARTY.md`, in rows like `| numpy | BSD-3-Clause |`. To allow an email address that is meant to be public, add its domain to `ALLOWED_EMAILS`.

## What it can't do

It can miss things, and it can flag something harmless. It can't tell whether work is copied or covered by a patent. If it finds a real password or key, change that password or key first: deleting the file does not remove it from old commits.

## Licence

The three files listed in [LICENSE-MIT.txt](LICENSE-MIT.txt) are free to use, change and share under the MIT licence. The rest of this repository is not: see [LICENSE](LICENSE).
