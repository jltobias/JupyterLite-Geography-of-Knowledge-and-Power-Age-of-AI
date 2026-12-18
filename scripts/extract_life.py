"""Rebuild content/life.csv from Gapminder life expectancy at birth v14.

Free data from Gapminder.org (http://gapm.io/dlex), CC BY 4.0
https://creativecommons.org/licenses/by/4.0/. See REFERENCES.md [G03].
Select 12 countries and 13 years through 2019, preserving the source precision.
Use --check to compare without overwriting the tracked file.
"""

import argparse
import csv
import hashlib
import io
from pathlib import Path
from urllib.request import urlopen

SOURCE = (
    "https://raw.githubusercontent.com/open-numbers/ddf--gapminder--fasttrack/"
    "5c30726978acdf2224f9ff9592b1aabbddaf60bc/countries_etc_datapoints/"
    "ddf--datapoints--lex--by--country--time.csv"
)
BLOB_SHA1 = "9597767b4f00399fbdd49deeec7ddfc5f2169bbd"
OUTPUT = Path(__file__).resolve().parents[1] / "content" / "life.csv"
COUNTRIES = ("aus", "bra", "egy", "ind", "jpn", "mex", "moz", "nga", "swe", "tgo", "usa", "zaf")
YEARS = (1800, 1850, 1900, 1920, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2019)


def extract(raw):
    header = f"blob {len(raw)}\0".encode("ascii")
    if hashlib.sha1(header + raw).hexdigest() != BLOB_SHA1:
        raise ValueError("Downloaded CSV does not match the pinned Gapminder Git blob")

    expected = {(country, year) for country in COUNTRIES for year in YEARS}
    values = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        key = (row["country"], int(row["time"]))
        if key not in expected:
            continue
        if key in values:
            raise ValueError(f"Duplicate life expectancy for {key}")
        if not row["lex"]:
            raise ValueError(f"Empty life expectancy for {key}")
        values[key] = row["lex"]
    if values.keys() != expected:
        raise ValueError(f"Missing country-years: {sorted(expected - values.keys())}")

    data = io.StringIO(newline="")
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(["country", "time", "lex"])
    for (country, year), value in sorted(values.items()):
        writer.writerow([country, year, value])
    return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the existing CSV only")
    args = parser.parse_args()
    with urlopen(SOURCE, timeout=30) as response:
        data = extract(response.read())
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != data:
            raise SystemExit("content/life.csv differs from the pinned Gapminder extract")
        print(f"Verified {len(COUNTRIES) * len(YEARS)} country-years against Gapminder v14")
    else:
        OUTPUT.write_bytes(data.encode("utf-8"))
        print(f"Wrote {len(COUNTRIES) * len(YEARS)} country-years to {OUTPUT}")


if __name__ == "__main__":
    main()
