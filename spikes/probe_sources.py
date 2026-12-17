"""Can a server read the four sites this project depends on?

Throwaway experiment, not product code. It reads about ten pages, slowly, and prints what it got.
Run: python spikes/probe_sources.py
"""

import gzip
import json
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

AGENT = "MargenBot/0.1 (personal price checker)"
PAUSE = 2.0
rows = []


def get(url):
    """Returns status, body, headers, seconds, bytes on the wire. Never raises."""
    time.sleep(PAUSE)
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip", "Accept-Language": "es-NI,es;q=0.9"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=40) as r:
            raw, status, headers = r.read(), r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        raw, status, headers = e.read(), e.code, dict(e.headers)
    except Exception as e:  # noqa: BLE001 - every failure is a result here
        return 0, str(e)[:120], {}, time.monotonic() - start, 0
    size = len(raw)
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return status, raw.decode("utf-8", "replace"), {k.lower(): v for k, v in headers.items()}, time.monotonic() - start, size


def allowed(site, path):
    """Longest matching robots.txt rule for every robot, with * and $ understood."""
    status, text, *_ = get(site + "/robots.txt")
    if status != 200:
        return status, status in (404, 410)  # no rules means no limits; anything else means stop
    groups, names, fresh = [], [], False
    for line in text.splitlines():
        key, _, value = line.split("#", 1)[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            names = names + [value.lower()] if fresh else [value.lower()]
            fresh = True
        elif key in ("allow", "disallow"):
            fresh = False
            if "*" in names and value:
                groups.append((key == "allow", value))
    best = (0, True)
    for allow, rule in groups:
        pattern = re.escape(rule.rstrip("$")).replace(r"\*", ".*") + ("$" if rule.endswith("$") else "")
        if re.match(pattern, path) and (len(rule), allow) > best:
            best = (len(rule), allow)
    return status, best[1]


def report(name, what, status, seconds, size, found, note=""):
    rows.append((name, what, status, f"{seconds:.1f}s", f"{size / 1024:.0f} KB", found, note))
    print("|".join(map(str, rows[-1])), flush=True)


def probe(name, site, reads):
    status, ok = allowed(site, reads[0][1])
    print(f"\n## {name}: robots.txt {status}, reading allowed: {ok}", flush=True)
    if not ok:
        report(name, "robots.txt", status, 0, 0, 0, "not read: robots.txt refused or unreachable")
        return
    for what, path, parse in reads:
        status, body, headers, seconds, size = get(site + path)
        found, note = 0, ""
        if status in (200, 206):
            try:
                found, note = parse(body, headers)
            except Exception as e:  # noqa: BLE001
                note = f"could not parse: {type(e).__name__}. starts with {body[:80]!r}"
        else:
            note = re.sub(r"\s+", " ", body)[:100]
        report(name, what, status, seconds, size, found, note)


NS = {"d": "https://www.dealnews.com/ns/rss/1.1.htm"}


def deals(body, _):
    items = ET.fromstring(body.encode()).findall(".//item")
    amazon = [i for i in items if (i.findtext("d:retailer", "", NS) or "").lower().startswith("amazon") and i.findtext("d:price", None, NS)]
    for i in amazon[:6]:
        print("   ", i.findtext("title"))
    return len(amazon), f"{len(items)} posts, {len(amazon)} from Amazon with a price"


def catalogue(body, headers):
    products = json.loads(body)
    in_stock = 0
    for p in products:
        offers = [s["commertialOffer"] for sku in p["items"] for s in sku["sellers"]]
        prices = [o["Price"] for o in offers if o["AvailableQuantity"] > 0 and o["Price"] > 0]
        in_stock += bool(prices)
        if prices and in_stock <= 4:
            print("   ", p["brand"], "|", p["productName"], "| C$", min(prices))
    return in_stock, f"{len(products)} on this page, range/total {headers.get('resources', 'unknown')}"


def ads(body, _):
    links = set(re.findall(r'href="(?:https://www\.encuentra24\.com)?(/nicaragua-es/[a-z0-9-]+/[^/"?#]+/\d{6,})', body))
    prices = re.findall(r"C?\$\s?[\d,]{2,}", re.sub(r"<[^>]+>", " ", body))
    return len(links), f"{len(prices)} prices on the page, first: {prices[:4]}"


SHOP = "/api/catalog_system/pub/products/search/?fq=C:/{}/&_from=0&_to=19"
if __name__ == "__main__":
    probe("DealNews", "https://www.dealnews.com", [
        ("electronics", "/c142/Electronics/s313/Amazon/?rss=1", deals),
        ("search: jbl", "/?search=jbl&rss=1", deals),
    ])
    probe("Siman", "https://ni.siman.com", [(n, SHOP.format(s), catalogue) for n, s in (("phones", "35/92"), ("computers", "35/93"), ("audio", "35/94"), ("watches", "35/95"))])
    probe("Walmart", "https://www.walmart.com.ni", [(n, SHOP.format(s), catalogue) for n, s in (("phones", "13/106"), ("audio", "13/107"), ("computers", "13/109"), ("games", "13/110"))])
    probe("Encuentra24", "https://www.encuentra24.com", [("ads: airpods", "/nicaragua-es/electronica?q=keyword.airpods", ads)])
    print("\nsite | page | status | time | size | found | note")
    for r in rows:
        print(" | ".join(map(str, r)))
