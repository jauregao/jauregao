"""Build the "red squares" profile README assets.

Requirements: Python 3.10+, Pillow, and an authenticated GitHub CLI (`gh`).
Usage: python scripts/generate.py
"""

import datetime as dt
import io
import json
import math
import subprocess
import textwrap
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageEnhance, ImageOps

LOGIN = "jauregao"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

BG, PANEL = "#110607", "#1c0a0b"
RED, DEEP, DARK, SOFT = "#ff2b2b", "#b3121a", "#4a0d10", "#ff7a70"
TEXT, MUTED = "#f6eded", "#a68b8c"
FONT = "ui-monospace,'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',monospace"
W = 860

# 5x7 bitmap letters for the name.
GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 11001 10101 10011 10011 10001",
    "D": "11110 10001 10001 10001 10001 10001 11110",
}

STACK = [
    ("Node.js", "JS", "#5fa04e"), ("TypeScript", "TS", "#3178c6"), ("NestJS", "Ne", "#e0234e"),
    ("React", "Re", "#61dafb"), ("Next.js", "N", "#f6eded"), ("PostgreSQL", "Pg", "#6c9bd2"),
    ("Prisma", "Pr", "#8fa3bf"), ("Docker", "Dk", "#2496ed"), ("AWS", "aws", "#ff9900"),
    ("Jest", "Je", "#c63d5a"), ("Express", "ex", "#d0d0d0"), ("MongoDB", "Mg", "#47a248"),
    ("Redis", "Rd", "#ff6a5c"), ("JavaScript", "JS", "#f7df1e"), ("MySQL", "My", "#5d9bc0"),
    ("Linux", ">_", "#fcc624"), ("Tailwind", "Tw", "#38bdf8"), ("Git", "git", "#f05032"),
    ("Actions", "GA", "#58a6ff"), ("C#", "C#", "#b180d7"), (".NET", ".N", "#8b6cf0"),
    ("Java", "Jv", "#f89820"), ("Spring", "Sp", "#6db33f"), ("Angular", "Ng", "#ff5a79"),
    ("Python", "Py", "#ffd43b"),
]

PROJECTS = [
    ("product-manager", "jauregao/desafio-tec-coderlab",
     "Product management app: NestJS + Prisma API and a React Router front end.",
     "TypeScript", ["nestjs", "prisma", "postgres"]),
    ("move-backend", "Move-HandsOn/move-backend",
     "API of Move, a social network for athletes.",
     "TypeScript", ["nestjs", "prisma", "jwt"]),
    ("finance-control", "jauregao/finance-control",
     "Personal finance app: NestJS/PostgreSQL API with web, mobile and desktop clients.",
     "TypeScript", ["next", "expo", "electron"]),
    ("ticket-sales-system", "jauregao/ticket-sales-system",
     "Ticket sales system.",
     "TypeScript", []),
]

LINKS = [("resume", "Resume"), ("linkedin", "LinkedIn"), ("email", "Email"),
         ("portfolio", "Portfolio"), ("whatsapp", "WhatsApp")]

QUERY = """{user(login:"%s"){location avatarUrl(size:460)
pullRequests{totalCount} issues{totalCount}
repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100,isFork:false){totalCount
nodes{stargazerCount primaryLanguage{name}}}
contributionsCollection{totalCommitContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}""" % LOGIN


def fetch():
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}"],
                         check=True, capture_output=True).stdout
    return json.loads(out.decode("utf-8"))["data"]["user"]


def text(x, y, value, size=13, fill=TEXT, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(str(value))}</text>')


def rect(x, y, w, h, fill, rx=1.5, cls="", delay=None, extra=""):
    attrs = f' class="{cls}"' if cls else ""
    if delay is not None:
        attrs += f' style="animation-delay:{delay:.2f}s"'
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}"{attrs} {extra}/>')


def svg(name, width, height, body, label):
    # Animations only describe the entrance, so the resting state is always visible.
    style = f"""text{{font-family:{FONT}}}
.p{{animation:pop .45s ease-out backwards;transform-box:fill-box;transform-origin:center}}
.g{{animation:grow .7s ease-out backwards;transform-box:fill-box;transform-origin:bottom}}
.f{{animation:fade .6s ease-out backwards}}
.b{{animation:blink 1.6s steps(1) infinite}}
@keyframes pop{{from{{opacity:0;transform:scale(0)}}}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
@keyframes fade{{from{{opacity:0}}}}
@keyframes blink{{50%{{opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    (ASSETS / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
        f"<title>{escape(label)}</title><style>{style}</style>"
        f'<rect width="{width}" height="{height}" rx="12" fill="{BG}"/>{body}</svg>\n',
        encoding="utf-8", newline="\n")


def heading(title, command, x=24, y=34):
    return (rect(x, y - 10, 10, 10, RED, cls="b") + text(x + 18, y, title, 15, weight=700)
            + text(x + 30 + len(title) * 9, y, command, 12, MUTED))


def portrait(url, x0, y0, cells=62, step=3.9):
    with urllib.request.urlopen(url) as response:
        image = Image.open(io.BytesIO(response.read())).convert("L").resize((460, 460))
    # Hand-drawn silhouette of the current avatar; adjust if the photo changes.
    mask = Image.new("L", (460, 460), 0)
    ImageDraw.Draw(mask).polygon(
        [(195, 14), (270, 14), (318, 50), (340, 110), (340, 165), (348, 195), (336, 240),
         (312, 282), (305, 305), (345, 325), (432, 362), (460, 405), (460, 460), (0, 460),
         (0, 402), (45, 362), (125, 322), (165, 300), (160, 272), (138, 238), (124, 190),
         (133, 165), (128, 110), (150, 50)], fill=255)
    image = ImageOps.autocontrast(image, cutoff=1, mask=mask)
    image = ImageEnhance.Sharpness(image).enhance(2.0)
    small = image.resize((cells, cells), Image.LANCZOS)
    inside = mask.resize((cells, cells), Image.LANCZOS)
    palette = ["#2a0a0c", "#4f0f13", "#7d151a", "#ab1b20", "#d92426", "#ff3b36", "#ff7a6e", "#ffb3a8"]
    out = []
    for row in range(cells):
        for col in range(cells):
            if inside.getpixel((col, row)) < 128:
                continue
            level = (small.getpixel((col, row)) / 255) ** 0.95
            out.append(rect(x0 + col * step, y0 + row * step, step - 0.7, step - 0.7,
                            palette[min(7, int(level * 8))], rx=0.6, cls="p",
                            delay=row * 0.025 + ((col * 7) % 11) * 0.02))
    return "".join(out)


def hero(user):
    body = portrait(user["avatarUrl"], 22, 20)
    name, cell, x = "AMANDA", 13.2, 298
    for index, letter in enumerate(name):
        for row, bits in enumerate(GLYPHS[letter].split()):
            for col, bit in enumerate(bits):
                if bit == "1":
                    body += rect(x + col * cell, 46 + row * cell, cell - 2.2, cell - 2.2,
                                 SOFT if row < 1 else RED, cls="p",
                                 delay=0.3 + index * 0.12 + row * 0.04)
        x += 5 * cell + 24.6
    body += text(300, 172, "Full Stack Software Engineer", 19, weight=700)
    body += text(300, 197, "Back-end engineering and software architecture", 14, MUTED)
    body += text(300, 221, "Technical Lead @ Tecnopuc / PUCRS", 14, SOFT)
    body += rect(300, 237, 8, 8, RED, cls="b") + text(316, 245, user["location"], 12, MUTED)
    svg("hero", W, 282, body, "Amanda Oliveira, Full Stack Software Engineer, Technical Lead at Tecnopuc / PUCRS")


def about(total):
    rows = [
        ("HEAD -> main", "leading the tech side @ Tecnopuc / PUCRS", "now"),
        ("", "build APIs, web products and scalable systems with Node.js + TypeScript", "daily"),
        ("", "focus on clarity, security, maintainability and software architecture", "always"),
        ("", "also build interfaces with React and Next.js", "often"),
        ("", f"made {total:,} contributions in the last year", "1y"),
        ("", "init: hello, GitHub", "2023"),
    ]
    body = heading("about", "git log --graph")
    body += f'<path d="M31 62V{62 + 26 * (len(rows) - 1)}" stroke="{DEEP}" stroke-width="2"/>'
    for i, (ref, message, when) in enumerate(rows):
        y = 62 + i * 26
        head = f'stroke="{RED}" stroke-width="2"' if i == 0 else ""
        body += rect(26, y - 5, 10, 10, BG if i == 0 else RED, extra=head)
        line = text(50, y + 4, f"{i * 2654435761 % 0xfffffff + 0x1a2b3c4:07x}"[:7], 12, MUTED)
        offset = 112
        if ref:
            line += text(offset, y + 4, f"({ref})", 12, RED, 700)
            offset += 112
        line += text(offset, y + 4, message, 12, weight=600)
        line += text(W - 24, y + 4, when, 11, MUTED, anchor="end")
        body += f'<g class="f" style="animation-delay:{0.2 + i * 0.25:.2f}s">{line}</g>'
    svg("about", W, 216, body, "About: " + "; ".join(r[1] for r in rows))


def stack():
    per_row, size_w, size_h = 9, 88, 62
    body = heading("stack", f"ls ~/stack | wc -l  {len(STACK)}")
    for i, (label, mark, color) in enumerate(STACK):
        x = 26 + (i % per_row) * (size_w + 2.2)
        y = 52 + (i // per_row) * (size_h + 8)
        tile = rect(x, y, size_w - 4, size_h, PANEL, rx=6)
        tile += text(x + 42, y + 31, mark, 19, color, 800, "middle")
        tile += text(x + 42, y + 51, label, 10.5, TEXT, 600, "middle")
        body += f'<g class="f" style="animation-delay:{i * 0.05:.2f}s">{tile}</g>'
    height = 52 + math.ceil(len(STACK) / per_row) * (size_h + 8) + 10
    svg("stack", W, height, body, "Stack: " + ", ".join(s[0] for s in STACK))


def stats(user):
    repos = user["repositories"]
    values = [
        ("commits 1y", user["contributionsCollection"]["totalCommitContributions"]),
        ("PRs", user["pullRequests"]["totalCount"]),
        ("issues", user["issues"]["totalCount"]),
        ("stars", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("repos", repos["totalCount"]),
    ]
    body = heading("stats", "log scale")
    top = math.log10(max(v for _, v in values) + 1)
    for i, (label, value) in enumerate(values):
        x = 30 + i * 88
        height = max(8, 104 * math.log10(value + 1) / top)
        bar = "".join(
            rect(x, 178 - k * 8 - 6, 52, min(6, height - k * 8),
                 SOFT if (k + 1) * 8 >= height else (RED if k % 2 else DEEP))
            for k in range(math.ceil(height / 8)))
        body += f'<g class="g" style="animation-delay:{i * 0.15:.2f}s">{bar}</g>'
        body += text(x + 26, 170 - height, f"{value:,}", 15, weight=700, anchor="middle")
        body += text(x + 26, 198, label, 11, MUTED, anchor="middle")

    counts = {}
    for repo in repos["nodes"]:
        if repo["primaryLanguage"]:
            key = repo["primaryLanguage"]["name"]
            counts[key] = counts.get(key, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: -item[1])
    shown = ranked[:4] + [("Other", sum(n for _, n in ranked[4:]))]
    total = sum(n for _, n in shown)
    # Largest-remainder rounding, so the 100 squares match the legend.
    percents = [int(n * 100 / total) for _, n in shown]
    by_rest = sorted(range(len(shown)), key=lambda i: -((shown[i][1] * 100 / total) % 1))
    for i in by_rest[:100 - sum(percents)]:
        percents[i] += 1
    colors = [RED, "#f3dcd8", SOFT, DEEP, "#6b4448"]
    body += heading("languages", "by repo", x=488)
    cells = [colors[i] for i, p in enumerate(percents) for _ in range(p)]
    for n, color in enumerate(cells):
        body += rect(488 + (n % 10) * 15, 52 + (n // 10) * 15, 12, 12, color, cls="p", delay=n * 0.012)
    for i, ((label, _), percent) in enumerate(zip(shown, percents)):
        y = 68 + i * 24
        body += rect(660, y - 9, 10, 10, colors[i]) + text(678, y, label, 12, weight=600)
        body += text(W - 24, y, f"{percent}%", 11, MUTED, anchor="end")
    svg("stats", W, 214, body, "Stats: " + ", ".join(f"{v} {k}" for k, v in values)
        + ". Languages: " + ", ".join(f"{n} {p}%" for (n, _), p in zip(shown, percents)))


def streak(user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    longest = run = 0
    best_end = 0
    for i, day in enumerate(days):
        run = run + 1 if day["contributionCount"] else 0
        if run > longest:
            longest, best_end = run, i
    current = 0
    # An empty today does not break the streak yet.
    for day in reversed(days if days[-1]["contributionCount"] else days[:-1]):
        if not day["contributionCount"]:
            break
        current += 1

    body = heading("streak", "last 12 months")
    peak = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    quart = [peak[int(len(peak) * q)] for q in (0.25, 0.5, 0.75)] if peak else [1, 2, 3]
    step, x0, y0 = 12.3, 56, 72
    last_month, last_label = None, -10
    for w, week in enumerate(weeks):
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month:
            if w - last_label > 2 and w < len(weeks) - 1:
                body += text(x0 + w * step, 62, first.strftime("%b"), 10, MUTED)
                last_label = w
            last_month = first.month
        for day in week["contributionDays"]:
            count = day["contributionCount"]
            color = "#26100f" if not count else [DARK, DEEP, RED, SOFT][sum(count > q for q in quart)]
            body += rect(x0 + w * step, y0 + day["weekday"] * step, 10, 10, color, rx=2,
                         cls="p", delay=w * 0.03 + day["weekday"] * 0.02)
    for label, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        body += text(24, y0 + row * step + 9, label, 10, MUTED)

    plural = lambda n: f"{n} day" + ("" if n == 1 else "s")
    body += text(722, 52, f"{calendar['totalContributions']:,}", 18, RED, 800)
    body += text(722, 68, "contributions", 10, MUTED)
    body += text(722, 100, plural(current), 16, weight=700) + text(722, 115, "current streak", 10, MUTED)
    body += text(722, 142, plural(longest), 16, weight=700) + text(722, 157, "longest streak", 10, MUTED)
    if longest:
        start = dt.date.fromisoformat(days[best_end - longest + 1]["date"])
        end = dt.date.fromisoformat(days[best_end]["date"])
        body += text(722, 170, f"{start:%b %d} - {end:%b %d}", 10, MUTED)
    svg("streak", W, 184, body, f"{calendar['totalContributions']} contributions in the last year, "
        f"current streak {plural(current)}, longest {plural(longest)}")


def projects():
    svg("projects", W, 54, heading("projects", "gh repo list"), "Projects")
    for index, (name, _, description, language, tags) in enumerate(PROJECTS):
        body = text(20, 34, name, 16, RED, 800) + text(30 + len(name) * 9.8, 34, "Public", 10, MUTED)
        for k, color in enumerate((DARK, DEEP, RED, SOFT)):
            body += rect(354 + k * 13, 24, 10, 10, color, cls="b", delay=k * 0.4)
        for n, line in enumerate(textwrap.wrap(description, 52)[:2]):
            body += text(20, 62 + n * 18, line, 12, MUTED)
        body += rect(20, 112, 9, 9, RED) + text(35, 121, language, 11, weight=700)
        x = 120
        for tag in tags:
            body += text(x, 121, tag, 11, SOFT)
            x += len(tag) * 6.8 + 16
        svg(f"project-{index + 1}", 424, 140, body, f"{name}: {description}")


def buttons():
    for slug, label in LINKS:
        body = rect(16, 18, 10, 10, RED, cls="b") + text(36, 28, label, 13, weight=700)
        for k in range(8):
            body += rect(36 + k * 9, 36, 6, 4, DEEP if k % 3 else RED, rx=1, cls="p", delay=k * 0.1)
        svg(f"link-{slug}", 150, 50, body, label)


def push(total):
    body = text(24, 34, "$", 15, RED, 800) + text(44, 34, "git push origin main", 15, weight=700)
    body += text(24, 58, f"Writing objects: 100% ({total}/{total}), done.", 12, MUTED)
    for n in range(48):
        body += rect(24 + n * 13.4, 72, 10, 10, SOFT if n >= 40 else RED, cls="p", delay=n * 0.05)
    body += text(W - 24, 81, "Everything up-to-date", 11, RED, anchor="end")
    svg("push", W, 104, body, "git push origin main: everything up-to-date")


def main():
    ASSETS.mkdir(exist_ok=True)
    user = fetch()
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    hero(user)
    about(total)
    stack()
    stats(user)
    streak(user)
    projects()
    buttons()
    push(total)


if __name__ == "__main__":
    main()
