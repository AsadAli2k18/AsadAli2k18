"""Draws the activity tile from live GitHub data.
Run daily by .github/workflows/stats.yml. Standard library only."""
import json, os, sys, urllib.request, datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parent.parent
USER = "AsadAli2k18"
G = json.loads((ROOT / "scripts/glyphs.json").read_text())
# suffix: (INK, MUTED, PANEL, HOT, OFF, LINE), language colours
THEMES = {
    "": (("#E8EAEE", "#9AA2B0", "#11141A", "#E07A48", "#2A303C", "#232934"), ["#E07A48", "#8478DE", "#CFA04A", "#3FA398", "#8A92A3"]),
    "-light": (("#1B1F27", "#59616F", "#F6F7F9", "#C2541F", "#D3D9E3", "#DCE0E7"), ["#D9652E", "#6A5DD3", "#C99A35", "#2F9488", "#8A94A6"]),
}
CSS = (".act_b{animation:act_b 7s ease-in-out infinite}@keyframes act_b{0%,100%{transform:scaleY(1)}8%{transform:scaleY(.35)}20%{transform:scaleY(1.06)}26%{transform:scaleY(1)}}"
       ".act_s{animation:act_s 6s ease-in-out infinite}@keyframes act_s{0%,30%{transform:translateX(0)}100%{transform:translateX(var(--d))}}"
       "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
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
def tile(total, days, tot, W, mobile=False):
    """Contributions by week for the past year, with the language split underneath."""
    P, H = 26 if mobile else 36, 330 if mobile else 268
    b = text(str(total), P, 74 if mobile else 78, 52, INK, 700)
    x = P + width(str(total), 52, 700) + 12
    b += text("contributions", x, 56 if mobile else 58, 15, INK) + text("in the last year", x, 75 if mobile else 78, 15, MUTED)
    weeks = [days[i:i+7] for i in range(0, len(days), 7)]
    if mobile: weeks = weeks[-26:]
    sums = [sum(c for _, c in w) for w in weeks]; top = max(1, max(sums))
    x0, x1, base, hi = (P, W - P, 176, 72) if mobile else (330, W - P, 128, 88)
    st = (x1 - x0) / len(weeks); last = None
    for i, (w, n) in enumerate(zip(weeks, sums)):
        h = max(4, hi * (n / top) ** .6) if n else 4
        b += f'<rect x="{x0+i*st:.1f}" y="{base-h:.1f}" width="{st*.62:.1f}" height="{h:.1f}" rx="{min(2.5, st*.3):.1f}" fill="{HOT if n else OFF}"' + (f' class="act_b" style="transform-origin:0 {base}px;animation-delay:{i*.05:.2f}s"' if n else "") + "/>"
        m = w[0][0][5:7]
        if m != last and last is not None and i < len(weeks) - 1 and (mobile or int(m) % 2 == 1):
            b += text(dt.date(2000, int(m), 1).strftime("%b"), x0 + i * st, base + 20, 12, MUTED)
        last = m
    tot = {k: v for k, v in tot.items() if k not in SKIP}; s = sum(tot.values()) or 1
    rows = [(k, v / s) for k, v in sorted(tot.items(), key=lambda t: -t[1])[:5]]
    y = 226 if mobile else 192; x = P; full = W - 2 * P; k = sum(p for _, p in rows); gap = 4
    for (_, p), col in zip(rows, COLORS):
        w = (full - gap * (len(rows) - 1)) * p / k
        b += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="10" rx="3" fill="{col}"/>'; x += w + gap
    cols = 2 if mobile else 5
    for i, ((n, p), col) in enumerate(zip(rows, COLORS)):
        cx, cy = P + (i % cols) * full / cols, y + 38 + (i // cols) * 25
        b += f'<circle cx="{cx+4:.1f}" cy="{cy-4.5:.1f}" r="4" fill="{col}"/>' + text(n, cx + 15, cy, 14, INK)
        b += text(f"{p*100:.0f}%", cx + 15 + width(n, 14, 500) + 7, cy, 14, MUTED)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H+14}" width="{W}" height="{H+14}" role="img">'
            f'<title>{total} contributions in the last year</title><style>{CSS}</style><clipPath id="act_c"><rect x="{P}" y="{y}" width="{full}" height="10" rx="3"/></clipPath>'
            f'<linearGradient id="act_g"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="17.5" fill="{PANEL}" stroke="{LINE}"/>{b}'
            f'<g clip-path="url(#act_c)"><rect class="act_s" x="{P-140}" y="{y}" width="140" height="10" fill="url(#act_g)" style="--d:{full+140}px"/></g></svg>')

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
    for suffix, ((INK, MUTED, PANEL, HOT, OFF, LINE), COLORS) in THEMES.items():
        for name, W, mob in (("activity", 844, False), ("activity-mobile", 380, True)):
            svg = tile(data["total"], data["days"], data["languages"], W, mob)
            (ROOT / "assets" / f"{name}{suffix}.svg").write_text(svg)
