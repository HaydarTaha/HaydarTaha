"""Draw the README hero: a Bosphorus scene lit by the last 90 days of GitHub activity.

Usage: GH_TOKEN=... python3 scripts/build_hero.py [--season winter] [--out assets]
Standard library only. If the API call fails, the script exits and leaves the old images alone.
"""
import argparse
import json
import os
import random
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

LOGIN = "HaydarTaha"
DAYS = 90
W, H, SEA = 840, 460, 312
FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

THEMES = {
    "light": dict(
        sky=["#8FCBE3", "#CDE8EA", "#FCE3BC"], far="#A9C3CF", mid="#6F9BB0", near="#3F7390",
        sea=["#3C9DB2", "#2A86A0", "#1C6C8A", "#145673"], bridge="#5B7F93", hull="#17324A",
        cabin="#FFFFFF", glass="#2B5D7A", gull="#FFFFFF", glint="#FFF3D6",
        lit="#FFE08A", unlit="#5F8EA8", snow="#FFFFFF", snow_far="#E4EFF3", snow_mid="#B9D0DB",
        trees=dict(spring=["#E07BB0", "#C9568F"], summer=["#5E9C6B", "#437F58"], autumn=["#E0913A", "#BF5F2C"]),
    ),
    "dark": dict(
        sky=["#141C4A", "#34397F", "#C76D7E"], far="#4A4585", mid="#2F316E", near="#1D2255",
        sea=["#2C4C8C", "#223D78", "#1A2F64", "#132350"], bridge="#8D7FB5", hull="#0F1738",
        cabin="#E9ECF7", glass="#FFC766", gull="#D9DDF2", glint="#FFC98A",
        lit="#FFD27A", unlit="#33397A", snow="#DDE3FA", snow_far="#7374B2", snow_mid="#54589C",
        trees=dict(spring=["#B4558F", "#8A3D78"], summer=["#2F5F63", "#234A55"], autumn=["#A9583F", "#7E3F45"]),
    ),
}


def fetch_days():
    query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionLevel}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "User-Agent": "profile-hero"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    weeks = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = sorted((d["date"], LEVELS[d["contributionLevel"]]) for w in weeks for d in w["contributionDays"])
    return [level for _, level in days][-DAYS:]


def season_now():
    month = datetime.now(ZoneInfo("Europe/Istanbul")).month
    return {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer"}.get(month, "autumn")


def city():
    """Return the skyline path, the roof edges (for snow) and every window slot, oldest day first."""
    body, roofs, slots = "", "", []
    for start, end, seed in ((0, 372, 5), (772, 840, 9)):
        r, x = random.Random(seed), start
        while x < end:
            w, h = r.randint(12, 20), r.randint(16, 38)
            top = SEA - h
            roof = f"L{x + w / 2} {top - 6}L{x + w} {top}" if r.random() < .5 else f"H{x + w}"
            body += f"M{x} {SEA}V{top}{roof}V{SEA}Z"
            roofs += f"M{x} {top}{roof}"
            columns = (x + w / 2 - 4.5, x + w / 2 + 1.5) if w >= 14 else (x + w / 2 - 1.5,)
            slots += [(cx, y) for cx in columns for y in range(top + 5, SEA - 5, 8)]
            x += w
    slots = [s for s in slots if s[0] < W - 4]
    step = len(slots) / DAYS
    assert step >= 1, f"only {len(slots)} windows for {DAYS} days"
    return body, roofs, [slots[int(i * step)] for i in range(DAYS)]


def windows(slots, days, t, dark):
    days = [0] * (DAYS - len(days)) + days
    out = ""
    for (x, y), level in zip(slots, days):
        if level == 0:
            out += f'<rect x="{x:.1f}" y="{y}" width="3" height="4" fill="{t["unlit"]}"/>'
            continue
        if dark:
            out += f'<circle cx="{x + 1.5:.1f}" cy="{y + 2}" r="{level + 2}" fill="{t["lit"]}" opacity=".2"/>'
        out += f'<rect x="{x:.1f}" y="{y}" width="3" height="4" fill="{t["lit"]}" opacity="{.7 + level * .075:.2f}"/>'
    return out


def mosque(x, b, s, c):
    p = lambda dx, dy: f"{x + dx * s:.1f} {b - dy * s:.1f}"
    out = (f'<path fill="{c}" d="M{p(-44, 0)}V{b - 22 * s:.1f}H{x - 34 * s:.1f}A{14 * s} {14 * s} 0 0 1 {p(-20, 34)}'
           f'H{x - 22 * s:.1f}A{22 * s} {24 * s} 0 0 1 {p(22, 34)}H{x + 20 * s:.1f}A{14 * s} {14 * s} 0 0 1 {p(34, 22)}'
           f'H{x + 44 * s:.1f}V{b}Z"/><path stroke="{c}" stroke-width="{1.6 * s:.1f}" d="M{p(0, 56)}V{b - 68 * s:.1f}"/>')
    for dx, h in ((-52, 78), (-31, 62), (31, 62), (52, 78)):
        out += (f'<path fill="{c}" d="M{p(dx - 2.4, 0)}V{b - h * s:.1f}L{p(dx, h + 15)}L{p(dx + 2.4, h)}V{b}Z"/>'
                f'<rect fill="{c}" x="{x + (dx - 4) * s:.1f}" y="{b - (h - 14) * s:.1f}" width="{8 * s:.1f}" height="{3 * s:.1f}"/>')
    return out


def galata(c):
    return (f'<path transform="translate(262 302) scale(.86)" fill="{c}" d="M-13 0V-62H-16V-68H-13V-80H-15L0 -108L15 -80'
            f'H13V-68H16V-62H13V0Z"/>')


def bridge(t, dark, winter):
    a, b, top, deck = 452, 676, 214, 277
    steel = "#C9C0EA" if dark and winter else t["bridge"]
    cable = lambda x: deck - 6 - (deck - 6 - top) * ((x - (a + b) / 2) / ((b - a) / 2)) ** 2
    hangers = "".join(f"M{x} {cable(x):.1f}V{deck}" for x in range(a + 14, b, 14))
    lamps = "".join(f'<circle cx="{a + (b - a) * i / 16:.0f}" cy="{cable(a + (b - a) * i / 16):.1f}" r="1.9"/>'
                    for i in range(17)) if dark else ""
    return (f'<g fill="none" stroke="{steel}"><path stroke-width="1" opacity=".65" d="{hangers}"/>'
            f'<path stroke-width="2.4" d="M{a - 86} {deck}L{a} {top}Q{(a + b) / 2} {2 * (deck - 6) - top} {b} {top}L{b + 92} {deck}"/>'
            f'<path stroke-width="5" d="M330 {deck}H840"/><path stroke-width="6" d="M{a - 5} {SEA}V{top - 4}M{a + 5} {SEA}V{top - 4}'
            f'M{b - 5} {SEA}V{top - 4}M{b + 5} {SEA}V{top - 4}"/></g><g fill="{t["lit"]}">{lamps}</g>')


def maidens_tower(t, winter):
    x, y = 726, 338
    roof = t["snow"] if winter else "#C8523A"
    return (f'<path fill="{t["near"]}" d="M{x - 46} {y + 4}Q{x} {y - 12} {x + 46} {y + 4}Z"/>'
            f'<path fill="{t["cabin"]}" d="M{x - 30} {y - 4}V{y - 20}H{x + 30}V{y - 4}Z"/>'
            f'<path fill="#C8523A" d="M{x - 33} {y - 20}L{x - 25} {y - 28}H{x + 25}L{x + 33} {y - 20}Z"/>'
            f'<path fill="{roof}" d="M{x - 29} {y - 24}L{x - 25} {y - 28}H{x + 25}L{x + 29} {y - 24}Z"/>'
            f'<path fill="{t["cabin"]}" d="M{x - 9} {y - 26}V{y - 58}H{x + 9}V{y - 26}Z"/>'
            f'<path fill="{t["near"]}" d="M{x - 12} {y - 58}H{x + 12}L{x + 7} {y - 66}Q{x} {y - 78} {x - 7} {y - 66}Z"/>'
            f'<path stroke="{t["near"]}" stroke-width="1.6" d="M{x} {y - 72}V{y - 88}"/><g fill="{t["glass"]}">'
            f'<rect x="{x - 3}" y="{y - 51}" width="6" height="8" rx="3"/><rect x="{x - 22}" y="{y - 15}" width="5" height="7" rx="2"/>'
            f'<rect x="{x - 2.5}" y="{y - 15}" width="5" height="7" rx="2"/><rect x="{x + 17}" y="{y - 15}" width="5" height="7" rx="2"/></g>')


def ferry(t):
    """The hull is symmetric, so the ferry can sail both ways without turning."""
    row = lambda xs, y: "".join(f'<rect x="{x}" y="{y}" width="7" height="6" rx="1.5"/>' for x in xs)
    return (f'<path fill="{t["cabin"]}" d="M-66 -18V-34H-48V-50H48V-34H66V-18Z"/><path fill="{t["cabin"]}" d="M-20 -50V-59H20V-50Z"/>'
            f'<path fill="#F2B632" d="M-8 -59V-80H8V-59Z"/><path fill="{t["hull"]}" d="M-8 -74H8V-81H-8Z"/>'
            f'<path stroke="{t["cabin"]}" stroke-width="2" d="M-34 -50V-70M34 -50V-70"/>'
            f'<g fill="{t["glass"]}">{row(range(-56, 53, 12), -31)}{row(range(-38, 35, 12), -46)}'
            f'<rect x="-15" y="-57" width="30" height="4" rx="1"/></g>'
            f'<path fill="{t["hull"]}" d="M-84 -20H84Q78 -4 66 4H-66Q-78 -4 -84 -20Z"/><path stroke="#D9482F" stroke-width="3" d="M-81 -14H81"/>')


def wave(y, amp, length):
    count = int((W + 3 * length) / length)
    return f"M{-length} {y}" + f"q{length / 4} {-amp} {length / 2} 0t{length / 2} 0" * count + f"V{H}H{-length}Z"


def trees(colors):
    out = ""
    for x, s in ((386, .9), (408, 1.15), (430, .8), (590, .9), (612, 1.1), (636, 1.3), (662, 1), (760, .9)):
        out += (f'<g transform="translate({x} {SEA}) scale({s})"><path stroke="#4A3B45" stroke-width="2" d="M0 0V-9"/>'
                f'<g fill="{colors[1]}"><circle cx="-6" cy="-11" r="6"/><circle cx="7" cy="-12" r="6"/></g>'
                f'<g fill="{colors[0]}"><circle cx="0" cy="-17" r="7"/><circle cx="-4" cy="-13" r="4"/></g></g>')
    return out


def snowfall(t):
    out = ""
    for layer, (count, size, seed) in enumerate(((46, 1.5, 1), (30, 2.4, 2)), 1):
        r = random.Random(seed)
        spots = [(r.randint(0, W), r.randint(0, H)) for _ in range(count)]
        dots = "".join(f'<circle cx="{x}" cy="{y + shift}" r="{size}"/>' for shift in (-H, 0) for x, y in spots)
        out += f'<g class="snow{layer}" fill="{t["snow"]}" opacity=".85">{dots}</g>'
    return out


def season_layers(season, t):
    """Return (behind the sea, on the sea, over everything) for the season."""
    if season == "winter":
        return "", "", snowfall(t)
    shore = trees(t["trees"][season])
    if season == "summer":
        boat = lambda x, y, s: (f'<g transform="translate({x} {y}) scale({s})"><path fill="{t["cabin"]}" d="M-1 -5V-40L-19 -5ZM2 -5V-34L16 -5Z"/>'
                                f'<path fill="#D9482F" d="M-20 -3H20L14 5H-14Z"/></g>')
        return shore, boat(232, 338, .8) + boat(566, 334, .65), ""
    if season == "autumn":
        storks = "".join(f'<path d="M{70 + dx} {96 + abs(dx) * .55}q5 -5 9 0q4 -5 9 0"/>' for dx in (-48, -32, -16, 0, 16, 32, 48))
        return shore + f'<g fill="none" stroke="{t["near"] if t["glass"] != "#FFC766" else t["gull"]}" stroke-width="2" stroke-linecap="round">{storks}</g>', "", ""
    return shore, "", ""


def render(name, season, days):
    t, dark, winter = THEMES[name], name == "dark", season == "winter"
    far, mid = (t["snow_far"], t["snow_mid"]) if winter else (t["far"], t["mid"])
    r = random.Random(7)
    stars = "".join(f'<circle cx="{r.randint(12, 828)}" cy="{r.randint(10, 190)}" r="{r.choice((.8, 1.1, 1.5))}"/>' for _ in range(60)) if dark else ""
    orb = ('<path fill="#FBE7C0" d="M776 66a27 27 0 1 0 14 47a32 32 0 0 1-14-47z"/>' if dark else
           '<circle cx="752" cy="232" r="62" fill="#FFF6DC" opacity=".35"/><circle cx="752" cy="232" r="38" fill="#FFF6DC"/>')
    r = random.Random(3)
    glints = "".join(f"M{r.randint(10, 800)} {r.randint(320, 352)}h{r.randint(10, 34)}" for _ in range(34))
    gull = lambda x, y, s, d: (f'<g transform="translate({x} {y}) scale({s})"><path class="g" style="animation-delay:{d}s" '
                               f'd="M-13 -4Q-6 -9 0 0Q6 -9 13 -4"/></g>')
    body, roofs, slots = city()
    shore, afloat, over = season_layers(season, t)
    roof_snow = f'<path fill="none" stroke="{t["snow"]}" stroke-width="2.4" stroke-linejoin="round" d="{roofs}"/>' if winter else ""
    active = sum(level > 0 for level in days)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Haydar Taha Tunç, iOS developer in İstanbul</title>
<desc id="d">A ferry crosses the Bosphorus in {season}. Lit windows mark the {active} active days of the last {DAYS} on GitHub.</desc>
<style>
text{{font-family:{FONT}}}
.g{{fill:none;stroke:{t['gull']};stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}}
#boat{{transform:translateX(330px)}}#dot{{transform:translateX(109px)}}
@media (prefers-reduced-motion:no-preference){{
#pill{{animation:open 1s .7s both}}
.in{{animation:show .45s 1.25s ease-out both}}
#boat{{animation:sail 44s -13s ease-in-out infinite alternate}}
#dot{{animation:track 44s -13s ease-in-out infinite alternate}}
#bob{{animation:bob 3.6s ease-in-out infinite alternate}}
.g{{animation:flap .9s ease-in-out infinite alternate}}
.w1{{animation:drift 15s linear infinite}}.w2{{animation:drift 10s linear infinite reverse}}.w3{{animation:drift 7s linear infinite}}
.snow1{{animation:fall 26s linear infinite}}.snow2{{animation:fall 17s linear infinite}}
}}
@keyframes open{{0%{{x:340px;y:22px;width:160px;height:42px;rx:21px;animation-timing-function:cubic-bezier(.3,.7,.3,1)}}52%{{x:138px;y:22px;width:564px;height:178px;rx:50px;animation-timing-function:ease-in-out}}76%{{x:153px;y:22px;width:534px;height:167px;rx:45px;animation-timing-function:ease-in-out}}100%{{x:150px;y:22px;width:540px;height:170px;rx:46px}}}}
@keyframes show{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes sail{{from{{transform:translateX(640px)}}to{{transform:translateX(110px)}}}}
@keyframes track{{from{{transform:translateX(262px)}}to{{transform:translateX(0)}}}}
@keyframes bob{{from{{transform:translateY(-1.5px) rotate(-.5deg)}}to{{transform:translateY(2px) rotate(.5deg)}}}}
@keyframes flap{{from{{transform:scaleY(1)}}to{{transform:scaleY(.35)}}}}
@keyframes drift{{from{{transform:translateX(0)}}to{{transform:translateX(120px)}}}}
@keyframes fall{{from{{transform:translateY(0)}}to{{transform:translateY({H}px)}}}}
</style>
<defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="{t['sky'][0]}"/><stop offset=".55" stop-color="{t['sky'][1]}"/><stop offset="1" stop-color="{t['sky'][2]}"/></linearGradient><clipPath id="c"><rect width="{W}" height="{H}" rx="30"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{SEA + 4}" fill="url(#s)"/><g fill="#fff" opacity=".75">{stars}</g>{orb}
<path fill="{far}" d="M0 {SEA}V262Q90 226 190 250T400 262Q520 236 620 256T840 236V{SEA}Z"/>
{bridge(t, dark, winter)}
<path fill="{mid}" d="M0 {SEA}V272Q60 244 130 254T290 280Q340 300 400 {SEA}ZM600 {SEA}Q690 284 840 272V{SEA}Z"/>
{mosque(104, 262, .95, t['near'])}{galata(t['near'])}{shore}
<path fill="{t['near']}" d="{body}"/>{roof_snow}{windows(slots, days, t, dark)}
<rect y="{SEA}" width="{W}" height="{H - SEA}" fill="{t['sea'][0]}"/>
<path stroke="{t['glint']}" stroke-width="1.8" stroke-linecap="round" opacity=".5" d="{glints}"/>
{maidens_tower(t, winter)}{afloat}
<path class="w1" fill="{t['sea'][1]}" d="{wave(362, 5, 120)}"/>
<g id="boat"><g id="bob"><g transform="translate(0 392)">{ferry(t)}</g>{gull(-104, 318, .95, 0)}{gull(-128, 340, .7, -.4)}{gull(112, 326, .8, -.65)}</g></g>
<path class="w2" fill="{t['sea'][2]}" d="{wave(392, 6, 120)}"/>
<path class="w3" fill="{t['sea'][3]}" d="{wave(424, 7, 120)}"/>
{over}
<rect id="pill" x="150" y="22" width="540" height="170" rx="46" fill="#000"/>
<g class="in">
<text x="184" y="80" font-size="42" font-weight="700" letter-spacing="-.6" fill="#fff">Haydar Taha Tunç</text>
<text x="185" y="114" font-size="25" fill="#B4BDCB">iOS developer in İstanbul</text>
<rect x="590" y="46" width="66" height="66" rx="16" fill="#2BA6B5"/><g transform="translate(623 91) scale(.33)">{ferry(THEMES['light'])}</g><path fill="#1C6C8A" d="M590 92q8 -5 16.500 0t16.500 0t16.500 0t16.500 0V96a16 16 0 0 1-16 16H606a16 16 0 0 1-16-16Z"/>
<text x="185" y="164" font-size="19" font-weight="600" fill="#fff">Beşiktaş</text><text x="655" y="164" font-size="19" font-weight="600" fill="#fff" text-anchor="end">Kadıköy</text>
<path stroke="#3A414D" stroke-width="6" stroke-linecap="round" d="M286 158H552"/>
<g id="dot"><circle cx="288" cy="158" r="9" fill="#F2B632"/></g>
</g></g></svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", choices=["winter", "spring", "summer", "autumn"])
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "assets")
    args = parser.parse_args()
    days, season = fetch_days(), args.season or season_now()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in THEMES:
        (args.out / f"hero-{name}.svg").write_text(render(name, season, days), encoding="utf-8")
    print(f"{season}: {sum(d > 0 for d in days)} active days of {len(days)}")


if __name__ == "__main__":
    main()
