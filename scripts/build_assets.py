"""Regenerates the artwork. Needs: pip install fonttools; npm i @fontsource/bricolage-grotesque @fontsource/instrument-sans simple-icons@11.14.0
Run from a folder containing node_modules:  python scripts/build_assets.py path/to/assets"""
import sys, re, pathlib
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

OUT = pathlib.Path(sys.argv[1]); NM = pathlib.Path("node_modules")
def font(f, w): return TTFont(NM/f"@fontsource/{f}/files/{f}-latin-{w}-normal.woff")
D = font("bricolage-grotesque", 600); B = font("instrument-sans", 400); M = font("instrument-sans", 600)

THEMES = {"light": dict(ink="#1f2328", mid="#8c959f", lo="#d1d9e0", plate="#ffffff", hi="#2f4fd8", sub="#59636e"),
          "dark":  dict(ink="#f0f6fc", mid="#656c76", lo="#30363d", plate="#0d1117", hi="#8c9eff", sub="#9198a1")}

def text(x, y, s, size, fill, f=B, track=0):
    gs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    out, cx = [], 0
    for ch in s:
        g = cmap[ord(ch)]; p = SVGPathPen(gs); gs[g].draw(p)
        if p.getCommands():
            out.append(f'<path transform="translate({x+cx:.1f} {y}) scale({k:.5f} {-k:.5f})" d="{p.getCommands()}"/>')
        cx += gs[g].width * k + track
    return f'<g fill="{fill}">{"".join(out)}</g>'

# --- isometric drawing --------------------------------------------------
def iso(x, y, z): return ((x - y) * .866, (x + y) * .5 - z)
def poly(pts, t, stroke, fill=None):
    d = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    return f'<polygon points="{d}" fill="{fill or t["plate"]}" stroke="{stroke}" stroke-width="1.2" stroke-linejoin="round"/>'
def box(t, x, y, z, w, d, h, c=None):
    c = c or t["mid"]; P = lambda a, b, e: iso(a, b, e)
    return (poly([P(x, y+d, z), P(x+w, y+d, z), P(x+w, y+d, z+h), P(x, y+d, z+h)], t, c)
          + poly([P(x+w, y, z), P(x+w, y+d, z), P(x+w, y+d, z+h), P(x+w, y, z+h)], t, c)
          + poly([P(x, y, z+h), P(x+w, y, z+h), P(x+w, y+d, z+h), P(x, y+d, z+h)], t, c))
def mark(t, x, y, z, w, d, c): # flat shape lying on a top face
    return poly([iso(x, y, z), iso(x+w, y, z), iso(x+w, y+d, z), iso(x, y+d, z)], t, c)

def stack(t):      # hero: interface, API and model layers
    s = box(t, 0, 0, 0, 150, 150, 14)                       # model
    for i in range(5):
        for j in range(5):
            h = 6 + 22 * max(0, 1 - ((i-2)**2 + (j-2)**2) / 6)
            s += box(t, 18+i*24, 18+j*24, 14, 14, 14, h, t["hi"] if (i, j) == (2, 2) else t["mid"])
    s += box(t, 0, 0, 80, 150, 150, 10)                     # API
    for i in range(4): s += mark(t, 20, 24+i*29, 90, 110 - (i % 2)*35, 10, t["mid"])
    s += box(t, 0, 0, 140, 150, 150, 6, t["ink"])           # interface
    s += mark(t, 14, 14, 146, 122, 16, t["mid"]) + mark(t, 14, 42, 146, 56, 92, t["hi"]) + mark(t, 80, 42, 146, 56, 42, t["mid"]) + mark(t, 80, 92, 146, 56, 42, t["mid"])
    return s

def snap(t):       # a photo plate, matched against a field of products
    s = box(t, 0, 0, 0, 90, 110, 8, t["ink"]) + mark(t, 14, 14, 8, 62, 62, t["mid"]) + mark(t, 30, 30, 8, 30, 30, t["hi"]) + mark(t, 14, 88, 8, 46, 8, t["mid"])
    for i in range(3):
        for j in range(3):
            hit = (i, j) == (1, 1)
            s += box(t, 130+i*38, j*38, 0, 30, 30, 34 if hit else 8, t["hi"] if hit else t["mid"])
    return s

def movies(t):     # a tray of cards with one pulled forward
    s = box(t, -10, -10, 0, 230, 110, 10, t["ink"])
    for i in range(9):
        lift = 36 if i == 4 else 0
        s += box(t, 8+i*23, 4, 10+lift, 6, 82, 78, t["hi"] if i == 4 else t["mid"])
    return s

def resume(t):     # pages settling into one finished document
    s = ""
    for k in range(3): s += box(t, 0, 0, k*26, 120, 160, 4, t["mid"])
    s += box(t, 0, 0, 96, 120, 160, 4, t["ink"]) + mark(t, 16, 16, 100, 60, 14, t["hi"])
    for i, w in enumerate((88, 70, 88, 52, 80)): s += mark(t, 16, 48+i*20, 100, w, 6, t["mid"])
    return s

def place(body, cx, cy, scale):
    pts = [tuple(map(float, p.split(","))) for m in re.findall(r'points="([^"]+)"', body) for p in m.split()]
    xs, ys = zip(*pts); mx, my = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    return f'<g transform="translate({cx} {cy}) scale({scale}) translate({-mx:.1f} {-my:.1f})">{body}</g>'

def save(name, w, h, title, body):
    (OUT/name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{title}</title>{body}</svg>')

PROJECTS = [("snapsearch", "SnapSearch", snap, "90%", "category accuracy, up from 86%"),
            ("moviesensei", "MovieSensei AI", movies, "Film + TV", "discovery with AI recommendations"),
            ("resume-builder", "AI Resume Builder", resume, "PDF + Word", "ATS-friendly resumes, two export formats")]

for mode, t in THEMES.items():
    title = "Md Saif, Full Stack AI Engineer"
    b = text(0, 132, "Md Saif", 112, t["ink"], D, -2) + text(3, 190, "Full Stack AI Engineer", 36, t["hi"], D)
    b += text(3, 250, "I build web products and the models inside them,", 22, t["sub"])
    b += text(3, 282, "from the React screen to the fine-tuned network.", 22, t["sub"])
    b += place(stack(t), 830, 190, .98)
    for label, y in (("Interface", 108), ("API", 196), ("Model", 268)):
        b += f'<path d="M975 {y}H1050" stroke="{t["lo"]}"/>' + text(1062, y+6, label, 18, t["sub"])
    save("banner.svg" if mode == "light" else "banner-dark.svg", 1200, 370, title, b)

    m = text(0, 76, "Md Saif", 76, t["ink"], D, -1) + text(2, 122, "Full Stack AI Engineer", 32, t["hi"], D)
    m += text(2, 170, "I build web products and", 26, t["sub"]) + text(2, 204, "the models inside them.", 26, t["sub"])
    m += place(stack(t), 240, 420, 1.0)
    save(f"banner-mobile-{mode}.svg", 480, 590, title, m)

    for slug, name, fig, big, small in PROJECTS:
        alt = f"{name}: {big}, {small}"
        rule = f'<path d="M0 1H1200" stroke="{t["lo"]}" stroke-width="2"/>'
        d = rule + text(0, 92, name, 46, t["ink"], D) + text(0, 190, big, 72, t["hi"], D, -1) + text(3, 232, small, 22, t["sub"]) + place(fig(t), 920, 150, .9)
        save(f"{slug}-{mode}.svg", 1200, 290, alt, d)
        m = f'<path d="M0 1H480" stroke="{t["lo"]}" stroke-width="2"/>' + text(0, 62, name, 40, t["ink"], D) + place(fig(t), 240, 215, .95)
        m += text(0, 390, big, 52, t["hi"], D) + text(2, 428, small, 22, t["sub"])
        save(f"{slug}-mobile-{mode}.svg", 480, 455, alt, m)

    r = f'<path d="M0 12H560M640 12H1200" stroke="{t["lo"]}"/>' + "".join(
        f'<path d="M{x} 12l10-6 10 6-10 6z" fill="{t["plate"]}" stroke="{t["hi"] if x == 590 else t["mid"]}"/>' for x in (570, 590, 610))
    save(f"divider-{mode}.svg", 1200, 24, "divider", r)

for n in "c cplusplus python typescript javascript html5 react tailwindcss nodedotjs express fastapi tensorflow scikitlearn openai mongodb mysql git github postman visualstudiocode vercel render".split():
    s = (NM/f"simple-icons/icons/{n}.svg").read_text().replace("<svg ", '<svg fill="#7d8590" ', 1)
    (OUT/"icons"/f"{n}.svg").write_text(s)

# --- hero: the model asks before it decides ------------------------------
def ask(t):
    s = box(t,0,0,0,110,130,8,t["ink"]) + mark(t,16,16,8,78,78,t["mid"]) + mark(t,36,32,8,38,48,t["hi"]) + mark(t,16,108,8,54,8,t["mid"])
    for k in range(3): s += box(t,170,10,k*30,100,100,12,t["mid"])
    for i in range(3):
        for j in range(3):
            s += box(t,182+i*28,22+j*28,72,18,18,26 if (i,j)==(1,1) else 7, t["hi"] if (i,j)==(1,1) else t["mid"])
    return s

def tag(t, x, y):  # the confirmation prompt
    return (f'<rect x="{x}" y="{y}" width="250" height="52" rx="6" fill="{t["plate"]}" stroke="{t["hi"]}" stroke-width="1.5"/>'
            + text(x+22, y+33, "Is this right?", 21, t["ink"], M) + text(x+170, y+33, "Confirm", 17, t["hi"], M))

for mode, t in THEMES.items():
    for mob in (False, True):
        w, h = (480, 650) if mob else (1200, 420)
        s = text(0, 50, "Md Saif, Full Stack AI Engineer", 24, t["sub"], M)
        size = 58 if mob else 74
        lines = ["My models", "ask when", "they’re unsure."] if mob else ["My models ask", "when they’re", "unsure."]
        for i, line in enumerate(lines):
            s += text(-3, 138+i*size*1.06, line, size, t["hi"] if i == 2 else t["ink"], D, -1)
        s += text(0, 615 if mob else 385, "SnapSearch category accuracy: 86% to 90%", 21, t["sub"])
        s += place(ask(t), 240 if mob else 900, 480 if mob else 248, .9 if mob else 1.05)
        s += tag(t, 115 if mob else 820, 310 if mob else 40)
        name = f"banner-mobile-{mode}.svg" if mob else ("banner.svg" if mode == "light" else "banner-dark.svg")
        save(name, w, h, "Md Saif, Full Stack AI Engineer. My models ask when they’re unsure.", s)
