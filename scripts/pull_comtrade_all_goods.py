"""
Pull UN Comtrade data for the three cases, ALL goods, no products picked in advance.

Run from the repo folder:

    python scripts/pull_comtrade_all_goods.py iran
    python scripts/pull_comtrade_all_goods.py japan
    python scripts/pull_comtrade_all_goods.py china
    python scripts/pull_comtrade_all_goods.py general
    python scripts/pull_comtrade_all_goods.py all          # everything above, in that order

Default (free access, a few hours because of the hourly limit): everything the hit supplier sold to
the UAE, the UAE's totals for every product, the UAE's totals by partner, and China's own monthly
records of everything it shipped to the UAE.
Add --full (or set a key, see below) to also pull: the UAE's monthly totals for every product
(Iran case), Japan's own monthly records 2010-12 at 6 digits, and the "every partner x every
product" blocks. Those are large and take many hours on the free access, minutes with a key.

Where the data come from: UN Comtrade (https://comtradeapi.un.org), the UN Statistics Division's
database of what national customs offices report. Nothing is estimated or filled in.

Free access returns at most 500 rows per request. When a request hits 500 rows, the script splits
it into smaller requests (by lists of product codes, halving again if needed) until every piece is
below 500. After each block it compares the sum of the rows it got with Comtrade's own total for
the same request and writes that check to pull_log.csv, so you can see that nothing is missing.

Optional: with a free Comtrade account you can get an API key (comtradedeveloper.un.org). Put it in
an environment variable called COMTRADE_KEY and the script uses the keyed endpoint, which allows
100,000 rows per request, so --full becomes quick. The script never prints or saves the key.

Output: data/comtrade_all_goods/<case>/*.csv and data/comtrade_all_goods/pull_log.csv

Known problem in the source: the UAE's monthly record for October 2017 is about double a normal
month ($43.7bn against $20-25bn), and 2017's months add up to $295.5bn against an annual $257.7bn.
2018 and 2019 add up exactly. Leave October 2017 out of averages. The "general" block writes
the month-by-month comparison to general/uae_monthly_vs_annual_totals.csv.
"""
import csv, os, sys, time
import requests

BASE = "https://comtradeapi.un.org"
_keyfile = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "comtrade_key.txt")
KEY = os.environ.get("COMTRADE_KEY", "").strip() or (open(_keyfile).read().strip() if os.path.exists(_keyfile) else "")
CAP = 100000 if KEY else 500
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "comtrade_all_goods")
UAE, IRAN, JAPAN, CHINA = 784, 364, 392, 156

COLS = ["freqCode", "period", "reporterCode", "reporterISO", "flowCode", "partnerCode", "partnerISO",
        "partner2Code", "classificationCode", "cmdCode", "aggrLevel", "isLeaf", "customsCode", "motCode",
        "primaryValue", "cifvalue", "fobvalue", "netWgt", "isNetWgtEstimated", "qty", "qtyUnitAbbr",
        "isQtyEstimated", "isReported", "isAggregate"]

_ref_cache = {}
_iso = {}


# ---------------------------------------------------------------- API calls

def call(freq, params):
    """One request. Waits on rate limits and on the hourly quota. Returns (rows, count)."""
    q = "&".join(f"{k}={v}" for k, v in params.items() if v is not None)
    if KEY:
        url = f"{BASE}/data/v1/get/C/{freq}/HS?{q}"
        headers = {"Ocp-Apim-Subscription-Key": KEY}
    else:
        url = f"{BASE}/public/v1/preview/C/{freq}/HS?{q}"
        headers = {}
    for attempt in range(12):
        try:
            r = requests.get(url, headers=headers, timeout=180)
        except requests.RequestException as e:
            print("   network error, retrying:", e)
            time.sleep(10)
            continue
        if r.status_code == 429:                      # too many at once
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 403 and "quota" in r.text.lower():
            print("   hourly quota used up, waiting 10 minutes:", r.text[:100])
            time.sleep(600)
            continue
        r.raise_for_status()
        j = r.json()
        if j.get("error"):
            raise RuntimeError(f"{j['error']} for {q}")
        time.sleep(1.5 if not KEY else 1.0)
        rows = j.get("data") or []
        return rows, j.get("count", len(rows))
    raise RuntimeError(f"gave up after 12 tries: {q}")


def reference(clf):
    """Official list of HS codes for one HS version (H3 = HS2007, H4 = HS2012, H5 = HS2017, H6 = HS2022)."""
    if clf not in _ref_cache:
        j = requests.get(f"{BASE}/files/v1/app/reference/{clf}.json", timeout=120).json()
        _ref_cache[clf] = [str(x["id"]) for x in (j.get("results") or j)]
    return _ref_cache[clf]


def iso_names():
    if not _iso:
        for f in ("partnerAreas", "Reporters"):
            j = requests.get(f"{BASE}/files/v1/app/reference/{f}.json", timeout=120).json()
            for x in (j.get("results") or j):
                code = x.get("id") if "id" in x else x.get("reporterCode")
                iso = x.get("PartnerCodeIsoAlpha3") or x.get("reporterCodeIsoAlpha3") or x.get("text")
                if code is not None:
                    _iso[int(code)] = iso
    return _iso


def codes_for(clf, digits):
    return [c for c in reference(clf) if c.isdigit() and len(c) == digits]


# ---------------------------------------------------------------- splitting below the cap

def pull_codes(freq, params, codes):
    """Pull an explicit list of product codes, halving the list whenever a request hits the cap."""
    rows, count = call(freq, {**params, "cmdCode": ",".join(codes)})
    if count < CAP:
        return rows
    if len(codes) == 1:
        print("   WARNING: one product alone hits the cap, some partners may be missing:", codes[0], params)
        return rows
    mid = len(codes) // 2
    return pull_codes(freq, params, codes[:mid]) + pull_codes(freq, params, codes[mid:])


def pull_all_products(freq, params, digits):
    """Every product at 4 or 6 digits for one request, split as needed to stay under the cap."""
    agg = f"AG{digits}"
    rows, count = call(freq, {**params, "cmdCode": agg})
    if count < CAP:
        return rows
    clf = rows[0]["classificationCode"] if rows else "H5"
    codes = codes_for(clf, digits)
    if params.get("partnerCode") is not None:
        chunk = 450 if not KEY else 800
    else:
        chunk = 15 if not KEY else 400
    out = []
    for i in range(0, len(codes), chunk):
        out += pull_codes(freq, params, codes[i:i + chunk])
    return out


def value_sum(rows, params):
    """Sum of values. When all partners are requested, Comtrade also sends a World row (partner 0)
    that already equals the sum of the others, so it is left out to avoid counting twice."""
    if params.get("partnerCode") is None:
        rows = [r for r in rows if r.get("partnerCode") != 0]
    return sum(r.get("primaryValue") or 0 for r in rows)


def total_for(freq, params):
    """Comtrade's own total (product code TOTAL) for the same request."""
    rows, _ = call(freq, {**params, "cmdCode": "TOTAL"})
    if params.get("partnerCode") is None:
        rows = [r for r in rows if r.get("partnerCode") == 0]
    return sum(r.get("primaryValue") or 0 for r in rows)


# ---------------------------------------------------------------- saving and checking

def months(y0, m0, y1, m1):
    y, m = y0, m0
    while (y, m) <= (y1, m1):
        yield f"{y}{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def block(case, name, freq, periods, params, digits, check_total=True):
    """Pull one block (one reporter/partner/flow setting) for a list of periods and save it."""
    os.makedirs(os.path.join(ROOT, case), exist_ok=True)
    path = os.path.join(ROOT, case, f"{name}.csv")
    if os.path.exists(path):
        print(f"skip {path} (already there, delete it to pull again)")
        return
    names = iso_names()
    tmp = path + ".part"
    n = 0
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        for p in periods:
            print(f"{case}/{name} {p}")
            prm = {**params, "period": p}
            rows = pull_all_products(freq, prm, digits) if digits else call(freq, {**prm, "cmdCode": "TOTAL"})[0]
            for r in rows:
                r["reporterISO"] = names.get(r.get("reporterCode"), r.get("reporterISO"))
                r["partnerISO"] = names.get(r.get("partnerCode"), r.get("partnerISO"))
            w.writerows(rows)
            n += len(rows)
            if check_total and digits:
                got = value_sum(rows, prm)
                tot = total_for(freq, prm)
                log(case, name, p, len(rows), got, tot)
    os.replace(tmp, path)
    print(f"saved {path} ({n} rows)")


def log(case, name, period, nrows, got, tot):
    path = os.path.join(ROOT, "pull_log.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["case", "block", "period", "rows", "sum_of_rows_usd", "comtrade_total_usd", "ratio"])
        w.writerow([case, name, period, nrows, round(got), round(tot), round(got / tot, 4) if tot else ""])


# ---------------------------------------------------------------- the cases

def iran(full):
    m = list(months(2017, 1, 2019, 12))           # the UAE's own monthly records exist Jan 2017-Dec 2019
    block("iran", "uae_imports_from_iran_all_hs6_monthly_2017_2019", "M", m,
          {"reporterCode": UAE, "partnerCode": IRAN, "flowCode": "M"}, 6)
    block("iran", "uae_imports_by_partner_total_monthly_2017_2019", "M", m,
          {"reporterCode": UAE, "flowCode": "M"}, None)
    block("iran", "uae_imports_from_world_all_hs6_annual_2016_2019", "A", ["2016", "2017", "2018", "2019"],
          {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M"}, 6)
    if full or KEY:
        block("iran", "uae_imports_from_world_all_hs6_monthly_2017_2019", "M", m,
              {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M"}, 6)
    if full:
        block("iran", "uae_imports_all_partners_all_hs6_monthly_2017_2019", "M", m,
              {"reporterCode": UAE, "flowCode": "M"}, 6)


def japan(full):
    m11 = list(months(2011, 1, 2011, 9))           # the UAE's own monthly records exist Jan-Sep 2011 (4 digits)
    block("japan", "uae_imports_from_japan_all_hs4_monthly_2011", "M", m11,
          {"reporterCode": UAE, "partnerCode": JAPAN, "flowCode": "M"}, 4)
    block("japan", "uae_imports_by_partner_total_monthly_2011", "M", m11,
          {"reporterCode": UAE, "flowCode": "M"}, None)
    block("japan", "uae_imports_from_world_all_hs4_monthly_2011", "M", m11,
          {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M"}, 4)
    block("japan", "uae_imports_from_world_all_hs4_annual_2010_2011", "A", ["2010", "2011"],
          {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M"}, 4)
    block("japan", "uae_imports_from_japan_all_hs4_annual_2010_2011", "A", ["2010", "2011"],
          {"reporterCode": UAE, "partnerCode": JAPAN, "flowCode": "M"}, 4)
    # Japan's own records of what it shipped to the UAE (supplier side, 6 digits, longer window)
    if full or KEY:
        block("japan", "japan_reported_exports_to_uae_all_hs6_monthly_2010_2012", "M", list(months(2010, 1, 2012, 12)),
              {"reporterCode": JAPAN, "partnerCode": UAE, "flowCode": "X"}, 6)
    if full:
        block("japan", "uae_imports_all_partners_all_hs4_monthly_2011", "M", m11,
              {"reporterCode": UAE, "flowCode": "M"}, 4)


def china(full):
    y = ["2019", "2020", "2021"]                   # the UAE has no monthly records for 2020, only annual
    block("china", "uae_imports_from_china_all_hs6_annual_2019_2021", "A", y,
          {"reporterCode": UAE, "partnerCode": CHINA, "flowCode": "M"}, 6)
    block("china", "uae_imports_from_world_all_hs6_annual_2019_2021", "A", y,
          {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M"}, 6)
    block("china", "uae_imports_by_partner_total_annual_2019_2021", "A", y,
          {"reporterCode": UAE, "flowCode": "M"}, None)
    # China's own records of what it shipped to the UAE, monthly (supplier side)
    block("china", "china_reported_exports_to_uae_all_hs6_monthly_2019_2021", "M", list(months(2019, 1, 2021, 6)),
          {"reporterCode": CHINA, "partnerCode": UAE, "flowCode": "X"}, 6)
    if full:
        block("china", "uae_imports_all_partners_all_hs6_annual_2019_2021", "A", y,
              {"reporterCode": UAE, "flowCode": "M"}, 6)


def general(full):
    years = [str(y) for y in range(1999, 2024)]
    block("general", "uae_imports_by_partner_total_annual_1999_2023", "A", years,
          {"reporterCode": UAE, "flowCode": "M"}, None)
    block("general", "uae_imports_from_world_all_hs4_annual_1999_2023", "A", years,
          {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M"}, 4)
    # which countries report annual and monthly data, and for which periods
    os.makedirs(os.path.join(ROOT, "general"), exist_ok=True)
    path = os.path.join(ROOT, "general", "comtrade_data_availability_all_reporters.csv")
    if not os.path.exists(path):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["freq", "reporterCode", "reporterISO", "period", "classificationCode", "totalRecords",
                        "firstReleased", "lastReleased"])
            for freq in ("A", "M"):
                j = requests.get(f"{BASE}/public/v1/getDA/C/{freq}/HS", timeout=300).json()
                for d in j.get("data", []):
                    w.writerow([freq, d["reporterCode"], d.get("reporterISO"), d["period"], d["classificationCode"],
                                d.get("totalRecords"), d.get("firstReleased"), d.get("lastReleased")])
        print("saved", path)
    # do the UAE's monthly records add up to its annual records? (Oct 2017 does not: about double)
    path = os.path.join(ROOT, "general", "uae_monthly_vs_annual_totals.csv")
    if not os.path.exists(path):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["year", "month", "uae_monthly_total_usd", "uae_annual_total_usd"])
            for y in (2010, 2011, 2017, 2018, 2019):
                ann = total_for("A", {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M", "period": str(y)})
                for p in months(y, 1, y, 12):
                    rows, _ = call("M", {"reporterCode": UAE, "partnerCode": 0, "flowCode": "M", "period": p,
                                         "cmdCode": "TOTAL"})
                    w.writerow([y, p, round(sum(r.get("primaryValue") or 0 for r in rows)), round(ann)])
        print("saved", path)
    if full:
        for y in years:
            block("general", f"uae_imports_all_partners_all_hs4_annual_{y}", "A", [y],
                  {"reporterCode": UAE, "flowCode": "M"}, 4)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    full = "--full" in sys.argv
    what = args[0] if args else "help"
    print("Using", "your API key (100k rows per request)" if KEY else "free access (500 rows per request)")
    jobs = {"iran": iran, "japan": japan, "china": china, "general": general}
    if what == "all":
        for k in ("iran", "japan", "china", "general"):
            jobs[k](full)
    elif what in jobs:
        jobs[what](full)
    else:
        print(__doc__)
