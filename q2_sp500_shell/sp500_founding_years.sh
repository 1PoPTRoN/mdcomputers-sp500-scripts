#!/usr/bin/env bash
#
# sp500_founding_years.sh
#
# Grabs the S&P 500 constituents CSV and prints each company's name,
# headquarters location and founding year, sorted oldest -> newest.
#
# Usage:
#   ./sp500_founding_years.sh
#   ./sp500_founding_years.sh <csv-url>
#
# Why not just `cut -d,`? A few columns in this CSV (Security,
# GICS Sub-Industry, Headquarters Location) are quoted and contain
# commas of their own, e.g. "Saint Paul, Minnesota". A naive comma
# split cuts those in half, so we need a CSV-aware splitter - see
# the awk function below.

set -euo pipefail

DEFAULT_URL="https://raw.githubusercontent.com/datasets/s-and-p-500-companies/refs/heads/main/data/constituents.csv"
CSV_URL="${1:-$DEFAULT_URL}"

TMP_CSV="$(mktemp)"
trap 'rm -f "$TMP_CSV"' EXIT

echo "Downloading $CSV_URL" >&2
curl -fsSL "$CSV_URL" -o "$TMP_CSV"

if [ ! -s "$TMP_CSV" ]; then
    echo "Got an empty file back, something's wrong with the URL." >&2
    exit 1
fi

awk '
# Splits a CSV line into arr[], respecting double-quoted fields that
# may contain commas. Plain char-by-char state machine, no gawk-only
# extensions, so it runs the same on mawk / gawk / busybox awk.
function split_csv(line, arr,    i, ch, field, in_quotes, n) {
    n = 0
    field = ""
    in_quotes = 0
    for (i = 1; i <= length(line); i++) {
        ch = substr(line, i, 1)
        if (ch == "\"") {
            in_quotes = !in_quotes
        } else if (ch == "," && !in_quotes) {
            arr[++n] = field
            field = ""
        } else {
            field = field ch
        }
    }
    arr[++n] = field
    return n
}

NR == 1 { next }  # skip the header row

{
    split_csv($0, f)
    company  = f[2]
    location = f[5]
    founded  = f[8]

    # "Founded" is messy in places - things like "2013 (1888)" or
    # "1975/1977 (1997)" show up for spin-offs and mergers. We just
    # take the first 4-digit number we see and sort on that.
    year = "9999"   # unknown founding years sink to the bottom
    if (match(founded, /[0-9][0-9][0-9][0-9]/)) {
        year = substr(founded, RSTART, 4)
    }

    print year "\t" company "\t" location
}
' "$TMP_CSV" | sort -n -k1,1 | awk -F'\t' '
BEGIN {
    fmt = "%-6s  %-40s  %s\n"
    printf fmt, "FOUND", "COMPANY", "LOCATION"
    printf fmt, "-----", "----------------------------------------", "------------------------------"
}
{
    printf "%-6s  %-40s  %s\n", $1, $2, $3
}
'
