import os
import re

templates_dir = r"C:\Users\suhas\Desktop\vinay\votesphere\templates"

# The developer credit line to insert
dev_credit = '        <div class="container mt-1" style="font-size:.8rem;color:var(--text-muted)">Developed By: <a href="mailto:candoanything05@gmail.com" style="color:var(--accent-glow);text-decoration:none">candoanything05@gmail.com</a></div>'

# Files to update (skip vote.html and vote_confirmation.html already done)
files = [
    "verify.html",
    "results.html",
    "register.html",
    "login.html",
    "dashboard.html",
    "blockchain.html",
    "admin.html",
    "index.html",
    "404.html",
]

for fname in files:
    fpath = os.path.join(templates_dir, fname)
    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()

    # Skip if already added
    if "candoanything05@gmail.com" in content:
        print(f"[SKIP] {fname} — already updated")
        continue

    # Find footer closing tag and insert before it
    if "</footer>" in content:
        content = content.replace(
            "</footer>",
            dev_credit + "\n    </footer>",
            1  # only first occurrence
        )
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[OK] Updated {fname}")
    else:
        print(f"[WARN] No </footer> found in {fname}")
