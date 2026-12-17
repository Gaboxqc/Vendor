"""Save today's real product titles, so the matching tests (task 8) have real data to read.

Throwaway, not product code. Reads DealNews Amazon tech deals and the Siman and Walmart
catalogues once, with robots.txt respected and 2 seconds between pages, and writes only the
titles (no prices, no links) to backend/tests/data/titles.json.
Run: python spikes/collect_titles.py
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from probe_sources import NS, allowed, get

OUT = Path(__file__).resolve().parent.parent / "backend" / "tests" / "data" / "titles.json"
DEAL_SEARCHES = [
    "airpods", "iphone", "ipad", "apple watch", "macbook", "samsung galaxy", "jbl", "bose",
    "sony headphones", "beats", "nintendo switch", "kindle", "xbox", "playstation", "garmin",
]
SHOP_SECTIONS = {
    "siman": ("https://ni.siman.com", ["35/92", "35/93", "35/94", "35/95"]),
    "walmart": ("https://www.walmart.com.ni", ["13/106", "13/107", "13/109", "13/110"]),
}
PAGE = 50  # the most the catalogue answers with at once


def deal_titles() -> list[str]:
    site = "https://www.dealnews.com"
    paths = ["/c142/Electronics/s313/Amazon/?rss=1"] + [
        f"/?search={q.replace(' ', '+')}&rss=1" for q in DEAL_SEARCHES
    ]
    if not allowed(site, paths[0])[1]:
        print("DealNews: robots.txt says no")
        return []
    titles: list[str] = []
    for path in paths:
        status, body, *_ = get(site + path)
        if status not in (200, 206):
            print("DealNews", path, status)
            continue
        for item in ET.fromstring(body.encode()).findall(".//item"):
            retailer = (item.findtext("d:retailer", "", NS) or "").lower()
            title = (item.findtext("title") or "").strip()
            if retailer.startswith("amazon") and title and title not in titles:
                titles.append(title)
    return titles


def shop_titles(site: str, sections: list[str]) -> list[dict[str, str]]:
    path = "/api/catalog_system/pub/products/search/?fq=C:/{}/&_from={}&_to={}"
    if not allowed(site, path.format(sections[0], 0, PAGE - 1))[1]:
        print(site, "robots.txt says no")
        return []
    rows: list[dict[str, str]] = []
    for section in sections:
        start = 0
        while True:
            status, body, *_ = get(site + path.format(section, start, start + PAGE - 1))
            if status not in (200, 206):
                break
            products = json.loads(body)
            for p in products:
                row = {"brand": p.get("brand", ""), "title": p.get("productName", "")}
                if row["title"] and row not in rows:
                    rows.append(row)
            if len(products) < PAGE or start >= 500:
                break
            start += PAGE
    return rows


if __name__ == "__main__":
    data = {"collected": "2026-12-17", "dealnews": deal_titles()}
    for name, (site, sections) in SHOP_SECTIONS.items():
        data[name] = shop_titles(site, sections)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in data.items() if isinstance(v, list)})
