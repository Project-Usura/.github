"""Regenerates the public statistics of the Project-Usura organization.

Writes only aggregate numbers: commit counts, delivered branches (merge commits),
file counts, language shares and last-change dates. It never writes commit
messages, file names, branch names, authors or e-mails.

Usage:
    GH_TOKEN=<token with read access to every repo> python scripts/stats.py

Updates the block between the stats markers in profile/README.md and writes
profile/activity.svg. Standard library only.
"""
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

ORG = "Project-Usura"
ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "profile" / "README.md"
CHART = ROOT / "profile" / "activity.svg"
START, END = "<!-- stats:start -->", "<!-- stats:end -->"
MAX_BARS = 60

# Repositories in the order the README lists them.
REPOS = [
    "usura-game",
    "usura-handbook",
    "usura-clothing",
    "usura-mapping",
    "usura-animation",
    "usura-launcher",
    "usura-backend",
    "usura-web",
]


def api(path):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    req = urllib.request.Request(f"https://api.github.com{path}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "usura-org-stats")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (404, 409):  # missing or empty repository
            return None
        raise


def commits(repo, branch):
    out, page = [], 1
    while True:
        batch = api(f"/repos/{ORG}/{repo}/commits?sha={branch}&per_page=100&page={page}")
        if not batch:
            return out
        for c in batch:
            date = c["commit"]["committer"]["date"]
            out.append((dt.datetime.fromisoformat(date.replace("Z", "+00:00")), len(c["parents"])))
        if len(batch) < 100:
            return out
        page += 1


def repo_stats(repo, now):
    info = api(f"/repos/{ORG}/{repo}")
    if info is None:
        return None
    branch = info["default_branch"]
    cs = commits(repo, branch)
    tree = api(f"/repos/{ORG}/{repo}/git/trees/{branch}?recursive=1")
    files = sum(1 for t in (tree or {}).get("tree", []) if t["type"] == "blob")
    langs = api(f"/repos/{ORG}/{repo}/languages") or {}
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:3]
    last = max((d for d, _ in cs), default=None)
    return {
        "name": repo,
        "private": info["private"],
        "commits": len(cs),
        "last30": sum(1 for d, _ in cs if (now - d).days < 30),
        "merges": sum(1 for _, p in cs if p > 1),
        "files": files,
        "files_truncated": bool((tree or {}).get("truncated")),
        "languages": [(k, round(100 * v / total)) for k, v in top],
        "last": last,
        "dates": [d for d, _ in cs],
    }


def chart(stats, now):
    """Commit bars since the first commit: one bar per day while the history is
    short, one per week after that, at most MAX_BARS bars."""
    dates = [d for s in stats for d in s["dates"]]
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    first = min(dates).replace(hour=0, minute=0, second=0, microsecond=0) if dates else today
    span = (today - first).days + 1
    step = 1 if span <= 60 else 7
    n = min(MAX_BARS, max(14, -(-span // step)))
    starts = [today - dt.timedelta(days=step * (n - 1 - i)) for i in range(n)]
    counts = [0] * n
    for d in dates:
        i = n - 1 - (today - d.replace(hour=0, minute=0, second=0, microsecond=0)).days // step
        if 0 <= i < n:
            counts[i] += 1
    unit = "day" if step == 1 else "week"
    w, h, left, right, top, bottom = 820, 220, 48, 16, 34, 30
    bw = (w - left - right) / n
    peak = max(counts) or 1
    ink, paper, faded, ember, gold = "#101719", "#F4EFE2", "#AAB5B1", "#FF7A2E", "#E9DFC4"
    font = 'font-family="Segoe UI, Helvetica, Arial, sans-serif"'
    p = [f'<rect width="{w}" height="{h}" fill="{ink}"/>']
    p.append(f'<text x="{left}" y="22" fill="{paper}" font-size="14" font-weight="600" {font}>Commits per {unit}, all repositories</text>')
    base = h - bottom
    for frac in (0.5, 1.0):
        y = base - (base - top) * frac
        p.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="{faded}" stroke-opacity="0.18"/>')
        p.append(f'<text x="{left - 8}" y="{y + 4:.1f}" fill="{faded}" font-size="11" text-anchor="end" {font}>{round(peak * frac)}</text>')
    gap = 2 if bw > 8 else 1
    for i, c in enumerate(counts):
        bh = (base - top) * c / peak
        x = left + i * bw + gap
        p.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="{bw - 2 * gap:.1f}" height="{bh:.1f}" fill="{ember}"><title>{starts[i]:%Y-%m-%d}: {c}</title></rect>')
    p.append(f'<line x1="{left}" y1="{base}" x2="{w - right}" y2="{base}" stroke="{gold}" stroke-width="1.5"/>')
    every = max(1, round(n / 7))
    for i in range(n - 1, -1, -every):
        x = left + i * bw + bw / 2
        p.append(f'<text x="{x:.1f}" y="{h - 10}" fill="{faded}" font-size="11" text-anchor="middle" {font}>{starts[i]:%b %d}</text>')
    CHART.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="Commits per {unit}">{"".join(p)}</svg>\n',
        encoding="utf-8",
    )


def badge(label, value, color="FF7A2E"):
    def esc(s):
        return str(s).replace("-", "--").replace("_", "__").replace(" ", "%20")

    return f"![{label}: {value}](https://img.shields.io/badge/{esc(label)}-{esc(value)}-{color}?style=flat-square&labelColor=101719)"


def block(stats, now):
    total = sum(s["commits"] for s in stats)
    last30 = sum(s["last30"] for s in stats)
    merges = sum(s["merges"] for s in stats)
    files = sum(s["files"] for s in stats)
    trunc = any(s["files_truncated"] for s in stats)
    lines = [
        START,
        "",
        " ".join(
            [
                badge("commits", f"{total:,}"),
                badge("last 30 days", f"{last30:,} commits"),
                badge("branches delivered", f"{merges:,}"),
                badge("files", f"{files:,}{'+' if trunc else ''}"),
                badge("repositories", len(stats)),
            ]
        ),
        "",
        '<img src="https://raw.githubusercontent.com/Project-Usura/.github/main/profile/activity.svg" alt="Commits per week across all repositories" width="820">',
        "",
        "| Repository | Commits | Last 30 days | Branches delivered | Files | Languages | Last change |",
        "|---|--:|--:|--:|--:|---|---|",
    ]
    for s in stats:
        langs = ", ".join(f"{k} {v}%" for k, v in s["languages"]) or "—"
        last = s["last"].strftime("%Y-%m-%d") if s["last"] else "—"
        f = f"{s['files']:,}{'+' if s['files_truncated'] else ''}"
        lines.append(f"| {s['name']} | {s['commits']:,} | {s['last30']:,} | {s['merges']:,} | {f} | {langs} | {last} |")
    lines += [
        "",
        f"<sub>Default branches only. A delivered branch is a merge into the default branch. "
        f"Updated daily; last run {now:%Y-%m-%d %H:%M} UTC.</sub>",
        "",
        END,
    ]
    return "\n".join(lines)


def main():
    now = dt.datetime.now(dt.timezone.utc)
    stats = []
    for name in REPOS:
        s = repo_stats(name, now)
        if s is None:
            print(f"cannot read {name}: the token needs read access to every repository", file=sys.stderr)
            return 1
        stats.append(s)
    chart(stats, now)
    text = README.read_text(encoding="utf-8")
    a, b = text.index(START), text.index(END) + len(END)
    README.write_text(text[:a] + block(stats, now) + text[b:], encoding="utf-8")
    print(f"ok: {sum(s['commits'] for s in stats)} commits in {len(stats)} repositories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
