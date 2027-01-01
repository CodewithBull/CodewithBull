"""Refresh only the profile's public-repository activity block.

No private tokens, author email addresses, tracking, analytics, or inferred milestones.
One latest default-branch commit per explicitly listed public repository.
"""
from datetime import datetime
from html import escape
from pathlib import Path
import json
import re
import urllib.request

REPOS = {
    "Sugamdeol/CalcuBite": "CalcuBite (shared)",
    "CodewithBull/bharat-bill-api": "Bharat Bill API",
    "CodewithBull/roommate-expense-tracker": "Hostel Hisab",
    "CodewithBull/esp32-home-energy-monitor": "Bijli Watch",
    "CodewithBull/Nexstock": "Nexstock",
}
START = "<!-- SHIPPING_LOG_START -->"
END = "<!-- SHIPPING_LOG_END -->"
def clean(message):
    line = " ".join(str(message).splitlines()[0].split())[:105] if message else ""
    return escape(line, quote=False).replace("|", "&#124;").replace("[", "&#91;").replace("]", "&#93;").replace("(", "&#40;").replace(")", "&#41;").replace("!", "&#33;").replace("*", "&#42;").replace("_", "&#95;").replace("~", "&#126;").replace("`", "&#96;").replace("\\", "&#92;")

def fetch(repo):
    url = "https://api.github.com/repos/" + repo + "/commits?per_page=1"
    req = urllib.request.Request(url, headers={"User-Agent": "CodewithBull-profile-log", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        data = json.load(response)
    c = data[0]
    sha = c["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid commit SHA")
    date = datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00"))
    return (date, repo, sha, c["commit"]["message"])

def build(entries):
    lines = [START, "| Date (UTC) | Public repository | Latest change |", "| :--- | :--- | :--- |"]
    for date, repo, sha, message in sorted(entries, reverse=True):
        lines.append(f"| {date:%Y-%m-%d} | [{REPOS[repo]}](https://github.com/{repo}) | [{clean(message)}](https://github.com/{repo}/commit/{sha}) |")
    return "\n".join([*lines, END])

def update(old, block):
    if old.count(START) != 1 or old.count(END) != 1 or old.index(START) > old.index(END):
        raise ValueError("Expected one ordered shipping log marker pair")
    return old[:old.index(START)] + block + old[old.index(END)+len(END):]

if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "README.md"
    old = path.read_text(encoding="utf-8")
    # If a repository is unavailable, preserve the verified prior log and fail.
    entries = [fetch(repo) for repo in REPOS]
    new = update(old, build(entries))
    if new != old:
        path.write_text(new, encoding="utf-8")
