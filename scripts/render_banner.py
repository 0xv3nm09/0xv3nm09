#!/usr/bin/env python3
"""Render the animated profile banner.

Same rule as the posters in the project repositories: the image is generated,
committed next to the script that made it, and carries its own long description
so a screen reader gets the same content a sighted reader does.

    python3 scripts/render_banner.py

Writes `docs/banner.svg` (animated, shown in the README) and, when
`rsvg-convert` is available, `docs/banner.png` as a static fallback.

Motion lives entirely in the stylesheet, and the stylesheet honours
`prefers-reduced-motion`, so a reader who has asked for stillness gets a
static image rather than a moving one.
"""

from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"

W, H = 1280, 520


def rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(c: str, t: float, target: str) -> str:
    (r, g, b), (R, G, B) = rgb(c), rgb(target)
    return "#%02X%02X%02X" % (
        round(r + (R - r) * t), round(g + (G - g) * t), round(b + (B - b) * t))


def light(c: str, t: float = 0.26) -> str:
    return mix(c, t, "#FFFFFF")


def dark(c: str, t: float = 0.40) -> str:
    return mix(c, t, "#000000")


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# The banner sits on a GitHub profile, and GitHub has two themes. A dark slab
# reads as a hole punched in a light page, so the ground is a warm light
# neutral — cement — which holds its own against white and against #0D1117.
# Every other colour is derived from it, so the two can never drift apart.

BG = "#E7E4DD"          # the ground: cement
INK = "#161A23"
DIM = "#474E60"
FAINT = "#6B7384"
EDGE = "#C8C4BA"

# Scene tokens, all pitched against that ground.
TRACK = "#B4AEA2"       # the loop's body
TRACK_NEAR = "#9B9486"  # its near half, lit harder
DROP = "#C2BDB2"        # the track's offset shadow
SHADOW = "#C6C1B6"      # what each block casts
BORDER = "#D0CCC3"      # a hairline, so the slab has an edge on a white page
RX = 16                 # and a corner, for the same reason
AURORA_OP = "0.22"      # the washes stay a hint on a pale ground, not a haze

# The accents are one family of hues, darkened to carry on cement. On a dark
# ground they would be used neat; here they would glare, so each is mixed
# toward black by the same amount and stays in step with the rest.
ACCENT_SHIFT = 0.34


def accent(c: str) -> str:
    return dark(c, ACCENT_SHIFT)


def label_ink(c: str) -> str:
    """Stage names sit on the ground, not on their block: darker still."""
    return dark(c, 0.50)


PURPLE = accent("#A371F7")
INDIGO = accent("#6D7CFF")
CYAN = accent("#3FD8E0")
GREEN = accent("#3FB950")
AMBER = accent("#E3A93C")
PINK = accent("#F778BA")
MINT = accent("#49D6A8")
TEAL = accent("#2DD4BF")

NAME = "MUHAMMAD OMAID"
ROLE = "FOUNDER  &  HEAD OF AI  ·  MAGNUS MAGE"

LEAD = [
    "I build AI and Web3 systems an organisation can hand real work to — where",
    "the model proposes, deterministic code holds the authority, every decision",
    "leaves a receipt anyone can re-run, and a human stays in the loop.",
]


# the loop, in the order the pulse travels it
STAGES = [
    (0.000, INDIGO, "PLAN",    "left"),
    (0.125, PURPLE, "CODE",    "up"),
    (0.375, PINK,   "BUILD",   "down"),
    (0.500, AMBER,  "TEST",    "right"),
    (0.625, GREEN,  "RELEASE", "up"),
    (0.875, CYAN,   "MONITOR", "down"),
]

HACK = (AMBER, "HACKATHONS", "1× winner · more to come")

FOOTER = [
    ("PYTHON · TYPESCRIPT · SOLIDITY · PYTORCH", DIM, "start", 64),
    ("ON-PREM & AIR-GAPPED  ·  NO DATA LEAVES THE BUILDING", FAINT, "middle", W / 2),
    ("8+ YEARS  ·  PK · KR · SE · AE", FAINT, "end", W - 64),
]

CX, CY = 985, 298      # centre of the loop, which is also the AI core
RA, RB = 155, 172      # half-width and height of the figure-eight
CYCLE = 13             # seconds for one trip round the loop


def loop_point(s: float) -> tuple[float, float, float]:
    """A point on the track, plus how near it is to the viewer.

    The track is a Gerono lemniscate — the figure-eight the loop is drawn as
    everywhere — walked from the left tip. Depth comes out of the same
    parameter that places the point: the lower half of the eight is the near
    half, so it is drawn bigger and brighter than the half behind it.
    """
    t = math.pi + 2 * math.pi * s
    x = CX + RA * math.cos(t)
    y = CY - RB * math.sin(t) * math.cos(t)
    near = 0.80 + 0.34 * ((y - CY) / (RB / 2) + 1) / 2
    return x, y, near


ALT = (
    "Muhammad Omaid — Founder and Head of AI at Magnus Mage. A pale cement-grey "
    "banner with a slowly drifting colour wash behind it. The lead text: I build "
    "AI and Web3 "
    "systems an organisation can hand real work to — where the model proposes, "
    "deterministic code holds the authority, every decision leaves a receipt "
    "anyone can re-run, and a human stays in the loop. Below it a tag reads "
    "HACKATHONS — one win so far, more to come. On the "
    "right, an animated figure-eight delivery loop drawn as a solid raised track. "
    "Six coloured blocks stand on it in order — PLAN, CODE, BUILD, TEST, RELEASE "
    "and MONITOR — each casting a shadow, and at the crossing where both halves "
    "of the loop meet sits a cut gem labelled AI CORE. A pulse of light runs the "
    "whole circuit without stopping, passing through the core twice a lap, and "
    "each block lifts and lights up as the pulse reaches it. Along the bottom: "
    "Python, TypeScript, Solidity, PyTorch; on-premises and air-gapped, no data "
    "leaves the building; 8+ years; delivered in Pakistan, South Korea, Sweden and the UAE."
)


STYLE = """
.aurora  { animation: drift 26s ease-in-out infinite alternate; }
.aurora2 { animation: drift2 31s ease-in-out infinite alternate; }
.aurora3 { animation: drift3 23s ease-in-out infinite alternate; }
.mote    { animation: mote 14s ease-in-out infinite alternate; }
.m1 { animation-delay: -1s } .m2 { animation-delay: -5s } .m3 { animation-delay: -9s }
.m4 { animation-delay: -3s } .m5 { animation-delay: -7s }
.flow    { animation: flow 2.4s linear infinite; }
.halo    { animation: breathe 5s ease-in-out infinite; }
.corering{ transform-box: fill-box; transform-origin: center;
           animation: corering 3.25s ease-out infinite; }
.cr2 { animation-delay: -1.6s }
.core    { transform-box: fill-box; transform-origin: center;
           animation: corebeat 6.5s ease-in-out infinite; }

@keyframes drift  { from { transform: translate(0,0) } to { transform: translate(70px,34px)  } }
@keyframes drift2 { from { transform: translate(0,0) } to { transform: translate(-56px,40px) } }
@keyframes drift3 { from { transform: translate(0,0) } to { transform: translate(40px,-44px) } }
@keyframes mote   { 0%,100% { transform: translateY(0); opacity:.28 }
                    50%     { transform: translateY(-16px); opacity:.58 } }
@keyframes breathe{ 0%,100% { opacity: .05 } 50% { opacity: .15 } }
@keyframes flow   { to { stroke-dashoffset: -44 } }
@keyframes flash  { 0% { opacity: 0 } 6% { opacity: .85 } 34%,100% { opacity: 0 } }
@keyframes lift   { 0% { transform: translateY(0) } 6% { transform: translateY(-5px) }
                    40%,100% { transform: translateY(0) } }
@keyframes corering { 0% { transform: scale(.35); opacity: .8 }
                      100% { transform: scale(1.75); opacity: 0 } }
@keyframes corebeat { 0%,100% { transform: scale(1) } 50% { transform: scale(1.07) } }
"""


def travel_css() -> str:
    """Keyframes for anything that rides the track.

    Sampled from loop_point, so the pulse and the stage blocks agree about
    where the track is by construction — there is no second copy of the
    geometry to drift out of step with the first.
    """
    rows = []
    for i in range(97):
        x, y, near = loop_point(i / 96)
        rows.append(f"  {i/96*100:.4g}% {{ transform: translate({x:.1f}px,{y:.1f}px) "
                    f"scale({near:.3f}) }}")
    out = ["@keyframes travel {", "\n".join(rows), "}",
           f".travel {{ animation: travel {CYCLE}s linear infinite; }}"]
    # each stage lights as the pulse reaches it
    for frac, _tone, name, _side in STAGES:
        out.append(f".s_{name} {{ animation-delay: {frac * CYCLE:.2f}s; }}")
    out.append(f".flash {{ animation: flash {CYCLE}s ease-out infinite; }}")
    out.append(f".lift  {{ animation: lift {CYCLE}s ease-out infinite; }}")
    return "\n".join(out)


def render() -> str:
    parts: list[str] = []
    add = parts.append

    def txt(x, y, s_, *, size=15, fill=INK, weight=400, mono=False,
            anchor="start", spacing=None, cls=None, opacity=None):
        fam = ("ui-monospace, SFMono-Regular, Menlo, monospace" if mono
               else "Inter, Segoe UI, Helvetica Neue, Arial, sans-serif")
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        kl = f' class="{cls}"' if cls else ""
        op = f' opacity="{opacity}"' if opacity is not None else ""
        add(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"'
            f'{ls}{kl}{op}>{esc(s_)}</text>')

    def slab(cx, cy, a, h, base, op=1.0):
        """A solid block: its top face, and the two walls that carry it."""
        b = a / 2
        for pts, fill in (
            (f"{cx-a},{cy} {cx},{cy+b} {cx},{cy+b+h} {cx-a},{cy+h}", dark(base, .34)),
            (f"{cx+a},{cy} {cx},{cy+b} {cx},{cy+b+h} {cx+a},{cy+h}", dark(base, .60)),
            (f"{cx},{cy-b} {cx+a},{cy} {cx},{cy+b} {cx-a},{cy}", mix(base, .42, BG)),
        ):
            add(f'<polygon points="{pts}" fill="{fill}" opacity="{op}"/>')
        add(f'<polygon points="{cx},{cy-b} {cx+a},{cy} {cx},{cy+b} {cx-a},{cy}" '
            f'fill="none" stroke="{light(base,.3)}" stroke-width="1.2" '
            f'opacity="{op*.9}"/>')

    def track(lo, hi, step=0.002):
        pts, t = [], lo
        while t <= hi + 1e-9:
            x, y, _ = loop_point(t)
            pts.append(f"{x:.1f},{y:.1f}")
            t += step
        return "M " + " L ".join(pts)

    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="{esc(ALT)}">')
    add(f'<title>{esc(ALT)}</title>')
    add(f'<style>/*<![CDATA[*/{STYLE}{travel_css()}/*]]>*/</style>')

    add("<defs>")
    for n, c in (("au1", CYAN), ("au2", GREEN), ("au3", INDIGO), ("au4", TEAL)):
        add(f'<radialGradient id="{n}"><stop offset="0%" stop-color="{c}" '
            f'stop-opacity="0.55"/><stop offset="100%" stop-color="{c}" '
            f'stop-opacity="0"/></radialGradient>')
    add(f'<linearGradient id="nameg" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{CYAN}"/>'
        f'<stop offset="52%" stop-color="{MINT}"/>'
        f'<stop offset="100%" stop-color="{INDIGO}"/></linearGradient>')
    add('<filter id="soft" x="-60%" y="-60%" width="220%" height="220%">'
        '<feGaussianBlur stdDeviation="26"/></filter>')
    add('<filter id="glow" x="-80%" y="-80%" width="260%" height="260%">'
        '<feGaussianBlur stdDeviation="7"/></filter>')
    add("</defs>")

    add(f'<rect width="{W}" height="{H}" rx="{RX}" fill="{BG}"/>')

    add(f'<g filter="url(#soft)" opacity="{AURORA_OP}">')
    add('<ellipse class="aurora"  cx="250" cy="140" rx="300" ry="190" fill="url(#au1)"/>')
    add('<ellipse class="aurora2" cx="990" cy="400" rx="340" ry="210" fill="url(#au2)"/>')
    add('<ellipse class="aurora3" cx="760" cy="60"  rx="280" ry="160" fill="url(#au3)"/>')
    add('<ellipse class="aurora2" cx="120" cy="490" rx="240" ry="150" fill="url(#au4)"/>')
    add("</g>")

    for cx, cy, sz, c, cls in [(124, 430, 12, CYAN, "m1"), (690, 150, 9, PINK, "m2"),
                               (640, 420, 11, PURPLE, "m3"), (318, 452, 8, GREEN, "m4"),
                               (486, 420, 7, AMBER, "m5")]:
        add(f'<g class="mote {cls}" opacity="0.4">')
        slab(cx, cy, sz, sz * 1.1, c, op=0.75)
        add("</g>")

    # ---- masthead
    txt(64, 140, NAME, size=46, fill="url(#nameg)", weight=800, spacing="0.015em")
    txt(64, 172, ROLE, size=14, fill=DIM, weight=600, spacing="0.16em", mono=True)
    add(f'<rect x="64" y="200" width="430" height="1" fill="{EDGE}"/>')

    for i, line in enumerate(LEAD):
        txt(64, 242 + i * 30, line, size=17,
            fill=INK if i == 0 else DIM, weight=450)


    # ---- hackathons
    tone, head, sub = HACK
    label = f"{head}  {sub}"
    tw = 7.6 * len(label) + 48
    add(f'<rect x="64" y="332" width="{tw}" height="38" rx="19" '
        f'fill="{mix(tone,.88,BG)}" stroke="{tone}" stroke-width="1.2" '
        f'stroke-opacity="0.6"/>')
    add(f'<circle cx="{64+22}" cy="351" r="5" fill="{tone}"/>')
    add(f'<circle cx="{64+22}" cy="351" r="11" fill="{tone}" filter="url(#glow)" '
        f'opacity="0.45" class="halo"/>')
    txt(64 + 38, 356, head, size=12.5, fill=tone, weight=800,
        spacing="0.1em", mono=True)
    txt(64 + 38 + 8.6 * len(head) + 14, 356, sub, size=12.5, fill=DIM, weight=500)

    # ---- the loop: an extruded track, carrying the stages
    add(f'<path d="{track(0,1)}" fill="none" stroke="{DROP}" stroke-width="22" '
        f'stroke-linecap="round" transform="translate(0,9)" opacity="0.75"/>')
    add(f'<path d="{track(0,1)}" fill="none" stroke="{TRACK}" stroke-width="20" '
        f'stroke-linecap="round"/>')
    for lo, hi in ((0.25, 0.5), (0.75, 1.0)):     # the near half, lit harder
        add(f'<path d="{track(lo,hi)}" fill="none" stroke="{TRACK_NEAR}" '
            f'stroke-width="20" stroke-linecap="round"/>')
    add(f'<path class="flow" d="{track(0,1)}" fill="none" stroke="{INDIGO}" '
        f'stroke-width="2.2" stroke-opacity="0.5" stroke-dasharray="6 16"/>')

    # ---- stages, far ones first so the near ones overlap them
    for frac, tone, name, side in sorted(STAGES, key=lambda r: loop_point(r[0])[1]):
        px, py, near = loop_point(frac)
        a, h = 19 * near, 26 * near
        add(f'<ellipse cx="{px:.1f}" cy="{py+4:.1f}" rx="{a*1.5:.1f}" '
            f'ry="{a*0.62:.1f}" fill="{SHADOW}" opacity="0.6"/>')
        add(f'<ellipse class="halo" cx="{px:.1f}" cy="{py-h/2:.1f}" rx="{a*1.9:.1f}" '
            f'ry="{a*1.5:.1f}" fill="{tone}" filter="url(#glow)"/>')
        add(f'<g class="lift s_{name}">')
        top = py - a / 2 - h
        slab(px, top, a, h, tone)
        add(f'<polygon class="flash s_{name}" points="{px},{top-a/2:.1f} '
            f'{px+a:.1f},{top:.1f} {px},{top+a/2:.1f} {px-a:.1f},{top:.1f}" '
            f'fill="{light(tone,.7)}" opacity="0"/>')
        add("</g>")
        if side == "left":
            txt(px - a - 16, py + 5, name, size=12.5, fill=label_ink(tone),
                weight=800, spacing="0.12em", mono=True, anchor="end")
        elif side == "right":
            txt(px + a + 16, py + 5, name, size=12.5, fill=label_ink(tone),
                weight=800, spacing="0.12em", mono=True)
        elif side == "up":
            txt(px, top - a / 2 - 13, name, size=12.5, fill=label_ink(tone),
                weight=800, spacing="0.12em", mono=True, anchor="middle")
        else:
            txt(px, py + 27, name, size=12.5, fill=label_ink(tone),
                weight=800, spacing="0.12em", mono=True, anchor="middle")

    # ---- the AI core, sitting on the crossing every lap passes through
    gw, gh = 29, 33
    add(f'<ellipse class="halo" cx="{CX}" cy="{CY}" rx="50" ry="42" fill="{CYAN}" '
        f'filter="url(#glow)"/>')
    for cls in ("corering", "corering cr2"):
        add(f'<ellipse class="{cls}" cx="{CX}" cy="{CY}" rx="54" ry="30" fill="none" '
            f'stroke="{CYAN}" stroke-width="2"/>')
    add(f'<g class="core">')
    for pts, fill in (
        (f"{CX},{CY-gh} {CX-gw},{CY} {CX},{CY}", light(CYAN, .34)),
        (f"{CX},{CY-gh} {CX+gw},{CY} {CX},{CY}", light(CYAN, .06)),
        (f"{CX},{CY+gh} {CX-gw},{CY} {CX},{CY}", dark(CYAN, .40)),
        (f"{CX},{CY+gh} {CX+gw},{CY} {CX},{CY}", dark(CYAN, .62)),
    ):
        add(f'<polygon points="{pts}" fill="{fill}"/>')
    add(f'<polygon points="{CX},{CY-gh} {CX+gw},{CY} {CX},{CY+gh} {CX-gw},{CY}" '
        f'fill="none" stroke="{light(CYAN,.5)}" stroke-width="1.4"/>')
    add("</g>")
    txt(CX, CY + gh + 22, "AI CORE", size=12, fill=label_ink(CYAN), weight=800,
        spacing="0.14em", mono=True, anchor="middle")

    # ---- what travels the loop
    for i, (delay, r, op) in enumerate(((0, 6.5, 1), (-0.22, 4.4, .6),
                                        (-0.44, 3.0, .35),
                                        (-CYCLE / 2, 6.5, 1),
                                        (-CYCLE / 2 - 0.22, 4.4, .6))):
        add(f'<g class="travel" style="animation-delay:{delay}s">')
        add(f'<circle r="{r*2.3:.1f}" fill="{CYAN}" filter="url(#glow)" '
            f'opacity="{op*0.55:.2f}"/>')
        add(f'<circle r="{r:.1f}" fill="{INK}" opacity="{op}"/>')
        add("</g>")

    add(f'<rect x="64" y="468" width="{W - 128}" height="1" fill="{EDGE}"/>')
    for label, fill, anchor, x in FOOTER:
        txt(x, 496, label, size=12.5, fill=fill, weight=600,
            spacing="0.08em", mono=True, anchor=anchor)

    add(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="{RX}" '
        f'fill="none" stroke="{BORDER}" stroke-width="1"/>')
    add("</svg>")
    return "\n".join(parts)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    svg = OUT / "banner.svg"
    svg.write_text(render(), encoding="utf-8")
    print(f"wrote {svg.relative_to(ROOT)}  ({svg.stat().st_size/1024:.1f} KB)")
    if shutil.which("rsvg-convert"):
        png = OUT / "banner.png"
        subprocess.run(["rsvg-convert", "-w", str(W * 2), "-o", str(png), str(svg)],
                       check=True)
        print(f"wrote {png.relative_to(ROOT)}")
    else:
        print("rsvg-convert not found — SVG written, PNG skipped")


if __name__ == "__main__":
    main()
