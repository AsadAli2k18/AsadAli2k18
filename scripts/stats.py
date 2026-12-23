"""Draws the contribution graph, robot counter and language bar from live GitHub data.
Run daily by .github/workflows/stats.yml. Standard library only."""
import json, os, sys, urllib.request, datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parent.parent
USER = "AsadAli2k18"
G = json.loads((ROOT / "scripts/glyphs.json").read_text())
INK, MUTED, LINE, PANEL = "#E6E8F2", "#A3A8C3", "#2C2F45", "#1A1B27"
COLORS = ["#4FB3F6", "#9B8CFF", "#3DD6C0", "#FF7A93", "#F7C25C", "#6B7194"]
SKIP = {"Jupyter Notebook"}  # stored outputs swamp the byte counts

def width(s, size, w): return sum(G[str(w)].get(c, G[str(w)]["?"])[0] for c in s) * size / G["upm"]
def text(s, x, y, size, fill, w=500, anchor="start"):
    if anchor == "end": x -= width(s, size, w)
    if anchor == "middle": x -= width(s, size, w) / 2
    k, pen, d = size / G["upm"], 0, []
    for c in s:
        adv, p = G[str(w)].get(c, G[str(w)]["?"])
        if p: d.append(f'<path transform="translate({pen} 0)" d="{p}"/>')
        pen += adv
    return f'<g fill="{fill}" transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})">{"".join(d)}</g>'
def card(title, body, W, H):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H+8}" width="{W}" height="{H+8}" role="img">'
            f'<title>{escape(title)}</title><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="6" fill="{PANEL}" stroke="{LINE}"/>{body}</svg>')

def graph(days, W, H):
    """Daily contributions as a smooth line that never dips below zero."""
    top = max(4, max(c for _, c in days)); top += top % 2
    x0, x1, y0, y1, n = 42, W - 20, H - 46, 62, len(days)
    X = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    Y = [y0 - (y0 - y1) * c / top for _, c in days]
    b = text("Asad Ali's Contribution Graph", W / 2, 34, 16, "#4FB3F6", 700, "middle")
    tick = 2 if top <= 12 else -(-top // 6)
    for v in range(0, top + 1, tick):
        y = y0 - (y0 - y1) * v / top
        b += f'<path d="M{x0} {y:.1f}H{x1}" stroke="{LINE}" stroke-dasharray="2 3"/>' + text(str(v), x0 - 9, y + 4, 11, MUTED, 500, "end")
    every = 1 if W > 500 else 5
    for i, (d, _) in enumerate(days):
        if (n - 1 - i) % every == 0:
            b += f'<path d="M{X[i]:.1f} {y1}V{y0}" stroke="{LINE}" stroke-dasharray="2 3"/>' + text(str(int(d[8:])), X[i], y0 + 17, 11, MUTED, 500, "middle")
    b += text("Last 31 days", W / 2, H - 11, 11.5, MUTED, 500, "middle")
    line = f"M{X[0]:.1f} {Y[0]:.1f}"
    for i in range(1, n):
        m = (X[i-1] + X[i]) / 2
        line += f"C{m:.1f} {Y[i-1]:.1f} {m:.1f} {Y[i]:.1f} {X[i]:.1f} {Y[i]:.1f}"
    b += f'<path d="{line}V{y0}H{x0}Z" fill="#4FB3F6" opacity=".14"/><path d="{line}" fill="none" stroke="#4FB3F6" stroke-width="2.5" stroke-linejoin="round"/>'
    b += "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#FF5C7A"/>' for x, y, (_, c) in zip(X, Y, days) if c)
    return card(f"Daily GitHub contributions, last {n} days", b, W, H)

# Pixel robot holding a sign. a antenna, h body, d shade, v visor, e eye, w sign
BOT = ["......a......", "......d......", "..hhhhhhhhh..", ".hhvvvvvvvhh.", ".hhvevvvevhh.", ".hhvvvvvvvhh.", "..hhhhhhhhh..", "....ddddd....",
       ".hhwwwwwwwhh.", ".h.wwwwwww.h.", ".d.wwwwwww.d.", ".d.wwwwwww.d.", ".hhwwwwwwwhh.", "...ddddddd...", "...hh...hh...", "...hh...hh...", "..ddd...ddd.."]
TINT = [("#7C8CFF", "#4A57C4"), ("#4FB3F6", "#2A78B5"), ("#B79CFF", "#7A5CD0"), ("#3DD6C0", "#1F8F80")]

def robots(total, W=285):
    px, b, s = 3, "", f"{total:07d}"
    for i, ch in enumerate(s):
        h, d = TINT[i % 4]; pal = {"a": "#FF7A93", "h": h, "d": d, "v": "#141624", "e": "#BFF5FF", "w": "#FFFFFF"}
        ox, oy = i * 41, 2 if i % 2 else 9
        for r, row in enumerate(BOT):
            c = 0
            while c < 13:
                e = c
                while e < 13 and row[e] == row[c]: e += 1
                if row[c] != ".": b += f'<rect x="{ox+c*px}" y="{oy+r*px}" width="{(e-c)*px}" height="{px}" fill="{pal[row[c]]}"/>'
                c = e
        b += text(ch, ox + 19.5, oy + 37.6, 16, "#141624", 700, "middle")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{(285-W)/2} 0 {W} 64" width="{W}" height="64" shape-rendering="crispEdges" role="img">'
            f'<title>{total} contributions in the last year</title>{b}</svg>')

def languages(tot, W):
    tot = {k: v for k, v in tot.items() if k not in SKIP}
    s = sum(tot.values()) or 1
    top = sorted(tot.items(), key=lambda t: -t[1])
    rows = [(k, v / s) for k, v in top[:5]]
    if len(top) > 5: rows.append(("Other", 1 - sum(p for _, p in rows)))
    cols = 3 if W > 500 else 2; inner = W - 40; cw = (inner + 28) / cols
    H = 92 + 30 * -(-len(rows) // cols)
    b = text("Languages in public repositories", 20, 36, 16, "#4FB3F6", 700)
    b += f'<clipPath id="c"><rect x="20" y="54" width="{inner}" height="12" rx="3"/></clipPath><g clip-path="url(#c)">'
    x = 20
    for (k, p), col in zip(rows, COLORS):
        b += f'<rect x="{x:.2f}" y="54" width="{inner*p:.2f}" height="12" fill="{col}"/>'; x += inner * p
    b += "</g>"
    for i, ((k, p), col) in enumerate(zip(rows, COLORS)):
        cx, y = 20 + (i % cols) * cw, 98 + (i // cols) * 30
        b += f'<rect x="{cx:.1f}" y="{y-9}" width="10" height="10" rx="2" fill="{col}"/>' + text(k, cx + 18, y, 13, INK)
        b += text(f"{p*100:.0f}%" if p >= .01 else "<1%", cx + cw - 28, y, 13, MUTED, 500, "end")
    return card("Languages in public repositories, notebooks excluded", b, W, H)

def fetch():
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions
      weeks{contributionDays{date contributionCount}}}}
      repositories(first:100,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){nodes{name languages(first:20){edges{size node{name}}}}}}}"""
    r = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    u = json.load(urllib.request.urlopen(r, timeout=30))["data"]["user"]
    cal, days, lang = u["contributionsCollection"]["contributionCalendar"], [], {}
    for w in cal["weeks"]:
        for d in w["contributionDays"]:
            days.append([d["date"], d["contributionCount"]])
    for n in u["repositories"]["nodes"]:
        if n["name"] == USER: continue
        for e in n["languages"]["edges"]: lang[e["node"]["name"]] = lang.get(e["node"]["name"], 0) + e["size"]
    return {"total": cal["totalContributions"], "days": sorted(days), "languages": lang}

if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fetch()
    A, days = ROOT / "assets", data["days"][-31:]
    (A / "graph.svg").write_text(graph(days, 686, 300))
    (A / "graph-mobile.svg").write_text(graph(days, 340, 230))
    (A / "robots.svg").write_text(robots(data["total"]))
    (A / "robots-mobile.svg").write_text(robots(data["total"], 340))
    (A / "languages.svg").write_text(languages(data["languages"], 686))
    (A / "languages-mobile.svg").write_text(languages(data["languages"], 340))
