"""
Pull the case data for the three events straight from UN Comtrade (public API, no key).

    python scripts/pull_comtrade_cases.py iran      # Iran 2018 sanctions
    python scripts/pull_comtrade_cases.py japan     # Japan 2011 earthquake
    python scripts/pull_comtrade_cases.py china     # China Feb 2020 lockdown
    python scripts/pull_comtrade_cases.py check     # which countries report, which years

Everything comes from one source: UN Comtrade (https://comtradeapi.un.org), the UN Statistics
Division's database of what national customs offices report. Nothing is estimated or filled in.

Which side of each flow we use, and why:
  * UAE imports as reported by the UAE (the importer) whenever the UAE published them at the detail
    we need. The UAE published monthly imports by partner and 6-digit product only for Jan-Jun 2010,
    Jan-Sep 2011 and Jan 2017-Dec 2019 (Comtrade data-availability endpoint, checked Dec 2026).
  * Exports to the UAE as reported by the supplier (the exporter, "mirror" data) where the UAE did
    not publish: all of 2020 for the China case, and 6-digit detail for 2010-2012 (the UAE's 2010
    annual file stops at 4 digits).
  * World exports by every reporter, to build the candidate pool of possible substitutes.

The public endpoint returns at most 500 rows per call and is rate limited, so calls are small
and spaced out. Codes are as reported (HS2007 for 2010-11, HS2012/HS2017 for 2015-2019).
Output: CSV files in data/cases/raw/.
"""
import csv, json, os, sys, time
import requests

BASE = "https://comtradeapi.un.org/public/v1"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cases", "raw")
UAE, IRAN, JAPAN, CHINA = 784, 364, 392, 156

# Products chosen by the rule in the data dossier: the hit supplier's share of UAE imports of the
# product is at least 20% in the pre-shock year, fuels (HS 27) and gold/jewellery (HS 71) left out,
# then the top 10 by the supplier's value.
IRAN_PRODUCTS = ["720711", "790112", "780110", "070999", "130212",
                 "080251", "720837", "080711", "720719", "252010"]   # pre-shock year 2017, UAE-reported
JAPAN_PRODUCTS = ["8703", "8708", "8704", "4011", "8429",
                  "7304", "8525", "8702", "7305", "8410"]    # pre-shock year 2010, UAE-reported, 4-digit
CHINA_PRODUCTS = ["851712", "847130", "851762", "851830", "851770",
                  "847150", "950450", "854140", "848180", "730419"]  # pre-shock year 2019, UAE-reported


def get(path, tries=6):
    """One API call with retries on the rate limit. Returns the list of rows."""
    for i in range(tries):
        r = requests.get(f"{BASE}/{path}", timeout=120)
        if r.status_code == 429:          # too many calls at once: wait a little
            time.sleep(5 * (i + 1))
            continue
        if r.status_code == 403:          # hourly call quota used up: wait for it to refill
            print("  quota used up:", r.text[:120], "- waiting 10 minutes")
            time.sleep(600)
            continue
        r.raise_for_status()
        j = r.json()
        rows = j.get("data") or []
        if j.get("count", 0) >= 500:
            print(f"  WARNING: 500-row cap hit, split the call: {path}")
        time.sleep(2)
        return rows
    raise RuntimeError(f"failed after {tries} tries: {path}")


def months(y0, m0, y1, m1):
    y, m = y0, m0
    while (y, m) <= (y1, m1):
        yield f"{y}{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def save(name, rows, cols):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c) for c in cols])
    print(f"saved {path} ({len(rows)} rows)")


COLS = ["period", "reporterCode", "partnerCode", "flowCode", "cmdCode", "classificationCode",
        "primaryValue", "netWgt", "qty", "qtyUnitAbbr", "isReported"]


def uae_monthly_all_partners(products, periods):
    """UAE-reported monthly imports of the given products from every partner (partner 0 = world)."""
    rows = []
    for p in periods:
        print("UAE imports", p)
        rows += get(f"preview/C/M/HS?reporterCode={UAE}&period={p}&flowCode=M&cmdCode={','.join(products)}")
    return rows


def reporter_monthly_to_uae(reporter, products, periods):
    """Exports to the UAE as reported by one supplier (mirror data), monthly."""
    rows = []
    for p in periods:
        print("exports to UAE", reporter, p)
        rows += get(f"preview/C/M/HS?reporterCode={reporter}&period={p}&partnerCode={UAE}&flowCode=X"
                    f"&cmdCode={','.join(products)}")
    return rows


def uae_annual_all_partners(products, years):
    """UAE-reported annual imports of the given products from every partner."""
    rows = []
    for y in years:
        print("UAE annual imports", y)
        rows += get(f"preview/C/A/HS?reporterCode={UAE}&period={y}&flowCode=M&cmdCode={','.join(products)}")
    return rows


def world_exports(products, years):
    """Every reporter's exports of each product to the world, for the candidate pool."""
    rows = []
    for c in products:
        for y in years:
            print("world exports", c, y)
            rows += get(f"preview/C/A/HS?period={y}&partnerCode=0&flowCode=X&cmdCode={c}")
    return rows


def check():
    """Which years and months each key country reports (data-availability endpoint)."""
    out = {}
    for name, code in {"UAE": UAE, "Iran": IRAN, "Japan": JAPAN, "China": CHINA, "Korea": 410}.items():
        for freq in ("A", "M"):
            j = requests.get(f"{BASE}/getDA/C/{freq}/HS?reporterCode={code}", timeout=60).json()
            out[f"{name}_{freq}"] = sorted(d["period"] for d in j.get("data", []))
            time.sleep(1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    case = sys.argv[1] if len(sys.argv) > 1 else "check"
    if case == "check":
        check()
    elif case == "iran":
        save("iran_uae_monthly_2017_2019.csv",
             uae_monthly_all_partners(IRAN_PRODUCTS, months(2017, 1, 2019, 12)), COLS)
        save("iran_world_exports_2015_2017.csv", world_exports(IRAN_PRODUCTS, [2015, 2016, 2017]), COLS)
    elif case == "japan":
        save("japan_uae_monthly_2010_2011.csv",
             uae_monthly_all_partners(JAPAN_PRODUCTS, list(months(2010, 1, 2010, 6)) + list(months(2011, 1, 2011, 9))), COLS)
        save("japan_reported_exports_to_uae_2010_2012.csv",
             reporter_monthly_to_uae(JAPAN, JAPAN_PRODUCTS, months(2010, 1, 2012, 12)), COLS)
        save("japan_world_exports_2008_2010.csv", world_exports(JAPAN_PRODUCTS, [2008, 2009, 2010]), COLS)
    elif case == "china":
        save("china_reported_exports_to_uae_2019_2021.csv",
             reporter_monthly_to_uae(CHINA, CHINA_PRODUCTS, months(2019, 1, 2021, 6)), COLS)
        # who replaced China: the UAE has no monthly records for 2020, so use its annual records
        save("china_uae_annual_all_partners_2019_2020.csv",
             uae_annual_all_partners(CHINA_PRODUCTS, [2019, 2020]), COLS)
        save("china_world_exports_2017_2019.csv", world_exports(CHINA_PRODUCTS, [2017, 2018, 2019]), COLS)
    else:
        print(__doc__)
