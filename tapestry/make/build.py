"""Step 2: puts the sewn layers together into the animated SVGs of the profile page.
Usage: python build.py layers.json FONTS_FOLDER OUT_FOLDER   (needs fonttools, brotli, pillow)
Every SVG carries its own pictures and letters, so nothing is loaded from other sites."""
import io, json, math, sys
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import ImageFont

L, FONTS, OUT = json.load(open(sys.argv[1])), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(exist_ok=True)
IVORY, GOLD, NIGHT = "#f6e7c8", "#f4bf4f", "#1f1a3d"


# ---------- letters ----------
def load(name, weight=None):
    font = TTFont(FONTS / name)
    if "fvar" in font:
        axes = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
        font = instancer.instantiateVariableFont(font, {**axes, "wght": weight})
    font.flavor = None
    raw = io.BytesIO(); font.save(raw)
    return raw.getvalue()


FACES = {"T": load("texturina.woff2", 700), "G": load("grenze-600.woff2")}


def width(text, face, size):
    return ImageFont.truetype(io.BytesIO(FACES[face]), 200).getlength(text) * size / 200


PENS = {}


def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;")


def words(text, x, y, size, face="G", fill=IVORY, anchor="middle", extra=""):
    """Letters as shapes: a font inside an SVG can arrive after the picture is drawn and leave it blank."""
    if face not in PENS:
        f = TTFont(io.BytesIO(FACES[face])); PENS[face] = (f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm)
    glyphs, cmap, em = PENS[face]; x -= width(text, face, size) / 2 if anchor == "middle" else 0; k = size / em; d = ""
    for i, c in enumerate(text):
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        at = x + width(text[:i + 1], face, size) - width(c, face, size)
        glyphs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, at, y))); d += pen.getCommands()
    return f'<path d="{d}" fill="{fill}" {extra}/>'


# ---------- cloth and pieces ----------
def piece(name, extra=""):
    p = L[name]
    return f'<image {extra} x="{p["x"]:.2f}" y="{p["y"]:.2f}" width="{p["w"]:.2f}" height="{p["h"]:.2f}" href="{p["src"]}"/>'


def cloth(ground, w, h, u=1.0, radius=0):
    """A woven ground: light from above, fine threads both ways."""
    return (f'<defs><linearGradient id="lit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".12"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".3"/></linearGradient>'
            f'<pattern id="weave" width="{4*u:g}" height="{4*u:g}" patternUnits="userSpaceOnUse"><path d="M0 {u/2:g}H{2*u:g}M{2*u:g} {2.5*u:g}H{4*u:g}" stroke="#fff" stroke-opacity=".09" stroke-width="{u:g}"/><path d="M{2*u:g} {1.5*u:g}H{4*u:g}M0 {3.5*u:g}H{2*u:g}" stroke="#000" stroke-opacity=".16" stroke-width="{u:g}"/></pattern>'
            f'<clipPath id="cut"><rect width="{w:g}" height="{h:g}" rx="{radius:g}"/></clipPath></defs>'
            f'<rect width="{w:g}" height="{h:g}" fill="{ground}"/><rect width="{w:g}" height="{h:g}" fill="url(#lit)"/><rect width="{w:g}" height="{h:g}" fill="url(#weave)"/>')


STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def write(name, w, h, css, body, label, radius):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w*SCALE:g}" height="{h*SCALE:g}" role="img" aria-label="{esc(label)}">'
           f'<style>{css}{STILL}</style><g clip-path="url(#cut)">{body}</g></svg>')
    (OUT / name).write_text(svg); print(f"{name:26}{len(svg)//1024:5} kB")


# ---------- the banner ----------
def matrix(m): return "matrix(" + ",".join(f"{v:g}" for v in m) + ")"


def rider(period):
    """The horse from the portfolio: every piece follows its own path through one stride."""
    css, body, frames = "", "", L["stride"]
    for i, (name, start) in enumerate(frames[0]):
        steps = "".join(f"{k/(len(frames)-1)*100:g}%{{transform:{matrix(f[i][1])}}}" for k, f in enumerate(frames))
        css += f"@keyframes l{i}{{{steps}}}#l{i}{{transform:{matrix(start)};animation:l{i} {period}s linear infinite}}"
        body += f'<g id="l{i}">{piece("ride/"+name)}</g>'
    return css, body


def banner(name, w, h, name_at, lines, road, ride_at, needle, radius):
    """name_at: [(word, x, y, scale)], lines: [(text, y, size, colour)], road: (y of the ground, scale), ride_at: (x, scale)"""
    foot, rs = road; length = L["roadLength"] * rs; css, horse = rider(1.05)
    far = length + (w if w > length else 0)
    css += f"#road{{animation:road {length/16:.1f}s linear infinite}}@keyframes road{{to{{transform:translateX({-length:g}px)}}}}"
    css += "#dog{animation:trot .52s ease-in-out infinite alternate}@keyframes trot{from{transform:translateY(0) rotate(-2deg)}to{transform:translateY(-2.2px) rotate(3deg)}}"
    css += f"#b1{{animation:fly 17s linear infinite}}#b2{{animation:fly 23s -9s linear infinite}}@keyframes fly{{from{{transform:translate({-w*.12:g}px,6px)}}30%{{transform:translate({w*.28:g}px,-3px)}}60%{{transform:translate({w*.62:g}px,5px)}}to{{transform:translate({w*1.12:g}px,-4px)}}}}"
    css += ".flap{animation:flap .5s ease-in-out infinite alternate}@keyframes flap{from{transform:scaleY(1)}to{transform:scaleY(.72)}}"
    css += ".say{animation:say 1s 2.2s ease-out backwards}@keyframes say{from{opacity:0;transform:translateY(3px)}}"
    b = cloth("#a3152c", w, h, .5, radius)
    sewn, delay = "", .2
    for i, (word, x, y, s) in enumerate(name_at):                       # each word is uncovered behind the needle
        p = L[f"name/{word}"]; X, Y, W, H = x, y, p["w"] * s, p["h"] * s; dur = 1.1 + .5 * i
        css += f"#n{i}{{animation:n{i} {dur}s {delay:g}s cubic-bezier(.4,.1,.5,1) backwards}}@keyframes n{i}{{from{{transform:scaleX(0)}}}}"
        css += f"#p{i}{{opacity:0;animation:p{i} {dur}s {delay:g}s cubic-bezier(.4,.1,.5,1)}}@keyframes p{i}{{0%{{opacity:1;transform:translateX(0)}}92%{{opacity:1}}100%{{opacity:0;transform:translateX({W:.1f}px)}}}}"
        sewn += (f'<clipPath id="c{i}"><rect id="n{i}" width="{W+2:.1f}" height="{H+4:.1f}" y="-2"/></clipPath><g transform="translate({X:g} {Y:g})"><g clip-path="url(#c{i})"><g transform="scale({s})"><image width="{p["w"]:.2f}" height="{p["h"]:.2f}" href="{p["src"]}"/></g></g>'
                 f'<g id="p{i}"><path d="M0 {H*.55:.1f}C-8 {H*.55+9:.1f} -14 {H*.55-6:.1f} -22 {H*.55+3:.1f}" fill="none" stroke="{GOLD}" stroke-width="1.1" stroke-linecap="round"/><path d="M-1 {H*.55+.9:.1f}L{needle:g} {H*.55-7:.1f}L0 {H*.55-1:.1f}Z" fill="#eef1f6" stroke="{NIGHT}" stroke-width=".5" stroke-linejoin="round"/></g></g>')
        delay += dur - .1
    # the road, twice, so its end meets its start
    p = L["road"]; img = f'<image id="r" x="{p["x"]*rs:.2f}" y="{foot+(p["y"]-84)*rs:.2f}" width="{p["w"]*rs:.2f}" height="{p["h"]*rs:.2f}" href="{p["src"]}"/>'
    b += f'<g id="road" opacity=".62">{img}<use href="#r" x="{length:g}"/></g>'
    b += f'<rect y="{foot:g}" width="{w:g}" height="{h-foot:g}" fill="#5d0b1c"/><rect y="{foot:g}" width="{w:g}" height="{h-foot:g}" fill="url(#weave)"/>'
    css += f"#soil{{animation:soil 3s linear infinite}}@keyframes soil{{to{{transform:translateX(-{3*36/12*4:g}px)}}}}"
    n = 36; b += f'<g id="soil"><path d="M0 {foot+.6:g}' + "".join(f'q9 {-1.6 if k % 2 else 1.6} 18 0' for k in range(int((w + 2 * n) / 18) + 1)) + '" fill="none" stroke="#93b356" stroke-width="2"/></g>'
    b += f'<g transform="translate({w*.0:g} {h*.0:g})"><g id="b1"><g transform="translate(0 {BIRDS[0]:g}) scale(.62)"><g class="flap">{piece("bird")}</g></g></g><g id="b2"><g transform="translate(0 {BIRDS[1]:g}) scale(.46)"><g class="flap" style="animation-delay:-.2s">{piece("bird")}</g></g></g></g>'
    x, s = ride_at
    d = L["dog"]; b += f'<g transform="translate({x-46*s:g} {foot+.8:g}) scale({.62*s:g})"><g id="dog"><image x="{d["x"]:.2f}" y="{d["y"]-84:.2f}" width="{d["w"]:.2f}" height="{d["h"]:.2f}" href="{d["src"]}"/></g></g>'
    b += f'<g transform="translate({x:g} {foot+.6:g}) scale({s:g})">{horse}</g>{sewn}'
    for t, y, size, colour in lines: b += words(t, w / 2, y, size, fill=colour, extra='class="say"')
    e = L["edge"]; k = EDGE
    for y in (0, h - 16 * k):
        for i in range(math.ceil(w / (288 * k))): b += f'<image x="{(e["x"]+288*i)*k:.2f}" y="{y+e["y"]*k:.2f}" width="{e["w"]*k+.2:.2f}" height="{e["h"]*k:.2f}" href="{e["src"]}"/>'
    write(name, w, h, css, b, "Aya Laajoul, AI and machine learning engineering student. A sewn rider crosses a tapestry of their projects.", radius)


NAMES = lambda s, w: (L["name/Aya"]["w"] * s, L["name/Laajoul"]["w"] * s)
SCALE, EDGE, BIRDS = 4, 1, (90, 97)
a, l = NAMES(1.0, 0); gap = 9; left = (288 - a - l - gap) / 2
banner("banner-wide.svg", 288, 148, [("Aya", left, 20.5, 1.0), ("Laajoul", left + a + gap, 18, 1.0)],
       [("AI and machine learning engineering student in Rabat", 64.5, 9, IVORY), ("Looking for a six-month final-year internship", 75, 8, GOLD)], (130, .62), (150, .74), 14, 3)
SCALE, EDGE, BIRDS = 5, .75, (110, 116)
a, l = NAMES(1.02, 0)
banner("banner-phone.svg", 144, 164, [("Aya", (144 - a) / 2, 15, 1.02), ("Laajoul", (144 - l) / 2, 42, 1.02)],
       [("AI and machine learning student in Rabat", 87.5, 8, IVORY), ("Seeking a six-month internship", 97, 8, GOLD)], (149, .58), (80, .68), 14, 4)

# ---------- project cards: 400 x 262, shown at that size and never smaller than a phone's width ----------
SCALE = 1
sway = lambda i, a, b, t, o: f"#{i}{{transform-origin:{o};animation:{i} {t}s ease-in-out infinite alternate}}@keyframes {i}{{from{{transform:{a}}}to{{transform:{b}}}}}"
wave = lambda i, x, y, t: f"#{i}{{transform-origin:{x}px {y}px;animation:{i} {t}s ease-in-out infinite alternate}}@keyframes {i}{{from{{transform:skewY(-7deg) scaleX(.94)}}to{{transform:skewY(6deg)}}}}"
CARDS = [  # file, scene, ground, title, line, moving parts (those before "base" are sewn behind it), motion
    ("job-market", "job-market", "#c4461a", "Job Market Morocco", "What 600 Moroccan job ads ask for", ["base", "visitor"], sway("visitor", "translateX(5px)", "translateX(-3px)", 1.8, "0 0")),
    ("stego", "stego", "#2b3fae", "Stego CNN", "Finds messages hidden in pictures", ["base", "seeker"], sway("seeker", "translate(-6px,1px)", "translate(12px,-1px)", 2.6, "0 0")),
    ("raft", "raft", "#6a2a9c", "Systems, Visualized", "Break a cluster, watch it recover", ["base", "far1", "far2", "left", "right", "leader"], wave("far1", 16, 50, .9) + wave("far2", 116, 50, 1.1) + wave("left", 40, 46, 1) + wave("right", 92, 46, .8) + "#leader{animation:leader 6s ease-in-out infinite}@keyframes leader{0%,30%,100%{transform:translateY(0)}42%,56%{transform:translateY(15px)}70%{transform:translateY(-2px)}76%{transform:translateY(0)}}"),
    ("dispatch", "dispatch", "#0f7a6c", "Dispatch", "A job queue that survives crashes", ["base", "stars", "rider"], sway("rider", "translate(-2px,1px) rotate(1.5deg)", "translate(3px,-3px) rotate(-3deg)", .42, "88px 80px") + "#stars{transform-origin:19px 44px;animation:stars 1.4s ease-in-out infinite alternate}@keyframes stars{from{transform:rotate(-14deg) scale(.86)}to{transform:rotate(14deg) scale(1.08)}}"),
    ("wolf", "wolf", "#4a2f8f", "Wolf Evidence Engine", "Late files make it check again", ["moon", "base", "wolf"], sway("wolf", "translate(-5px,0)", "translate(3px,-1.5px)", .9, "0 0") + sway("moon", "translateY(5px)", "translateY(-2px)", 4, "0 0")),
    ("sunflower", "sunflower", "#1277b0", "Sunflower Farm", "Five ways for sensors to talk", ["sun", "base"], "#sun{transform-origin:115px 41.6px;animation:sun 14s linear infinite}@keyframes sun{to{transform:rotate(360deg)}}"),
    ("votes", "votes", "#b01f63", "Cats vs Dogs", "One vote through five containers", ["ballot", "base", "flag1", "flag2"], wave("flag1", 40, 48, 1) + wave("flag2", 90, 48, .85) + "#ballot{animation:ballot 3.4s ease-in infinite}@keyframes ballot{0%{transform:translateY(-22px);opacity:0}18%{opacity:1}30%,45%{transform:translateY(-6px)}70%{transform:translateY(17px);opacity:1}71%,100%{transform:translateY(17px);opacity:0}}"),
    ("shinobi", "shinobi", "#a3152c", "Shinobi HR", "Several agents weigh each CV", ["base", "scales"], sway("scales", "rotate(-9deg)", "rotate(9deg)", 1.9, "76px 46px")),
    ("fog", "fog", "#0f6f86", "Fog Mirror", "Breathe on the glass, then draw", ["base", "breath", "heart"], "#breath{animation:breath 3.2s ease-out infinite}@keyframes breath{0%{transform:translateX(-5px);opacity:0}30%,60%{opacity:1}100%{transform:translateX(6px);opacity:0}}" + sway("heart", "scale(.94)", "scale(1.05)", 1.1, "75px 53px")),
    ("vibeaudit", "vibeaudit", "#8a5200", "VibeAudit", "Catches leaked keys in your code", ["base", "key", "lens"], sway("key", "rotate(-7deg)", "rotate(7deg)", 1.3, "83px 37px") + sway("lens", "translate(-2px,1px)", "translate(2px,-1px)", 2.1, "0 0")),
    ("bankruptcy", "bankruptcy", "#1f6b46", "Bankruptcy Predictor", "Which companies are at risk, and why", ["base", "tower"], sway("tower", "rotate(-1.5deg)", "rotate(5deg)", 2.2, "117px 84px")),
    ("weather", "meteo", "#3a4a9c", "Local Weather Station", "A circuit board, a server, a rain model", ["base", "cloud", "bird"], sway("cloud", "translateX(-2px)", "translateX(3px)", 3.2, "0 0") + sway("bird", "translate(-5px,2px)", "translate(4px,-2px)", 1.5, "0 0")),
]
for file, scene, ground, title, line, order, css in CARDS:
    w, h = 400, 262; k = 2.62
    e = L["edge"]; z = 1.39
    art = "".join(f'<g id="{o}">{piece(f"{scene}/{o}")}</g>' for o in order)
    b = cloth(ground, w, h, 1.6, 14)
    b += f'<g transform="translate({w/2-65.5*k:g} {-19.5*k:g}) scale({k})"><path d="M-10 84.6q19 -1.6 38 0t38 0t38 0t38 0" fill="none" stroke="{GOLD}" stroke-width="1.2" stroke-linecap="round"/>{art}</g>'
    b += f'<rect y="182" width="{w}" height="80" fill="#160a24" fill-opacity=".72"/><path d="M0 182H{w}" stroke="{GOLD}" stroke-width="3" stroke-dasharray="11 4" stroke-linecap="round" class="run"/>'
    css += ".run{animation:run 2.4s linear infinite}@keyframes run{to{stroke-dashoffset:-30}}"
    assert width(title, "T", 28) < 368 and width(line, "G", 21) < 368, (title, width(line, "G", 21))
    b += words(title, 18, 217, 28, "T", anchor="start") + words(line, 18, 244, 21, "G", "#ffd98a", "start")
    write(f"card-{file}.svg", w, h, css, b, f"{title}: {line}", 14)

# ---------- tech, as name flags hung on lines ----------
TECH = [("#b8242f", "Machine learning", ["Python", "PyTorch", "scikit-learn", "XGBoost", "spaCy", "MLflow", "pandas"]),
        ("#2c4f9e", "Generative AI", ["LangGraph", "LangChain", "OpenAI", "Gemini", "RAG", "Multi-agent"]),
        ("#2f7a52", "Data", ["SQL", "Kafka", "MQTT", "Redis", "PostgreSQL", "Supabase", "SQLite"]),
        ("#c2521d", "Backend and DevOps", ["FastAPI", "Flask", "Docker", "GitHub Actions", "GitLab", "Linux", "Raspberry Pi"]),
        ("#7a3aa8", "Also", ["Java", "TypeScript", "Next.js", "Streamlit"])]


def flags(name, w, size, radius):
    pad, gap, tall, step = size * .62, size * .5, size * 2.0, size * 3.15
    y, b, i = size * 1.0, "", 0
    css = ".f{transform-box:fill-box;transform-origin:50% 0;animation:f 2.6s ease-in-out infinite alternate}@keyframes f{from{transform:rotate(-3.4deg)}to{transform:rotate(3.4deg)}}"
    for colour, group, items in TECH:
        rows, row, used = [], [], 0
        for t in items:
            tw = width(t, "G", size) + 2 * pad
            if row and used + tw + gap > w - 2 * size: rows.append(row); row, used = [], 0
            row.append((t, tw)); used += tw + gap
        rows.append(row); y += size * .55; b += words(group, w / 2, y + size * .3, size * .95, fill=GOLD); y += size * .75
        for row in rows:
            total = sum(q for _, q in row) + gap * (len(row) - 1); x = (w - total) / 2; sag = size * .55
            at = lambda X: y + 4 * sag * (X / w) * (1 - X / w)
            b += f'<path d="M0 {y:.1f}Q{w/2:g} {y+2*sag:.1f} {w:g} {y:.1f}" fill="none" stroke="{GOLD}" stroke-width="{size*.12:.1f}"/>'
            for t, tw in row:
                top = at(x + tw / 2) - 1; i += 1; f = tall * .86
                b += (f'<g transform="translate({x:.1f} {top:.1f})"><g class="f" style="animation-delay:-{i*.37%5.2:.2f}s"><path d="M0 0H{tw:.1f}V{f:.1f}L{tw/2:.1f} {tall*1.02:.1f}L0 {f:.1f}Z" fill="{colour}" stroke="{NIGHT}" stroke-width="{size*.1:.1f}" stroke-linejoin="round"/>'
                      f'<path d="M{size*.2:.1f} {size*.24:.1f}H{tw-size*.2:.1f}V{f-size*.12:.1f}L{tw/2:.1f} {tall*.88:.1f}L{size*.2:.1f} {f-size*.12:.1f}Z" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="{size*.06:.1f}" stroke-dasharray="{size*.24:.1f} {size*.16:.1f}"/>{words(t, tw/2, size*1.2, size)}</g></g>')
                x += tw + gap
            y += step
    h = y - size * .1
    write(name, w, h, css, cloth("#22143f", w, h, 1.6, radius) + b, "Tech I work with. " + " ".join(f"{g}: {', '.join(t)}." for _, g, t in TECH), radius)


flags("tech-wide.svg", 860, 22, 14); flags("tech-phone.svg", 400, 21, 14)

# ---------- buttons ----------
for file, text, colour in [("portfolio", "See my portfolio", "#a3152c"), ("linkedin", "LinkedIn", "#1f57b0"), ("huggingface", "Hugging Face", "#8a5200")]:
    size = 22; w = round(width(text, "G", size) + 52); h = 52
    b = cloth(colour, w, h, 1.2, 12) + f'<rect x="5" y="5" width="{w-10}" height="{h-10}" rx="8" fill="none" stroke="{GOLD}" stroke-width="2" stroke-dasharray="8 4" stroke-linecap="round" class="run"/>' + words(text, w / 2, 33, size)
    write(f"button-{file}.svg", w, h, ".run{animation:run 1.8s linear infinite}@keyframes run{to{stroke-dashoffset:-24}}", b, text, 12)
