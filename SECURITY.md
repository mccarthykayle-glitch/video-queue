# Security

## Report a problem

Use **Security > Report a vulnerability** on this repository if you see it, or the contact details at https://mccarthykayle-glitch.github.io/portfolio/#contact. Please do not put passwords, keys or private details in a public issue.

## How this repository is protected

- **Who can change it:** only its owner and the daily jobs. Each job gets a short-lived key from GitHub, which stops working when the job ends.
- **`main`:** a rule blocks deleting it or rewriting its history.
- **Packages:** `requirements.txt` fixes every Python package to an exact, checksummed version.
- **Secrets:** they belong in **Settings > Secrets and variables > Actions**, never in a file.
- **Safety check:** `safety_check.py` runs on every pull request and every day. It looks for passwords, keys, private details and software with no licence listed.
- **Payments and customers:** kept in a private repository, never here.
