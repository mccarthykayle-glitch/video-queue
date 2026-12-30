"""The public PayPal.Me link. Payment records are kept in a private repository, never here."""
import os, re

def paypal():
    """The public PayPal.Me link in paypal.txt, or None."""
    try: text = open("paypal.txt", encoding="utf-8").read().strip()
    except FileNotFoundError: return None
    m = re.fullmatch(r"(?:https://)?(?:www\.)?paypal\.(?:me|com/paypalme)/([A-Za-z0-9]{1,20})/?", text, re.I)
    if text and not m: print("paypal.txt does not hold a PayPal.Me link, so it is ignored")
    return f"https://paypal.me/{m.group(1)}" if m else None

def sponsor():
    """Keeps GitHub's Sponsor button pointing at the link in paypal.txt."""
    path = ".github/FUNDING.yml"
    if paypal():
        with open(path, "w", encoding="utf-8") as f: f.write(f'custom: ["{paypal()}"]\n')
    elif os.path.exists(path): os.remove(path)
