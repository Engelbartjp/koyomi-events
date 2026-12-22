#!/usr/bin/env python3
"""Baut scripts/regions.json: Regionalkarten für den Reiter 地図 (nur nötig, wenn sich Grenzen ändern).

    python3 scripts/geo/build_regions.py <Ordner mit den Quelldateien>      (braucht shapely >= 2.1)

Quelldateien:
  hamburg.geojson, duesseldorf.geojson  Stadtteile, © OpenStreetMap-Mitwirkende (ODbL),
                                        aus github.com/codeforgermany/click_that_hood
  mucb.json                             Stadtbezirksteile, Landeshauptstadt München (dl-de/by-2-0),
                                        aus github.com/vvvar/munich-district-colormap
  lk.json                               Kreise, © GeoBasis-DE / BKG 2019 (Daten verändert),
                                        aus github.com/opendatalab-de/simple-geodata-selector
  ne_10m_rivers_*.geojson               Natural Earth (gemeinfrei)
"""
import json, math, pathlib, sys
import shapely
from shapely.geometry import shape, box, LineString
from shapely.ops import unary_union, linemerge
SRC = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(__file__).resolve().parent.parent / "regions.json"
def load(n): return json.loads((SRC / n).read_text(encoding="utf-8"))["features"]
W = 880

HH = {"Hamburg-Mitte": "Hamburg-Altstadt,HafenCity,Neustadt,St. Pauli,St. Georg,Hammerbrook,Borgfelde,Hamm,Horn,Billstedt,Billbrook,Rothenburgsort,Veddel,Wilhelmsburg,Kleiner Grasbrook,Steinwerder,Waltershof,Finkenwerder",
 "Altona": "Altona-Altstadt,Sternschanze,Altona-Nord,Ottensen,Bahrenfeld,Groß Flottbek,Othmarschen,Lurup,Osdorf,Nienstedten,Blankenese,Iserbrook,Sülldorf,Rissen",
 "Eimsbüttel": "Eimsbüttel,Rotherbaum,Harvestehude,Hoheluft-West,Lokstedt,Niendorf,Schnelsen,Eidelstedt,Stellingen",
 "Hamburg-Nord": "Hoheluft-Ost,Eppendorf,Groß Borstel,Alsterdorf,Winterhude,Uhlenhorst,Hohenfelde,Barmbek-Süd,Barmbek-Nord,Dulsberg,Ohlsdorf,Fuhlsbüttel,Langenhorn",
 "Wandsbek": "Eilbek,Wandsbek,Marienthal,Jenfeld,Tonndorf,Farmsen-Berne,Bramfeld,Steilshoop,Wellingsbüttel,Sasel,Poppenbüttel,Hummelsbüttel,Lehmsahl-Mellingstedt,Duvenstedt,Wohldorf-Ohlstedt,Bergstedt,Volksdorf,Rahlstedt",
 "Bergedorf": "Lohbrügge,Bergedorf,Curslack,Altengamme,Neuengamme,Kirchwerder,Ochsenwerder,Reitbrook,Allermöhe,Neuallermöhe,Billwerder,Moorfleet,Tatenberg,Spadenland",
 "Harburg": "Harburg,Neuland,Gut Moor,Wilstorf,Rönneburg,Langenbek,Sinstorf,Marmstorf,Eißendorf,Heimfeld,Hausbruch,Neugraben-Fischbek,Moorburg,Altenwerder,Francop,Neuenfelde,Cranz"}
DD = {"Stadtbezirk 1": "Altstadt,Carlstadt,Stadtmitte,Pempelfort,Derendorf,Golzheim", "Stadtbezirk 2": "Flingern Süd,Flingern Nord,Düsseltal",
 "Stadtbezirk 3": "Friedrichstadt,Unterbilk,Hafen,Hamm,Volmerswerth,Bilk,Oberbilk,Flehe", "Stadtbezirk 4": "Oberkassel,Heerdt,Lörick,Niederkassel",
 "Stadtbezirk 5": "Stockum,Lohausen,Kaiserswerth,Wittlaer,Angermund,Kalkum", "Stadtbezirk 6": "Lichtenbroich,Unterrath,Rath,Mörsenbroich",
 "Stadtbezirk 7": "Gerresheim,Grafenberg,Ludenberg,Hubbelrath,Knittkuhl", "Stadtbezirk 8": "Lierenfeld,Eller,Vennhausen,Unterbach",
 "Stadtbezirk 9": "Wersten,Himmelgeist,Holthausen,Reisholz,Benrath,Urdenbach,Itter,Hassels", "Stadtbezirk 10": "Garath,Hellerhof"}
RM = "Frankfurt am Main,Offenbach am Main,Wiesbaden,Mainz,Darmstadt,Main-Taunus-Kreis,Hochtaunuskreis,Groß-Gerau,Offenbach,Main-Kinzig-Kreis,Wetteraukreis,Rheingau-Taunus-Kreis,Mainz-Bingen,Darmstadt-Dieburg".split(",")

def merge(ls):
    u = unary_union(ls)
    return linemerge(u) if u.geom_type == "MultiLineString" else u
def clean(g): return shapely.make_valid(g).buffer(0)
def polys(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]
def lines(g): return [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length > 0]

def frame(geoms, pad=0.01):
    a, b, c, d = unary_union(list(geoms)).bounds; k = math.cos(math.radians((b + d) / 2))
    px = (c - a) * pad; a -= px; c += px; b -= px * k; d += px * k
    sc = W / ((c - a) * k)
    return dict(W=W, H=round((d - b) * sc), L0=round(a, 5), LA1=round(d, 5), K=round(k, 6), sc=round(sc, 3))
def proj(f, x, y): return ((x - f["L0"]) * f["K"] * f["sc"], (f["LA1"] - y) * f["sc"])
def ring(f, r, close=True):
    pts = [proj(f, *q[:2]) for q in r.coords]
    if close: pts = pts[:-1]
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else "")
def path(f, g): return "".join(ring(f, r) for p in polys(g) if p.area > 2e-6 for r in [p.exterior, *p.interiors])
def lpath(f, g): return "".join(ring(f, l, False) for l in lines(g))

def make(groups, tol):
    names = list(groups); gs = [clean(groups[n]) for n in names]
    simp = shapely.coverage_simplify(gs, tol)
    return dict(zip(names, simp))
def shared(parts, A, B, tol):
    a = unary_union([parts[n] for n in A]); b = unary_union([parts[n] for n in B])
    l = a.boundary.intersection(b.buffer(0.0004))
    l = merge(lines(l)) if lines(l) else l
    return l.simplify(tol)
def finish(f, poly, extra):
    o = dict(f); o["poly"] = {n: path(f, g) for n, g in poly.items()}
    o["lab"] = {n: [round(v, 1) for v in proj(f, *max(polys(g), key=lambda p: p.area).representative_point().coords[0])] for n, g in poly.items()}
    o.update(extra); return o

def city(parts, groups, tol, rivers):
    poly = make({k: unary_union([clean(parts[n]) for n in v]) for k, v in groups.items()}, tol); f = frame(poly.values())
    pl = {n: [*(round(v, 1) for v in proj(f, *clean(parts[n]).representative_point().coords[0])), k] for k, v in groups.items() for n in v}
    return finish(f, poly, {"pl": pl, "riv": rivers(f)})

R = {}
# Hamburg
p = {x["properties"]["name"].replace("Wohlsdorf", "Wohldorf"): shape(x["geometry"]) for x in load("hamburg.geojson")}
g = {k: v.split(",") for k, v in HH.items()}; assert set(sum(g.values(), [])) == set(p), set(sum(g.values(), [])) ^ set(p)
north = "Rissen,Blankenese,Nienstedten,Othmarschen,Ottensen,Altona-Altstadt,St. Pauli,Neustadt,Hamburg-Altstadt,HafenCity,Rothenburgsort,Moorfleet,Spadenland,Ochsenwerder,Kirchwerder".split(",")
south = "Neuenfelde,Cranz,Finkenwerder,Waltershof,Steinwerder,Kleiner Grasbrook,Veddel,Wilhelmsburg,Neuland".split(",")
R["hamburg"] = city(p, g, 0.0009, lambda f: lpath(f, shared(p, north, south, .0004)) + lpath(f, shared(p, ["Wilhelmsburg", "Kleiner Grasbrook"], ["Harburg", "Heimfeld", "Neuland", "Moorburg", "Altenwerder"], .0004)))
f = R["hamburg"]
als = [(9.9965, 53.5577), (10.0015, 53.5583), (10.0085, 53.5618), (10.0125, 53.5665), (10.0135, 53.5712), (10.0105, 53.5755), (10.0045, 53.5782), (9.9995, 53.5795), (9.9985, 53.5760), (10.0005, 53.5715), (9.9990, 53.5660), (9.9965, 53.5615)]
f["lakes"] = "M" + "L".join("%.1f,%.1f" % proj(f, *q) for q in als) + "Z"
x, y = proj(f, 10.006, 53.569); f["pl"]["Außenalster"] = [round(x, 1), round(y, 1), "Hamburg-Nord"]
# Düsseldorf
p = {x["properties"]["name"]: shape(x["geometry"]) for x in load("duesseldorf.geojson")}
g = {k: v.split(",") for k, v in DD.items()}; assert set(sum(g.values(), [])) == set(p), set(sum(g.values(), [])) ^ set(p)
def rhein(f):
    left = g["Stadtbezirk 4"]; right = [n for n in p if n not in left]
    a = shared(p, left, right, .0003)
    whole = unary_union([clean(v) for v in p.values()]).buffer(0.0003).buffer(-0.0003)
    ext = max(polys(whole), key=lambda q: q.area).exterior
    near = unary_union([p[n] for n in "Hafen,Hamm,Volmerswerth,Flehe,Himmelgeist,Itter,Benrath,Urdenbach,Lohausen,Kaiserswerth,Wittlaer,Stockum".split(",")]).buffer(.0008)
    w = ext.intersection(near).intersection(unary_union([box(6.6, 51.255, 6.752, 51.36), box(6.6, 51.10, 6.848, 51.222)]))
    return lpath(f, a) + lpath(f, merge(lines(w)).simplify(.0003) if len(lines(w)) > 1 else w.simplify(.0003))
R["duesseldorf"] = city(p, g, 0.0006, rhein)
# München
bt = load("mucb.json"); groups = {}; geo = {}; alias = {}
for x in bt:
    q = x["properties"]; k = q["stadtbezirk_name"]; key = q["bt_nummer"]
    geo[key] = unary_union([geo[key], shape(x["geometry"])]) if key in geo else shape(x["geometry"])
    groups.setdefault(k, set()).add(key); alias.setdefault(key, q["os_names"])
def isar(f):
    W_ = [k for n in ("Altstadt-Lehel", "Ludwigsvorstadt-Isarvorstadt", "Sendling", "Thalkirchen-Obersendling-Forstenried-Fürstenried-Solln", "Schwabing-Freimann") for k in groups[n]]
    E_ = [k for n in ("Au-Haidhausen", "Untergiesing-Harlaching", "Bogenhausen") for k in groups[n]]
    return lpath(f, shared(geo, W_, E_, .0003))
m = city(geo, {k: sorted(v) for k, v in groups.items()}, 0.0006, isar)
pl = {}
for key, v in m["pl"].items():
    for n in alias[key]: pl.setdefault(n, v)
for k in groups:   # Bezirksnamen zuletzt: "Sendling" meint den ganzen Bezirk
    c = unary_union([clean(geo[q]) for q in groups[k]]); xy = [round(v, 1) for v in proj(m, *c.representative_point().coords[0])]
    pl[k] = [*xy, k]
m["pl"] = pl; R["muenchen"] = m
# Kreise
lk = [(x["properties"], shape(x["geometry"])) for x in load("lk.json")]
riv = [(x["properties"].get("name"), x["properties"].get("name_de"), shape(x["geometry"])) for n in ("ne_10m_rivers_lake_centerlines.geojson", "ne_10m_rivers_europe.geojson") for x in load(n) if x["geometry"]]
def area(sel, tol, names):
    parts = {}
    for pr, gg in lk:
        n = sel(pr)
        if n: parts[n] = unary_union([parts[n], gg]) if n in parts else gg
    poly = make(parts, tol); f = frame(poly.values()); u = unary_union(list(poly.values())).buffer(.02)
    seen = [gg.intersection(u) for a, b, gg in riv if (a in names or b in names) and gg.intersects(u)]
    return finish(f, poly, {"riv": "".join(lpath(f, l) for l in seen)})
def rm(pr):
    n = pr["GEN"]
    if pr["SN_L"] not in ("06", "07") or n not in RM: return None
    return "Kreis Offenbach" if n == "Offenbach" else "Kreis Groß-Gerau" if n == "Groß-Gerau" else n
R["rheinmain"] = area(rm, 0.0025, {"Rhine", "Rhein", "Main"})
def sn(pr):
    if pr["SN_L"] == "14": return ("Landkreis Leipzig" if pr["GEN"] == "Leipzig" and pr["BEZ"].startswith("Land") else pr["GEN"])
    return pr["GEN"] if pr["GEN"] in ("Halle (Saale)", "Saalekreis") else None
R["dresden-leipzig"] = area(sn, 0.004, {"Elbe", "Mulde", "Saale", "Labe"})
OUT.write_text(json.dumps(R, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
for k, v in R.items(): print(k, v["W"], v["H"], len(json.dumps(v)) // 1024, "KB", list(v["poly"]), len(v.get("pl", {})), "riv", len(v["riv"]))
