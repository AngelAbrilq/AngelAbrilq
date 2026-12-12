"""Tarjetas animadas de estadísticas y racha para el README del perfil.

Mismo enfoque que build_cards.py: API GraphQL con el token de la Action, sin
servidores externos. Las animaciones son CSS dentro del SVG (GitHub las respeta).
Uso: GITHUB_TOKEN=... python scripts/build_stats.py <usuario> <carpeta_salida>
"""
import json, os, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

USER, OUT = sys.argv[1], sys.argv[2]
QUERY = """query($u:String!){user(login:$u){ name followers{totalCount}
  repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){totalCount nodes{stargazerCount}}
  contributionsCollection{ totalCommitContributions totalPullRequestContributions
    totalIssueContributions totalRepositoriesWithContributedCommits
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
req = urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
    headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
def graphql(req, intentos=3):
    """La API a veces responde 502/503 o sin datos; reintenta antes de fallar."""
    for n in range(intentos):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=30))
            if r.get("data") and r["data"].get("user"):
                return r["data"]["user"]
            error = r.get("errors")
        except (urllib.error.URLError, TimeoutError) as e:
            error = e
        if n < intentos - 1:
            time.sleep(5 * (n + 1))
    sys.exit(f"GitHub API sin datos tras {intentos} intentos: {error}")

u = graphql(req)
cc = u["contributionsCollection"]
cal = cc["contributionCalendar"]

# ---- Rachas a partir del calendario (último año) ----
days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
days = [d for d in days if d[0] <= date.today().isoformat()]
longest = run = 0; l_end = l_start = None; start = None
for ds, n in days:
    if n:
        run += 1; start = start or ds
        if run > longest: longest, l_start, l_end = run, start, ds
    else:
        run, start = 0, None
cur = 0; c_start = c_end = None
i = len(days) - 1
if i >= 0 and days[i][1] == 0: i -= 1          # hoy aún sin contribuir no rompe la racha
while i >= 0 and days[i][1]:
    cur += 1; c_start = days[i][0]; c_end = c_end or days[i][0]; i -= 1
active = sum(1 for _, n in days if n)

def fmt(ds):
    return date.fromisoformat(ds).strftime("%b %-d") if ds else "—"

THEMES = {
    "dark":  dict(bg="#0b0d12", line="#232a3b", text="#e6e9f2", soft="#9aa3b8", accent="#3d6bff", glow="#8fa9ff", track="#1c2233"),
    "light": dict(bg="#ffffff", line="#dde2ee", text="#111827", soft="#4b5563", accent="#2447c9", glow="#5b7cfa", track="#e8ecf6"),
}
FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
ICON = {  # iconos de 16 px (trazos simples, estilo Octicons)
    "commit": "M8 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM0 8h5M11 8h5",
    "pr": "M4 3v10M4 3a1.5 1.5 0 1 0 0-.01M12 13a1.5 1.5 0 1 0 0 .01M12 11.5V6a2 2 0 0 0-2-2H7m1.5-2L7 4l1.5 2",
    "issue": "M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM8 7v.01",
    "repo": "M3 2.5A1.5 1.5 0 0 1 4.5 1H13v11H4.5A1.5 1.5 0 0 0 3 13.5v-11ZM3 13.5A1.5 1.5 0 0 0 4.5 15H13v-3",
    "star": "M8 1.5l2 4.2 4.5.6-3.3 3.1.8 4.5L8 11.7l-4 2.2.8-4.5L1.5 6.3 6 5.7Z",
    "day": "M2 3h12v11H2ZM2 6.5h12M5.5 1.5v3M10.5 1.5v3",
}
CSS = """<style>
.f{font-family:%s}.h{font-size:17px;font-weight:700}.l{font-size:13.5px}.v{font-size:13.5px;font-weight:700}
.big{font-size:28px;font-weight:800}.cap{font-size:12px}
.row{opacity:0;animation:in .5s ease-out forwards}
@keyframes in{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}
.ring{stroke-dasharray:%s;stroke-dashoffset:%s;animation:fill 1.4s cubic-bezier(.2,.7,.2,1) .3s forwards}
@keyframes fill{to{stroke-dashoffset:%s}}
.pop{opacity:0;animation:pop .6s ease-out .9s forwards}
@keyframes pop{from{opacity:0;transform:scale(.85)}to{opacity:1;transform:scale(1)}}
.pulse{animation:pulse 2.4s ease-in-out infinite}
@keyframes pulse{0%%,100%%{opacity:.35}50%%{opacity:.8}}
@media (prefers-reduced-motion:reduce){.row,.ring,.pop{animation:none;opacity:1;stroke-dashoffset:%s}.pulse{animation:none}}
</style>"""

def ring_css(frac, r):
    c = 2 * 3.14159 * r
    off = c * (1 - max(0.02, min(frac, 1)))
    return CSS % (FONT, f"{c:.1f}", f"{c:.1f}", f"{off:.1f}", f"{off:.1f}")

def stats_svg(t):
    W, H, R = 495, 210, 46
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    rows = [("commit", "Commits in the last year", cc["totalCommitContributions"]),
            ("pr", "Pull requests", cc["totalPullRequestContributions"]),
            ("repo", "Public repositories", u["repositories"]["totalCount"]),
            ("issue", "Repositories I committed to", cc["totalRepositoriesWithContributedCommits"]),
            ("day", "Days with contributions", active),
            ("star", "Longest streak (days)", longest)]
    frac = active / 365
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">',
         f'<title id="t">{u["name"]}\'s GitHub stats: {cal["totalContributions"]} contributions in the last year</title>',
         ring_css(frac, R),
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{t["bg"]}" stroke="{t["line"]}"/>',
         f'<text x="24" y="38" class="f h" fill="{t["text"]}">{u["name"]}\'s GitHub stats</text>']
    for i, (ic, label, val) in enumerate(rows):
        y = 66 + i * 23
        s.append(f'<g class="row" style="animation-delay:{0.15 + i * 0.12:.2f}s">'
                 f'<g transform="translate(24 {y - 12})"><path d="{ICON[ic]}" fill="none" stroke="{t["accent"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></g>'
                 f'<text x="50" y="{y}" class="f l" fill="{t["text"]}">{label}:</text>'
                 f'<text x="300" y="{y}" class="f v" text-anchor="end" fill="{t["text"]}">{val}</text></g>')
    cx, cy = 400, 112
    s += [f'<circle cx="{cx}" cy="{cy}" r="{R + 9}" fill="none" stroke="{t["accent"]}" stroke-width="1.5" class="pulse"/>',
          f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{t["track"]}" stroke-width="9"/>',
          f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{t["accent"]}" stroke-width="9" stroke-linecap="round" class="ring" transform="rotate(-90 {cx} {cy})"/>',
          f'<g class="pop" style="transform-origin:{cx}px {cy}px">'
          f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" class="f big" fill="{t["text"]}">{cal["totalContributions"]}</text>'
          f'<text x="{cx}" y="{cy + 24}" text-anchor="middle" class="f cap" fill="{t["soft"]}">contributions</text></g>',
          f'<text x="{cx}" y="{cy + R + 30}" text-anchor="middle" class="f cap" fill="{t["soft"]}">active {active} of 365 days</text>',
          '</svg>']
    return "\n".join(s)

def streak_svg(t):
    W, H, R = 495, 195, 40
    first = days[0][0] if days else None
    cols = [(82, str(cal["totalContributions"]), "Total contributions", "last 12 months"),
            (247, None, "Current streak", f"{fmt(c_start)} – {fmt(c_end)}" if cur else "start one today"),
            (412, str(longest), "Longest streak", f"{fmt(l_start)} – {fmt(l_end)}" if longest else "—")]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">',
         f'<title id="t">Current streak {cur} days, longest streak {longest} days, {cal["totalContributions"]} contributions in the last year</title>',
         ring_css(min(cur / max(longest, 1), 1) if cur else 0, R),
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{t["bg"]}" stroke="{t["line"]}"/>',
         f'<line x1="165" y1="30" x2="165" y2="165" stroke="{t["line"]}"/><line x1="330" y1="30" x2="330" y2="165" stroke="{t["line"]}"/>']
    for i, (x, big, label, sub) in enumerate(cols):
        if big is None:  # columna central con anillo y llama
            cy = 74
            s += [f'<circle cx="{x}" cy="{cy}" r="{R}" fill="none" stroke="{t["track"]}" stroke-width="6"/>',
                  f'<circle cx="{x}" cy="{cy}" r="{R}" fill="none" stroke="{t["accent"]}" stroke-width="6" stroke-linecap="round" class="ring" transform="rotate(-90 {x} {cy})"/>',
                  f'<g transform="translate({x} {cy - R})"><circle r="13" fill="{t["bg"]}"/>'
                  f'<path class="pulse" d="M0-9C4-4 7-1 7 3A7 7 0 0 1-7 3C-7-1-4 0-3-4-1-1 0-5 0-9Z" fill="{t["glow"]}"/>'
                  f'<path d="M0-9C4-4 7-1 7 3A7 7 0 0 1-7 3C-7-1-4 0-3-4-1-1 0-5 0-9Z" fill="none" stroke="{t["accent"]}" stroke-width="1.6"/></g>',
                  f'<g class="pop" style="transform-origin:{x}px {cy}px"><text x="{x}" y="{cy + 10}" text-anchor="middle" class="f big" fill="{t["text"]}">{cur}</text></g>',
                  f'<text x="{x}" y="{cy + R + 30}" text-anchor="middle" class="f v" fill="{t["accent"]}">{label}</text>',
                  f'<text x="{x}" y="{cy + R + 50}" text-anchor="middle" class="f cap" fill="{t["soft"]}">{sub}</text>']
        else:
            s += [f'<g class="row" style="animation-delay:{0.2 + i * 0.2:.1f}s">'
                  f'<text x="{x}" y="88" text-anchor="middle" class="f big" fill="{t["text"]}">{big}</text>'
                  f'<text x="{x}" y="120" text-anchor="middle" class="f v" fill="{t["text"]}">{label}</text>'
                  f'<text x="{x}" y="140" text-anchor="middle" class="f cap" fill="{t["soft"]}">{sub}</text></g>']
    s.append('</svg>')
    return "\n".join(s)

os.makedirs(OUT, exist_ok=True)
for name, th in THEMES.items():
    open(os.path.join(OUT, f"stats-{name}.svg"), "w").write(stats_svg(th))
    open(os.path.join(OUT, f"streak-{name}.svg"), "w").write(streak_svg(th))
print("ok", cal["totalContributions"], "commits", cc["totalCommitContributions"], "racha", cur, "máx", longest, "activos", active)
