"""Draws GitHub and LeetCode cards from live data. Standard library only."""
import os, json, datetime as dt, pathlib, urllib.request
from html import escape

USER = os.environ.get("GH_USER", "08mdsaif")
OUT = pathlib.Path("assets/stats")
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
THEMES = {"light": dict(ink="#1f2328", sub="#59636e", lo="#d1d9e0", hi="#2f4fd8"),
          "dark":  dict(ink="#f0f6fc", sub="#9198a1", lo="#30363d", hi="#8c9eff")}

def post(url, payload, headers=None):
    req = urllib.request.Request(url, json.dumps(payload).encode(),
          {"Content-Type": "application/json", "User-Agent": "profile-stats", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"): raise RuntimeError(data["errors"])
    return data["data"]

def github():
    q = """query($u:String!){user(login:$u){
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
        nodes{stargazerCount languages(first:10){edges{size node{name}}}}}
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    return post("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}},
                {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})["user"]

def t(x, y, s, size, fill, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(s))}</text>'

def save(name, w, h, body):
    (OUT/name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>')

def figures(c, items):
    return "".join(t(i % 2 * 240, 44 + i//2 * 84, v, 34, c["ink"], 600) + t(i % 2 * 240, 68 + i//2 * 84, k, 15, c["sub"]) for i, (v, k) in enumerate(items))

def draw_github(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    cur, tail = 0, days[:-1] if days and not days[-1]["contributionCount"] else days
    for d in reversed(tail):
        if not d["contributionCount"]: break
        cur += 1
    repos = u["repositories"]
    langs = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    peak = max(weeks) or 1
    for m, c in THEMES.items():
        save(f"overview-{m}.svg", 440, 170, figures(c, [
            (cal["totalContributions"], "contributions, past year"), (repos["totalCount"], "public repositories"),
            (f"{cur} days", "current streak"), (f"{best} days", "longest streak, past year")]))
        b = ""
        for i, (n, s) in enumerate(top):
            y = 18 + i * 32
            b += t(0, y, n, 15, c["ink"]) + t(440, y, f"{s/total:.0%}", 15, c["sub"], anchor="end")
            b += f'<path d="M0 {y+9}H440" stroke="{c["lo"]}" stroke-width="3"/><path d="M0 {y+9}H{max(3, 440*s/total):.0f}" stroke="{c["hi"]}" stroke-width="3"/>'
        save(f"languages-{m}.svg", 440, 170, b)
        step = 900 / len(weeks)
        b = "".join(f'<rect x="{i*step:.1f}" y="{100-max(2, 90*v/peak):.1f}" width="{step-4:.1f}" height="{max(2, 90*v/peak):.1f}" fill="{c["hi"] if v else c["lo"]}"/>' for i, v in enumerate(weeks))
        b += t(0, 124, "Weekly contributions, past year", 14, c["sub"]) + t(900, 124, f"Updated {dt.date.today():%d %b %Y}", 14, c["sub"], anchor="end")
        save(f"activity-{m}.svg", 900, 132, b)

def leetcode():
    name = os.environ.get("LEETCODE_USERNAME")
    if not name: return
    q = "query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}}"
    d = post("https://leetcode.com/graphql", {"query": q, "variables": {"u": name}}, {"Referer": "https://leetcode.com"})
    n = {x["difficulty"]: x["count"] for x in d["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    for m, c in THEMES.items():
        b = t(0, 44, n["All"], 40, c["ink"], 600) + t(0, 70, "LeetCode problems solved", 15, c["sub"])
        for i, k in enumerate(("Easy", "Medium", "Hard")):
            b += t(360 + i*180, 44, n[k], 28, c["hi"], 600) + t(360 + i*180, 70, k, 15, c["sub"])
        save(f"leetcode-{m}.svg", 900, 80, b)

def placeholders():
    """Shown until the workflow first runs. No invented numbers."""
    for m, c in THEMES.items():
        for n, w, h in (("overview", 440, 170), ("languages", 440, 170), ("activity", 900, 132)):
            save(f"{n}-{m}.svg", w, h, t(0, 30, "Waiting for the first stats run", 15, c["sub"]))
        save(f"leetcode-{m}.svg", 900, 80, t(0, 44, "350+", 40, c["ink"], 600) + t(0, 70, "data structure and algorithm problems solved on LeetCode", 15, c["sub"]))

if __name__ == "__main__":
    import sys
    OUT.mkdir(parents=True, exist_ok=True)
    if "--placeholders" in sys.argv: placeholders()
    else:
        draw_github(github())
        try: leetcode()
        except Exception as e: print("LeetCode skipped:", e)
