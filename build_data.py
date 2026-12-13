"""Downloads football-data.co.uk CSVs (England + Scotland) and writes data.json."""
import json, csv, io, sys, calendar, datetime as dt, urllib.request

B = "https://www.football-data.co.uk/"
LG = "E0 E1 E2 E3 EC SC0 SC1 SC2 SC3 D1 D2 SP1 SP2 I1 I2 F1 F2 N1 B1 P1 T1 G1".split()
ST = ["HS", "AS", "HST", "AST", "HY", "AY", "HR", "AR"]
OD = [["B365H", "AvgH", "MaxH", "PSH"], ["B365D", "AvgD", "MaxD", "PSD"], ["B365A", "AvgA", "MaxA", "PSA"],
      ["B365>2.5", "Avg>2.5", "Max>2.5", "P>2.5"], ["B365<2.5", "Avg<2.5", "Max<2.5", "P<2.5"]]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "statlab-build"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")

def day(s):
    p = s.split("/")
    y = int(p[2]); y += 2000 if y < 100 else 0
    return calendar.timegm((y, int(p[1]), int(p[0]), 0, 0, 0)) * 1000

def clean(s):
    return "".join(c for c in s.strip() if c not in "<>&\"'")

def num(x):
    try: return int(float(x))
    except (TypeError, ValueError): return None

def price(x):
    try:
        v = float(x)
        return v if v > 1 else None
    except (TypeError, ValueError):
        return None

def odds(r):
    o = []
    for names in OD:
        v = None
        for n in names:
            v = price(r.get(n))
            if v: break
        o.append(v)
    return o if any(o) else None

def rows(text):
    return csv.DictReader(io.StringIO(text))

today = dt.date.today()
y = today.year if today.month >= 7 else today.year - 1
recent = (dt.datetime.utcnow() - dt.timedelta(days=45)).timestamp() * 1000
res, fix = {}, {}

for yr in (y, y - 1):
    code = "%02d%02d" % (yr % 100, (yr + 1) % 100)
    for lg in LG:
        try:
            text = get("%smmz4281/%s/%s.csv" % (B, code, lg))
        except Exception as e:
            print("skip", code, lg, e); continue
        for r in rows(text):
            try:
                if r.get("Div") != lg or num(r.get("FTHG")) is None or num(r.get("FTAG")) is None:
                    continue
                d, h, a = day(r["Date"]), clean(r["HomeTeam"]), clean(r["AwayTeam"])
                st = [num(r.get(k)) for k in ST]
                res[(d, h, a)] = [d, lg, h, a, num(r["FTHG"]), num(r["FTAG"]), num(r.get("HC")), num(r.get("AC")),
                                  st if any(v is not None for v in st) else None,
                                  odds(r) if d >= recent else None]
            except Exception:
                continue

try:
    for r in rows(get(B + "fixtures.csv")):
        try:
            if r.get("Div") not in LG:
                continue
            d, h, a = day(r["Date"]), clean(r["HomeTeam"]), clean(r["AwayTeam"])
            fix[(d, h, a)] = [d, r["Div"], h, a, (r.get("Time") or "").strip(), odds(r)]
        except Exception:
            continue
except Exception as e:
    print("fixtures failed", e)

if not res:
    sys.exit("No results downloaded; leaving data.json unchanged")

out = {"u": dt.datetime.utcnow().isoformat(), "y": y, "r": sorted(res.values()), "f": sorted(fix.values())}
with open("data.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))
print(len(res), "results,", len(fix), "fixtures,", sum(1 for v in fix.values() if v[5]), "with odds")
