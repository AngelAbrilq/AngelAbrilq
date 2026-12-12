"""Genera tarjetas SVG propias (lenguajes y actividad) para el README del perfil.

Sin dependencias: usa la API GraphQL de GitHub con el token de la Action.
Uso: GITHUB_TOKEN=... python scripts/build_cards.py <usuario> <carpeta_salida>
"""
import json, os, sys, time, urllib.error, urllib.request
from collections import Counter, OrderedDict
from datetime import date

USER, OUT = sys.argv[1], sys.argv[2]
TOKEN = os.environ["GITHUB_TOKEN"]
QUERY = """query($u:String!){user(login:$u){
  repositories(first:100, ownerAffiliations:OWNER, isFork:false){nodes{name
    languages(first:20, orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}}}"""

req = urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
    headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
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

data = graphql(req)

THEMES = {
    "dark":  dict(bg="#0b0d12", panel="#141824", line="#232a3b", text="#e6e9f2", soft="#9aa3b8", accent="#3d6bff"),
    "light": dict(bg="#ffffff", panel="#f4f6fb", line="#dde2ee", text="#111827", soft="#4b5563", accent="#2447c9"),
}
FONT = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
IGNORE = {"Hack", "PowerShell", "Dockerfile", "Shell", "Batchfile", "CMake", "Makefile", "Swift", "Objective-C", "C"}

# ---- Lenguajes: bytes por lenguaje en repos propios ----
# Cada repo pesa lo mismo: se reparte su 100 % entre sus lenguajes. Así una
# librería copiada en un repo no tapa al resto del trabajo.
sizes, colors = Counter(), {}
for repo in data["repositories"]["nodes"]:
    edges = [e for e in repo["languages"]["edges"] if e["node"]["name"] not in IGNORE]
    repo_total = sum(e["size"] for e in edges)
    for e in edges:
        n = e["node"]["name"]
        sizes[n] += e["size"] / repo_total
        colors[n] = e["node"]["color"] or "#8b949e"
total = sum(sizes.values()) or 1
top = [(n, v) for n, v in sizes.most_common(8) if v / total >= 0.01]

def languages_svg(t):
    W, H = 495, 96 + ((len(top) + 1) // 2) * 24 + 8
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">',
         f'<title id="t">Languages across my repositories</title>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{t["bg"]}" stroke="{t["line"]}"/>',
         f'<text x="24" y="38" style="{FONT};font-size:17px;font-weight:700" fill="{t["text"]}">Languages I ship with</text>',
         f'<text x="{W-24}" y="38" text-anchor="end" style="{FONT};font-size:12px" fill="{t["soft"]}">share per repository, equal weight</text>']
    x, bw = 24, W - 48
    s.append(f'<clipPath id="c"><rect x="24" y="56" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#c)">')
    for n, v in top:
        w = bw * v / total
        s.append(f'<rect x="{x:.2f}" y="56" width="{w+0.5:.2f}" height="10" fill="{colors[n]}"/>')
        x += w
    s.append('</g>')
    for i, (n, v) in enumerate(top):
        cx, cy = 24 + (i % 2) * 230, 96 + (i // 2) * 24
        s.append(f'<circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{colors[n]}"/>'
                 f'<text x="{cx+18}" y="{cy}" style="{FONT};font-size:13px" fill="{t["text"]}">{n}'
                 f'<tspan dx="6" fill="{t["soft"]}">{100*v/total:.1f}%</tspan></text>')
    s.append('</svg>')
    return "\n".join(s)

# ---- Actividad: contribuciones por mes, últimos 12 meses ----
cal = data["contributionsCollection"]["contributionCalendar"]
months = OrderedDict()
for w in cal["weeks"]:
    for d in w["contributionDays"]:
        k = d["date"][:7]
        months[k] = months.get(k, 0) + d["contributionCount"]
months = list(months.items())[-12:]
peak = max([v for _, v in months] + [1])
MES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

def activity_svg(t):
    W, H = 495, 210
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">',
         f'<title id="t">Contributions in the last 12 months: {cal["totalContributions"]}</title>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{t["bg"]}" stroke="{t["line"]}"/>',
         f'<text x="24" y="38" style="{FONT};font-size:17px;font-weight:700" fill="{t["text"]}">Shipping, month by month</text>',
         f'<text x="{W-24}" y="38" text-anchor="end" style="{FONT};font-size:12px" fill="{t["soft"]}">'
         f'<tspan fill="{t["accent"]}" style="font-weight:700">{cal["totalContributions"]}</tspan> contributions · 12 months</text>']
    base, top_y = 172, 62
    slot = (W - 48) / len(months)
    for i, (k, v) in enumerate(months):
        h = max(3, (base - top_y) * v / peak)
        x = 24 + i * slot + slot * 0.18
        bw = slot * 0.64
        last = i == len(months) - 1
        fill = t["accent"] if (v == peak or last) else t["line"]
        s.append(f'<rect x="{x:.1f}" y="{base-h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="4" fill="{fill}">'
                 f'<title>{k}: {v}</title></rect>')
        if v:
            s.append(f'<text x="{x+bw/2:.1f}" y="{base-h-6:.1f}" text-anchor="middle" style="{FONT};font-size:10px" fill="{t["soft"]}">{v}</text>')
        s.append(f'<text x="{x+bw/2:.1f}" y="{base+18}" text-anchor="middle" style="{FONT};font-size:10.5px" fill="{t["soft"]}">{MES[int(k[5:])-1]}</text>')
    s.append('</svg>')
    return "\n".join(s)

os.makedirs(OUT, exist_ok=True)
for name, th in THEMES.items():
    open(os.path.join(OUT, f"languages-{name}.svg"), "w").write(languages_svg(th))
    open(os.path.join(OUT, f"activity-{name}.svg"), "w").write(activity_svg(th))
print("ok", date.today(), {k: round(v/total*100,1) for k,v in top}, cal["totalContributions"])
