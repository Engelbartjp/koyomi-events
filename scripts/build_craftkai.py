#!/usr/bin/env python3
"""Baut site/craftkai/index.html: derselbe Kalender im Craftkai-Design (wie calendar.craftkai.com).

Grundlage ist die fertige Seite site/events/index.html, deshalb immer zuerst build_page.py ausführen.
Daten und Karten sind identisch; nur Farben, Schriften, Kopf, Fuß und Startsprache (Deutsch) sind anders.
    python3 scripts/build_craftkai.py [--fonts fonts/]
"""
import argparse, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--fonts", default="fonts/"); a = ap.parse_args()
s = (ROOT / "site/events/index.html").read_text(encoding="utf-8")
def r(x, y, n=1):
    global s
    assert s.count(x) >= 1 and (n is None or s.count(x) == n), (s.count(x), x[:80]); s = s.replace(x, y)
# Farben
i = s.index('<script type="application/json"') if '<script type="application/json"' in s else len(s)
for x, y in {"#2148c0": "#8d4a3a", "#11141c": "#1f1b18", "#8a90a0": "#776f63", "#e2e5ec": "#b7aea2", "#f8f9fc": "#d8d1c5", "#cfe2ee": "#b9cdd0", "#b4d0e2": "#9dbcc2"}.items():
    s = s.replace(x, y)
s = s.replace('H+"\\" fill=\\"#fff\\"/>', 'H+"\\" fill=\\"#f3eee5\\"/>').replace('H+"\\" fill=\\"#d8d1c5\\"/>', 'H+"\\" fill=\\"#e9e2d6\\"/>').replace("Shippori Mincho B1,Yu Mincho,serif", "Fraunces,Craftkai Kanji,Noto Serif JP,Yu Mincho,serif")
head, css, rest = re.match(r"(.*?<style>)(.*?)(</style>.*)", s, re.S).groups()
css = css.replace("stroke:#fff", "stroke:var(--paper)").replace("background:#fff", "background:var(--card)")
LAT = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
EXT = "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+1E00-1E9F,U+1EF2-1EFF,U+20A0-20AB,U+20AD-20C0"
ff = lambda fam, w, f, u: f'@font-face{{font-family:"{fam}";font-weight:{w};font-display:swap;src:url({a.fonts}{f}) format("woff2")' + (f";unicode-range:{u}" if u else "") + "}\n"
fonts = "".join(ff("Fraunces", "100 900", f"fraunces-{n}-wght-normal.woff2", u) + "".join(ff("Inter Tight", w, f"inter-tight-{n}-{w}-normal.woff2", u) for w in (400, 500, 600)) for n, u in (("latin", LAT), ("latin-ext", EXT)))
fonts += ff("Craftkai Kanji", "400 600", "noto-serif-jp-logo.woff2", "")
theme = """
/* ===== Craftkai ===== */
:root{--paper:#dfd9cf;--card:#f3eee5;--ink:#1f1b18;--ink-2:#5b5952;--ink-3:#69635a;--line:#b7aea2;--wash:#ebe5da;--shu:#8d4a3a;--shu-soft:#eadbd1;--gold:#a96f45;--night:#2a2723;
 --mincho:"Fraunces","Noto Serif JP","Hiragino Mincho ProN","Yu Mincho","Times New Roman",serif;--sans:"Inter Tight","Noto Sans JP","Hiragino Sans","Yu Gothic",system-ui,sans-serif}
body{font-size:16px}
.wrap{max-width:1180px;padding:0 18px}
.site{border-bottom:1px solid var(--line)}
.top{display:flex;align-items:center;justify-content:space-between;gap:14px 28px;padding-top:18px;padding-bottom:16px;flex-wrap:wrap}
.logo{color:var(--ink);text-decoration:none;line-height:1;display:block}
.logo small{display:block;font-size:10px;letter-spacing:.26em;text-transform:uppercase;color:var(--ink-2);margin-bottom:6px}
.logo b{font:500 34px/1 var(--mincho);letter-spacing:-.025em}.logo i{font:400 25px/1 "Craftkai Kanji",var(--mincho);color:var(--gold);margin-left:8px}
.sitenav{display:flex;gap:6px 26px;flex-wrap:wrap}
.sitenav a{color:var(--ink);text-decoration:none;font-size:12px;letter-spacing:.24em;text-transform:uppercase;padding:6px 0}
.sitenav a:hover,.sitenav a.on{color:var(--shu)}
body.l-ja .sitenav a,body.l-ja .logo small,body.l-ja .legalbar a{letter-spacing:.06em}
.lang{border-radius:0;flex:none}.lang button{padding:7px 13px;font:500 13px var(--sans)}.lang button[aria-pressed="true"]{color:var(--card)}
.intro{padding-top:30px;padding-bottom:22px}
.intro .eye{margin:0 0 8px;font-size:11px;font-weight:600;letter-spacing:.24em;text-transform:uppercase;color:var(--shu)}
.intro h1{margin:0;font:400 clamp(32px,5vw,48px)/1.15 var(--mincho);letter-spacing:-.02em}
.intro h1 i{font:400 1em "Craftkai Kanji",var(--mincho);color:var(--gold);margin-right:.2em}
.intro p.tl{margin:8px 0 0;color:var(--ink-2)}
.calsw{display:flex;gap:0;margin-top:18px;width:max-content;max-width:100%;border:1px solid var(--line)}
.calsw a{padding:8px 18px;text-decoration:none;font-size:14px;color:var(--ink-2)}.calsw a.on{background:var(--shu);color:#fff}.calsw a:not(.on):hover{color:var(--shu)}
.sekki{border-radius:0;background:var(--card)}
.sekki .big,.tabs button .k{font-family:"Craftkai Kanji","Noto Serif JP","Hiragino Mincho ProN",serif;font-weight:400}
.weekhead h2,.card h3,.mini h3,.row .t,.mphead h3,.mrt b,.running .pill b,.also h4,.blockhead,.mback .mbt{font-weight:400;letter-spacing:-.01em}
.weekhead h2{font-size:26px}.row .t,.mrt b{font-weight:500}
.card h3 .de,.card h3 .en,.mini h3 .de,.mini h3 .en,.row .t .de,.row .t .en,.running b .de,.running b .en{font-family:inherit;font-size:inherit;font-weight:inherit;color:inherit;margin-top:0}
.card h3{font-size:21px}
.chip,.mreg,.crumb,.mpall,.card,.mini,.emaki-wrap,.running .pill,.nav button,.mapr{border-radius:2px}
.chip,.mreg{color:var(--ink)}.mreg{font-weight:500}
.card.first{box-shadow:none;border-color:var(--shu)}
.hanko text{font-family:"Craftkai Kanji",serif}
.cell{background:var(--card)}.cell.out{background:transparent}
.dot .star,.lgs{color:var(--gold);fill:var(--gold)}
.dot .m{stroke:var(--card)}.mapde .land{fill:var(--card);stroke:#8f8678}.mapbe .bzbase{fill:var(--card)}
.mrc{white-space:normal;text-align:right}
main footer{color:var(--ink-2)}
.legalbar{background:var(--night);color:#f3eee5}
.legalbar .wrap{display:flex;align-items:center;justify-content:space-between;gap:14px 28px;flex-wrap:wrap;padding-top:24px;padding-bottom:24px}
.legalbar b{font:400 17px var(--mincho)}.legalbar nav{display:flex;flex-wrap:wrap;gap:6px 24px}
.legalbar nav a{color:#d8cfc0;text-decoration:none;font-size:12px;letter-spacing:.16em;text-transform:uppercase;padding:5px 0}.legalbar nav a:hover{color:#fff;text-decoration:underline}
.legalbar span{font-size:12px;color:#b7aea2}
a:focus-visible,button:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
@media(max-width:820px){.sitenav{order:3;width:100%;gap:4px 18px}.sitenav a{letter-spacing:.14em}.logo b{font-size:29px}.logo small{letter-spacing:.1em;font-size:9px}.top{gap:10px 12px}.lang button{padding:7px 10px}.intro{padding-top:22px;padding-bottom:18px}}
"""
s = head + fonts + css + theme + rest
s = re.sub(r"<title>.*?</title>", "<title>暦 Koyomi: Japan-Kalender für Deutschland · Craftkai</title>", s, count=1, flags=re.S)
s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Japan in Deutschland: Ausstellungen, Feste, Märkte, Messen und Konzerte, Schwerpunkt Berlin, jeden Montag aktualisiert. Ein Kalender von Craftkai.">', s, count=1)
s = s.replace('<link rel="stylesheet" href="/fonts.css">\n', "").replace('<link rel="stylesheet" href="/fonts-mincho.css">\n', "").replace('<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n', "")
r('<html lang="ja"', '<html lang="de"')
b = lambda de, en, ja: f'<span class="ja">{ja}</span><span class="de">{de}</span><span class="en">{en}</span>'
C = "https://craftkai.com"
nav = "".join(f'<a href="{C}{u}">{b(*t)}</a>' for u, t in (("/", ("Start", "Home", "ホーム")), ("/articles", ("Artikel", "Articles", "記事")), ("/workshops", ("Workshops", "Workshops", "ワークショップ")), ("/products", ("Produkte", "Products", "商品")), ("/services", ("Dienste", "Services", "サービス"))))
nav += f'<a class="on" href="#week" aria-current="page">{b("Kalender", "Calendar", "カレンダー")}</a>'
header = f'''<body class="l-de">
<header class="site"><div class="wrap top">
  <a class="logo" href="{C}/"><small>{b("Gemeinschaft der Handwerker", "Community for Craftsmen", "職人のコミュニティ")}</small><b>Craftkai</b><i>会</i></a>
  <nav class="sitenav">{nav}</nav>
  <div class="lang" role="group" aria-label="Sprache"><button data-lang="de" aria-pressed="true">DE</button><button data-lang="en" aria-pressed="false">EN</button><button data-lang="ja" aria-pressed="false">日本語</button></div>
</div></header>
<div class="wrap intro"><p class="eye">{b("Kalender", "Calendar", "カレンダー")}</p><h1><i>暦</i> Koyomi</h1>
<p class="tl">{b("Japan in Deutschland erleben: von der großen Messe bis zum kleinen Markt, Schwerpunkt Berlin.", "Experience Japan in Germany: from big trade fairs to small markets, with a focus on Berlin.", "ドイツで日本を体験する。大きな見本市から小さな市まで、ベルリンを中心に。")}</p>
<nav class="calsw"><a class="on" href="#week" aria-current="page">{b("In Deutschland", "In Germany", "ドイツ")}</a><a href="https://calendar.craftkai.com/">{b("In Japan", "In Japan", "日本")}</a></nav></div>
<main class="wrap">
  <div class="sekki"'''
s = re.sub(r'<body class="l-ja">\s*<div class="wrap">.*?<div class="sekki"', lambda m: header, s, count=1, flags=re.S)
s = re.sub(r'\s*<p class="legal">.*?</p>|\s*<p>©.*?</p>', "", s, flags=re.S)
m = re.search(r"</footer>\s*</div>", s); assert m
legal = f'''</footer>
</main>
<div class="legalbar"><div class="wrap"><b>Craftkai.com</b><nav><a href="{C}/impressum">{b("Impressum", "Imprint", "運営者情報")}</a><a href="{C}/datenschutz">{b("Datenschutz", "Privacy", "プライバシーポリシー")}</a></nav><span>© 2026 Craftkai</span></div></div>'''
s = s[:m.start()] + legal + s[m.end():]
r('try{var sl=localStorage.getItem("koyomi-lang2");if(sl)state.lang=sl;}catch(e){}', 'state.lang="de";try{var sl=new URLSearchParams(location.search).get("lang")||localStorage.getItem("kk-lang");if(/^(de|en|ja)$/.test(sl))state.lang=sl;}catch(e){}')
s = s.replace('"koyomi-lang2"', '"kk-lang"')
out = ROOT / "site/craftkai/index.html"; out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding="utf-8"); print("wrote", out, len(s) // 1024, "KB")
