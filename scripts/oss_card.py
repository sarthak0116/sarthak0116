"""Regenerate cards/oss-{light,dark}.svg from PRs in other people's repos.

Merged PRs are filled squares. Open PRs are outlines, shown only for owners
where at least one PR is already merged."""
import json, os, re, urllib.request
from collections import Counter

USER = "sarthak0116"
EXCLUDE = {"Suieey/SLATE"}  # team project, not upstream open source
CAP = 14  # squares per row that fit before the legend
PROJECTS = {
    "sugarlabs/musicblocks": ("Music Blocks", "Sugar Labs"),
    "learningequality/kolibri": ("Kolibri", "Learning Equality"),
    "MariaDB/server": ("MariaDB Server", "MariaDB Foundation"),
    "apache/airavata": ("Apache Airavata", "Apache Software Foundation"),
}
THEMES = {
    "light": dict(bg="#ffffff", line="#d0d7de", acc="#1e3a8a", fg="#0d1117", sub="#57606a"),
    "dark": dict(bg="#0d1117", line="#30363d", acc="#3b8bf5", fg="#e6edf3", sub="#8b949e"),
}

def pr_counts(state):
    q = f"author:{USER} is:pr is:{state} -user:{USER}"
    counts, page = Counter(), 1
    while True:
        url = ("https://api.github.com/search/issues?per_page=100&page=%d&q=%s"
               % (page, urllib.request.quote(q)))
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
        if os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
        data = json.load(urllib.request.urlopen(req))
        for it in data["items"]:
            counts["/".join(it["repository_url"].split("/")[-2:])] += 1
        if page * 100 >= data["total_count"]:
            return counts
        page += 1

def outline(x, y, t):
    return (f'<rect x="{x+.75}" y="{y+.75}" width="14.5" height="14.5" rx="3" '
            f'fill="none" stroke="{t["acc"]}" stroke-width="1.5"/>')

def card(rows, t):
    h = 126 + 30 * len(rows)
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="856" height="{h}" viewBox="0 0 856 {h}" '
         f'font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif">\n'
         f'<rect x="0.5" y="0.5" width="855" height="{h-1}" rx="8" fill="{t["bg"]}" stroke="{t["line"]}"/>\n'
         f'<rect x="24" y="24" width="28" height="3" fill="{t["acc"]}"/>\n'
         f'<text x="24" y="60" font-size="24" font-weight="800" letter-spacing="-0.4" fill="{t["fg"]}">Open source</text>\n'
         f'<text x="24" y="86" font-size="13.5" fill="{t["sub"]}">One square per pull request.</text>\n')
    for i, (name, org, n, o) in enumerate(rows):
        y = 126 + 30 * i
        s += (f'<text x="24" y="{y}" font-size="14" font-weight="700" fill="{t["fg"]}">{name}</text>'
              f'<text x="156" y="{y}" font-size="13" fill="{t["sub"]}">{org}</text>')
        s += "".join(f'<rect x="{330+22*k}" y="{y-13}" width="16" height="16" rx="3" fill="{t["acc"]}"/>'
                     for k in range(min(n, CAP)))
        s += "".join(outline(330 + 22 * k, y - 13, t) for k in range(n, min(n + o, CAP)))
        if n + o > CAP:
            s += f'<text x="{330+22*CAP}" y="{y}" font-size="12.5" fill="{t["sub"]}">+{n+o-CAP}</text>'
        s += "\n"
    s += (f'<rect x="640" y="113" width="12" height="12" rx="2" fill="{t["acc"]}"/>'
          f'<text x="660" y="124" font-size="12.5" fill="{t["sub"]}">merged</text>'
          f'<rect x="640.75" y="143.75" width="10.5" height="10.5" rx="2" fill="none" stroke="{t["acc"]}" stroke-width="1.5"/>'
          f'<text x="660" y="154" font-size="12.5" fill="{t["sub"]}">open</text>\n')
    return s + "</svg>\n"

merged, opened = pr_counts("merged"), pr_counts("open")
owners = {r.split("/")[0] for r in merged if r not in EXCLUDE}
rows = []
for repo in sorted(set(merged) | set(opened), key=lambda r: (-merged[r], -opened[r])):
    if repo in EXCLUDE or repo.split("/")[0] not in owners:
        continue
    name, org = PROJECTS.get(repo, (repo.split("/")[1], repo.split("/")[0]))
    rows.append((name, org, merged[repo], opened[repo]))
for mode, t in THEMES.items():
    open(f"cards/oss-{mode}.svg", "w").write(card(rows, t))

alt = "Open source: " + ", ".join(f"{n} merged and {o} open in {name}" for name, _, n, o in rows)
readme = open("README.md").read()
readme = re.sub(r'(cards/oss-light\.svg" width="[^"]*" alt=")[^"]*"', lambda m: m.group(1) + alt + '"', readme)
open("README.md", "w").write(readme)
print(rows)
