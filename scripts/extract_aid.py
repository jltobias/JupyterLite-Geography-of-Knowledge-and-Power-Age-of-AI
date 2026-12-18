"""Rebuild content/aid.csv from the archived ForeignAssistance.gov Managing Agency Summary.

The U.S. Department of State describes the data as copyright-free government
work and requests attribution to ForeignAssistance.gov. See
https://catalog.data.gov/dataset/foreignassistance-gov for the rights statement.
Andrew Heiss preserved the snapshot at https://foreignassistance.andrewheiss.com/.
The 2025-02-03 archive reports through FY2024. Totals may have been revised
since. Country-level financial transactions cannot establish local service use.

Run with Python 3. Use --check to compare without overwriting the tracked file.
"""

import argparse
import csv
import hashlib
import io
from pathlib import Path
from urllib.request import urlopen

SOURCE = (
    "https://foreignassistance-data.andrewheiss.com/2025-02-03_foreign-assistance/"
    "~2E~2Fus_foreign_aid_implementing.csv"
    "?Managing+Agency+Acronym=USAID&Country+Code=MOZ&_sort=rowid"
)
SHA256 = "6d30f8ac75c74357bf7a54da60e48fd0dd114f958992704c664d00628db749d0"
OUTPUT = Path(__file__).resolve().parents[1] / "content" / "aid.csv"
YEARS = range(2001, 2025)
TYPES = ("Obligations", "Disbursements")


def extract(raw):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Archive response changed. Verify its source and coverage before updating.")
    amounts = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if (row["Country Code"], row["Managing Agency Acronym"]) != ("MOZ", "USAID"):
            raise ValueError("Unexpected country or managing agency")
        key = (int(row["Fiscal Year"]), row["Transaction Type Name"])
        if key in amounts:
            raise ValueError(f"Duplicate annual total for {key}")
        amounts[key] = int(row["current_amount"])

    expected = {(year, kind) for year in YEARS for kind in TYPES}
    if set(amounts) != expected:
        raise ValueError(f"Missing or unexpected annual totals: {set(amounts) ^ expected}")
    data = io.StringIO(newline="")
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow([
        "fiscal_year", "country_code", "managing_agency",
        "obligations_current_usd", "disbursements_current_usd",
    ])
    for year in YEARS:
        writer.writerow([year, "MOZ", "USAID", *(amounts[year, kind] for kind in TYPES)])
    return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the existing CSV only")
    args = parser.parse_args()
    with urlopen(SOURCE, timeout=30) as response:
        data = extract(response.read())
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != data:
            raise SystemExit("content/aid.csv differs from the archived totals")
        print("Verified 24 fiscal years against ForeignAssistance.gov archive")
    else:
        OUTPUT.write_bytes(data.encode("utf-8"))
        print(f"Wrote {len(YEARS)} fiscal years to {OUTPUT}")


if __name__ == "__main__":
    main()
