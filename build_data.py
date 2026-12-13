"""Downloads football-data.co.uk CSVs (England + Scotland) and writes data.json."""
import json, csv, io, sys, calendar, datetime as dt, urllib.request

B = "https://www.football-data.co.uk/"
LG = "E0 E1 E2 E3 EC SC0 SC1 SC2 SC3".split()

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

def rows(text):
    return csv.DictReader(io.StringIO(text))

today = dt.date.today()
y = today.year if today.month >= 7 else today.year - 1
res, fix = {}, {}

for yr in (y, y - 1, y - 2):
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
                res[(d, h, a)] = [d, lg, h, a, num(r["FTHG"]), num(r["FTAG"]), num(r.get("HC")), num(r.get("AC"))]
            except Exception:
                continue

try:
    for r in rows(get(B + "fixtures.csv")):
        try:
            if r.get("Div") not in LG:
                continue
            d, h, a = day(r["Date"]), clean(r["HomeTeam"]), clean(r["AwayTeam"])
            fix[(d, h, a)] = [d, r["Div"], h, a, (r.get("Time") or "").strip()]
        except Exception:
            continue
except Exception as e:
    print("fixtures failed", e)

if not res:
    sys.exit("No results downloaded; leaving data.json unchanged")

out = {"u": dt.datetime.utcnow().isoformat(), "y": y, "r": sorted(res.values()), "f": sorted(fix.values())}
with open("data.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))
print(len(res), "results,", len(fix), "fixtures")
