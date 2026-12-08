"""Display only: the baseball-card and pay-versus-worth gauge HTML used by app.py. No numbers are computed here."""
from html import escape

FONT = "'Bahnschrift Condensed','Bahnschrift','Oswald','Roboto Condensed','Arial Narrow',sans-serif"

CSS = f"""<style>
h1, h3, [data-testid="stMetricValue"] {{font-family:{FONT} !important; letter-spacing:.02em;}}
h1 {{text-transform:uppercase; border-bottom:4px double #14365d; padding-bottom:.3rem !important;}}
[data-testid="stVerticalBlockBorderWrapper"] {{background:#fffdf7;}}
.bc {{background:#fffdf7; border-radius:18px; padding:12px; box-shadow:0 10px 26px rgba(40,30,10,.22); max-width:380px; margin:0 auto; font-family:{FONT}; color:#1d2430;}}
.bc-in {{border:3px solid var(--c); border-radius:11px; overflow:hidden;}}
.bc-art {{position:relative; height:250px; background:repeating-conic-gradient(from 0deg at 50% 62%, var(--c) 0 9deg, var(--d) 9deg 18deg);}}
.bc-diamond {{position:absolute; left:50%; top:52%; width:130px; height:130px; transform:translate(-50%,-50%) rotate(45deg); background:#fffdf7; border:5px solid #d9a441; border-radius:8px;}}
.bc-init {{position:absolute; left:50%; top:52%; transform:translate(-50%,-50%); font-size:62px; font-weight:700; color:var(--d);}}
.bc-pos {{position:absolute; top:10px; left:10px; background:#d9a441; color:#1d2430; font-weight:700; font-size:18px; padding:2px 12px; border-radius:20px;}}
.bc-yr {{position:absolute; top:10px; right:12px; color:#fffdf7; font-weight:700; font-size:18px; text-shadow:0 1px 3px rgba(0,0,0,.5);}}
.bc-name {{background:var(--d); color:#fffdf7; text-align:center; padding:8px 6px 6px; border-top:4px solid #d9a441;}}
.bc-name b {{display:block; font-size:27px; line-height:1.1; text-transform:uppercase; letter-spacing:.04em;}}
.bc-name span {{font-size:15px; opacity:.85;}}
.bc-stats {{display:grid; grid-template-columns:repeat(3,1fr); text-align:center;}}
.bc-stats div {{padding:7px 2px; border-top:1px solid #e6dcc4;}}
.bc-stats small {{display:block; font-size:12px; color:#7b6f57; letter-spacing:.08em;}}
.bc-stats strong {{font-size:23px;}}
.bc-deal {{text-align:center; font-size:14px; padding:6px; background:#efe6cf; color:#4a4131;}}
.gg {{font-family:{FONT}; color:#1d2430; background:#fffdf7; border:1px solid #d9cdb2; border-radius:12px; padding:12px 18px 10px;}}
.gg-title {{font-size:17px; font-weight:700; text-transform:uppercase; letter-spacing:.05em;}}
.gg-area {{position:relative; height:108px; margin:6px 4px 0;}}
.gg-track {{position:absolute; left:0; right:0; top:46px; height:16px; border-radius:9px; background:#e8dfc8;}}
.gg-band {{position:absolute; top:46px; height:16px; border-radius:9px; background:#f3c98b;}}
.gg-worth {{position:absolute; top:43px; width:18px; height:18px; margin-left:-11px; background:#e08a1e; border:2px solid #fff; transform:rotate(45deg);}}
.gg-pin {{position:absolute; width:4px; margin-left:-2px; height:24px;}}
.gg-lab {{position:absolute; transform:translateX(-50%); white-space:nowrap; font-size:17px; font-weight:700;}}
.gg-key {{font-size:13px; color:#6d6350;}}
</style>"""

COLOURS = {"C": ("#7a4b2a", "#5b3318"), "IF": ("#1f5c8b", "#14365d"), "OF": ("#2f7a55", "#1c5238"), "DH": ("#8b2f3c", "#62202a")}


def group(pos):
    first = str(pos).split("-")[0]
    return "C" if first == "C" else "DH" if first == "DH" else "OF" if first in ("LF", "CF", "RF", "OF") else "IF"


def card(name, pos, team, age, deal, stats):
    c, d = COLOURS[group(pos)]
    parts = [w for w in name.split() if w.rstrip(".").lower() not in ("jr", "sr", "ii", "iii")]
    initials = (parts[0][0] + parts[-1][0]).upper()
    sub = " · ".join(x for x in [team, f"Age {age}"] if x)
    cells = "".join(f"<div><small>{k}</small><strong>{v}</strong></div>" for k, v in stats)
    return (f'<div class="bc" style="--c:{c};--d:{d}"><div class="bc-in">'
            f'<div class="bc-art"><div class="bc-pos">{escape(pos)}</div><div class="bc-yr">2026 SEASON</div>'
            f'<div class="bc-diamond"></div><div class="bc-init">{escape(initials)}</div></div>'
            f'<div class="bc-name"><b>{escape(name)}</b><span>{escape(sub)}</span></div>'
            f'<div class="bc-stats">{cells}</div><div class="bc-deal">{escape(deal)}</div></div></div>')


def gauge(worth, lo, hi, paid, ask, paid_text):
    top = max(hi, paid, ask) * 1.08
    at = lambda v: 100 * v / top
    inside = lambda v: min(max(at(v), 9), 91)          # keep labels on screen
    return (f'<div class="gg"><div class="gg-title">Pay vs worth</div><div class="gg-area">'
            f'<div class="gg-track"></div><div class="gg-band" style="left:{at(lo):.1f}%;width:{at(hi) - at(lo):.1f}%"></div>'
            f'<div class="gg-lab" style="left:{inside(paid):.1f}%;top:0;color:#14365d">PAID {paid_text}</div>'
            f'<div class="gg-pin" style="left:{at(paid):.1f}%;top:24px;background:#14365d"></div>'
            f'<div class="gg-worth" style="left:{at(worth):.1f}%"></div>'
            f'<div class="gg-pin" style="left:{at(ask):.1f}%;top:62px;background:#c0392b"></div>'
            f'<div class="gg-lab" style="left:{inside(ask):.1f}%;top:86px;color:#c0392b">ASKING ${ask:,.1f}M</div></div>'
            f'<div class="gg-key">Orange diamond: worth (${worth:,.1f}M). Shaded: typical range. Scale: $0 to ${top:,.0f}M.</div></div>')
