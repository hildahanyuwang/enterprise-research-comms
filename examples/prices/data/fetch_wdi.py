"""Download the two World Development Indicators this piece uses, and record where
they came from.

Run it again to refresh. The output carries the API call, the indicator's own
definition, the database's last-updated stamp and the date it was read, so a figure
built from it can be traced back without anyone's memory being involved.

    python data/fetch_wdi.py

Note that the consumer price index series is published for economies but not for the
World Bank's regional aggregates, while the inflation rate is published for both. That
is why everything here is at the economy level.

Source: World Bank, World Development Indicators. Licensed CC BY 4.0.
https://datacatalog.worldbank.org/public-licenses
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
API = "https://api.worldbank.org/v2"
INDICATORS = {"FP.CPI.TOTL.ZG": "inflation_rate", "FP.CPI.TOTL": "cpi_index_2010"}
YEARS = "2019:2024"

# The nineteen economy members of the G20. A published grouping, so the selection in
# the figures is not one made here.
G20 = ["ARG", "AUS", "BRA", "CAN", "CHN", "FRA", "DEU", "IND", "IDN", "ITA", "JPN",
       "KOR", "MEX", "RUS", "SAU", "ZAF", "TUR", "GBR", "USA"]


def get(url):
    with urllib.request.urlopen(url, timeout=90) as r:
        return json.loads(r.read().decode("utf-8"))


def series(code):
    rows, page, pages, head = [], 1, 1, {}
    while page <= pages:
        head, body = get(f"{API}/country/all/indicator/{code}?format=json"
                         f"&date={YEARS}&per_page=1000&page={page}&source=2")
        pages = head["pages"]
        rows.extend(body or [])
        page += 1
    return head, rows


def main():
    meta_out, merged = {}, {}
    for code, short in INDICATORS.items():
        info = get(f"{API}/indicator/{code}?format=json")[1][0]
        head, rows = series(code)
        meta_out[code] = {
            "name": info["name"],
            "definition": info["sourceNote"],
            "compiled_by": info["sourceOrganization"],
            "database": info["source"]["value"],
            "database_last_updated": head.get("lastupdated"),
            "api_call": (f"{API}/country/all/indicator/{code}"
                         f"?format=json&date={YEARS}&source=2"),
            "observations": len(rows),
        }
        for r in rows:
            iso3 = r["countryiso3code"]
            if not iso3 or r["value"] is None:
                continue
            key = (iso3, int(r["date"]))
            merged.setdefault(key, {"economy": r["country"]["value"], "iso3": iso3,
                                    "year": int(r["date"])})[short] = r["value"]

    # Aggregates carry no region of their own in the country list, so that list is what
    # separates an economy from a grouping.
    _, countries = get(f"{API}/country?format=json&per_page=400")
    regions = {c["id"]: c["region"]["value"] for c in countries
               if c["region"]["value"] != "Aggregates"}

    df = pd.DataFrame(sorted(merged.values(), key=lambda r: (r["iso3"], r["year"])))
    df = df[df.iso3.isin(regions)].copy()
    df["region"] = [regions.get(c, "") for c in df.iso3]
    df["g20"] = ["yes" if c in G20 else "no" for c in df.iso3]

    # Rebased so the comparison is to the year before the inflation episode rather than
    # to 2010. The source index stays in the same file, so the arithmetic is checkable.
    base = df[df.year == 2021].set_index("iso3")["cpi_index_2010"].to_dict()
    levels = []
    for row in df.itertuples():
        b = base.get(row.iso3)
        v = getattr(row, "cpi_index_2010", None)
        levels.append(round(v / b * 100, 2)
                      if b and pd.notna(v) and pd.notna(b) else None)
    df["price_level_2021_100"] = levels
    long_path = HERE / "wdi_prices_long.csv"
    df.to_csv(long_path, index=False, encoding="utf-8")

    rate = df.pivot(index="iso3", columns="year", values="inflation_rate").round(2)
    rate.columns = [str(c) for c in rate.columns]
    level = df[df.year == 2024].set_index("iso3")["price_level_2021_100"]
    names = df.drop_duplicates("iso3").set_index("iso3")["economy"]
    wide = pd.DataFrame({
        "economy": names,
        "region": pd.Series({c: regions.get(c, "") for c in names.index}),
        "inflation_2021": rate.get("2021"),
        "inflation_2022": rate.get("2022"),
        "inflation_2023": rate.get("2023"),
        "inflation_2024": rate.get("2024"),
        "price_level_2024_2021_100": level,
    })
    wide["cumulative_price_rise_pct"] = (
        wide["price_level_2024_2021_100"] - 100).round(2)
    wide["g20"] = ["yes" if c in G20 else "no" for c in wide.index]
    wide.index.name = "iso3"
    wide = wide.reset_index()
    wide_path = HERE / "wdi_prices_wide.csv"
    wide.to_csv(wide_path, index=False, encoding="utf-8")

    complete = wide.dropna(subset=["inflation_2022", "inflation_2024",
                                   "cumulative_price_rise_pct"])
    prov = {
        "source": "World Bank, World Development Indicators",
        "licence": "CC BY 4.0",
        "licence_url": "https://datacatalog.worldbank.org/public-licenses",
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "years": YEARS,
        "economies_with_any_data": int(len(wide)),
        "economies_complete_2022_and_2024": int(len(complete)),
        "g20_members_used": G20,
        "indicators": meta_out,
        "derived": {
            "price_level_2021_100":
                "cpi_index_2010 for the year, divided by cpi_index_2010 for 2021, "
                "times 100. A rebasing of the published index, not a new estimate.",
            "cumulative_price_rise_pct":
                "price_level_2021_100 in 2024, minus 100.",
        },
        "files": [long_path.name, wide_path.name],
    }
    (HERE / "provenance.json").write_text(
        json.dumps(prov, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(df):,} observations, {len(wide)} economies "
          f"({len(complete)} complete for 2022 and 2024)")
    print(f"WDI last updated {meta_out['FP.CPI.TOTL.ZG']['database_last_updated']}")
    print(f"-> {long_path.name}, {wide_path.name}, provenance.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
