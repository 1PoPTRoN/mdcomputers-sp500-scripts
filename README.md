# Scripting Assignment

Two small, separate scripts:

| # | Task | File |
|---|------|------|
| 1 | Python scraper for MDComputers search results | [`q1_mdcomputers_scraper/mdcomputers_scraper.py`](q1_mdcomputers_scraper/mdcomputers_scraper.py) |
| 2 | Shell script: S&P 500 CSV → company, location, founding year (sorted by year) | [`q2_sp500_shell/sp500_founding_years.sh`](q2_sp500_shell/sp500_founding_years.sh) |

## Q1 — MDComputers product scraper

Scrapes `https://mdcomputers.in/?route=product/search&search=<term>` and pulls
out product name, price, MRP, discount %, stock status and product URL.

```bash
cd q1_mdcomputers_scraper
pip install -r requirements.txt

python mdcomputers_scraper.py "external harddrive"
python mdcomputers_scraper.py "external harddrive" -o results.csv
python mdcomputers_scraper.py "ssd 1tb" --pages 2
```

MDComputers runs OpenCart with the Journal theme, so product cards are
`div.product-thumb` blocks — that's what the CSS selectors target. If the
storefront gets redesigned these will need updating.

## Q2 — S&P 500 founding years

```bash
cd q2_sp500_shell
./sp500_founding_years.sh
# or point it at a different CSV:
./sp500_founding_years.sh "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/refs/heads/main/data/constituents.csv"
```

The tricky part here is that some CSV columns (Security, GICS Sub-Industry,
Headquarters Location) are quoted and contain commas of their own, e.g.
`"Saint Paul, Minnesota"`. A plain `cut -d,` or `awk -F,` would split those
in half, so the script uses a small quote-aware field splitter written in
plain awk (works on mawk/gawk/busybox, no extensions needed).

The `Founded` column is also messy for companies formed through mergers or
spin-offs (`"2013 (1888)"`, `"1975/1977 (1997)"`), so the script grabs the
first 4-digit number it finds and sorts on that.
