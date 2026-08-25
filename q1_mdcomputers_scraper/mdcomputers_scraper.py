#!/usr/bin/env python3
"""
mdcomputers_scraper.py

Small scraper for MDComputers.in product search results.

Example:
    python mdcomputers_scraper.py "external harddrive"
    python mdcomputers_scraper.py "rtx 4070" -o gpus.csv --pages 2

MDComputers runs on OpenCart with the Journal theme, so product cards
show up as `div.product-thumb` blocks with a `div.caption` holding the
name/price/stock. That's what this script is built around - if the
site redesigns at some point these selectors will need updating.
"""

import argparse
import csv
import re
import sys
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://mdcomputers.in/"
SEARCH_URL = "https://mdcomputers.in/?route=product/search"

HEADERS = {
    # Plain requests without a UA get blocked by a lot of storefronts, so
    # pretend to be a normal browser.
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
}


def fetch_page(query, page=1, session=None):
    """Grab one page of search results and hand back a BeautifulSoup object."""
    session = session or requests.Session()
    params = {"search": query, "page": page}
    resp = session.get(SEARCH_URL, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")


def clean_price(text):
    """'₹10,000' -> 10000.0. Returns None if there's nothing usable there."""
    if not text:
        return None
    digits = re.sub(r"[^\d.]", "", text)
    if not digits:
        return None
    try:
        return float(digits)
    except ValueError:
        return None


def parse_products(soup):
    """Pull name/price/stock/url out of every product card on the page."""
    products = []

    cards = soup.select("div.product-thumb") or soup.select("div.product-layout")

    for card in cards:
        name_tag = card.select_one("div.caption h4 a, div.name a, .product-title a")
        if not name_tag:
            # Not a real product card (probably a banner or promo block
            # that happens to share a class name) - skip it.
            continue

        name = name_tag.get_text(strip=True)
        link = urljoin(BASE_URL, name_tag.get("href", ""))

        new_price_tag = card.select_one("span.price-new, .price-new")
        old_price_tag = card.select_one("span.price-old, .price-old")

        new_price = clean_price(new_price_tag.get_text() if new_price_tag else None)
        old_price = clean_price(old_price_tag.get_text() if old_price_tag else None)

        # If there's no separate "new" price the item usually isn't on
        # sale, so the only price shown is a plain span.price.
        if new_price is None:
            plain_price_tag = card.select_one("div.price, p.price, .price")
            new_price = clean_price(plain_price_tag.get_text() if plain_price_tag else None)

        discount_pct = None
        if new_price and old_price and old_price > new_price:
            discount_pct = round((old_price - new_price) / old_price * 100)

        stock_tag = card.select_one(".stock, .product-stock, .availability")
        if stock_tag:
            stock = stock_tag.get_text(strip=True)
        else:
            # fall back to just scanning the card's text for the usual phrases
            card_text = card.get_text(" ", strip=True)
            if "out of stock" in card_text.lower():
                stock = "Out Of Stock"
            elif "in stock" in card_text.lower():
                stock = "In Stock"
            else:
                stock = ""

        products.append({
            "name": name,
            "price": new_price,
            "mrp": old_price,
            "discount_pct": discount_pct,
            "stock": stock,
            "url": link,
        })

    return products


def scrape(query, pages=1, delay=1.0):
    session = requests.Session()
    all_products = []

    for page in range(1, pages + 1):
        print(f"fetching page {page} for '{query}' ...", file=sys.stderr)
        soup = fetch_page(query, page=page, session=session)
        page_products = parse_products(soup)

        if not page_products:
            # Ran out of results (or the search returned nothing at all).
            if page == 1:
                print("no products found - is the search term right?", file=sys.stderr)
            break

        all_products.extend(page_products)

        if page < pages:
            time.sleep(delay)  # don't hammer the site

    return all_products


def print_table(products):
    if not products:
        print("Nothing found.")
        return

    name_width = max(len(p["name"]) for p in products)
    name_width = min(name_width, 55)

    header = f"{'PRODUCT':<{name_width}}  {'PRICE':>9}  {'MRP':>9}  {'OFF':>4}  STOCK"
    print(header)
    print("-" * len(header))
    for p in products:
        price = f"{p['price']:,.0f}" if p["price"] else "-"
        mrp = f"{p['mrp']:,.0f}" if p["mrp"] else "-"
        off = f"{p['discount_pct']}%" if p["discount_pct"] else "-"
        name = p["name"][:name_width]
        print(f"{name:<{name_width}}  {price:>9}  {mrp:>9}  {off:>4}  {p['stock']}")


def write_csv(products, path):
    fields = ["name", "price", "mrp", "discount_pct", "stock", "url"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(products)


def main():
    ap = argparse.ArgumentParser(description="Scrape product listings from MDComputers.in")
    ap.add_argument("query", help='search term, e.g. "external harddrive"')
    ap.add_argument("-o", "--out", help="write results to a CSV file instead of printing a table")
    ap.add_argument("--pages", type=int, default=1, help="how many result pages to fetch (default 1)")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds to wait between page requests")
    args = ap.parse_args()

    try:
        products = scrape(args.query, pages=args.pages, delay=args.delay)
    except requests.RequestException as e:
        print(f"request failed: {e}", file=sys.stderr)
        sys.exit(1)

    if args.out:
        write_csv(products, args.out)
        print(f"wrote {len(products)} product(s) to {args.out}")
    else:
        print_table(products)


if __name__ == "__main__":
    main()
