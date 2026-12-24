#!/usr/bin/env python3
"""Visit every outside link in The African Gourmet's published posts and list the ones that failed.

Reads the public feed. Changes nothing on the blog or in the dataset. Needs beautifulsoup4 and requests.
A 403, 429 or timeout often means a site blocks automatic checkers, not that the page is gone.
"""
import json, sys, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup

FEED = "https://www.theafricangourmet.com/feeds/posts/default?alt=json&max-results=150&start-index={}"
SKIP = ("theafricangourmet.com", "africanfood.recipes", "blogger.com", "googleusercontent.com", "bp.blogspot.com")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AfricanGourmetLinkCheck/1.0; +https://www.theafricangourmet.com)",
           "Accept": "text/html,application/xhtml+xml,application/pdf,*/*"}


def posts():
    out, start = [], 1
    while True:
        feed = requests.get(FEED.format(start), headers=HEADERS, timeout=60).json()["feed"]
        got = feed.get("entry", [])
        out += got
        if not got or len(out) >= int(feed["openSearch$totalResults"]["$t"]):
            return out
        start += len(got)


def visit(url):
    for attempt in (1, 2):
        try:
            with requests.get(url, headers=HEADERS, timeout=30, stream=True, allow_redirects=True) as r:
                if r.status_code in (429, 500, 502, 503, 504) and attempt == 1:
                    time.sleep(8)
                    continue
                return r.status_code, r.url
        except requests.RequestException as e:
            result = (type(e).__name__, url)
            if attempt == 1:
                time.sleep(4)
    return result


def check_host(urls):
    out = []
    for u in urls:   # one site at a time, with a pause, to be polite
        out.append((u, *visit(u)))
        time.sleep(0.7)
    return out


def main():
    where, hosts = defaultdict(set), defaultdict(list)
    entries = posts()
    for e in entries:
        for a in BeautifulSoup(e["content"]["$t"], "html.parser").find_all("a", href=True):
            u = a["href"].strip()
            if u.startswith("http") and not urlsplit(u).netloc.lower().endswith(SKIP):
                where[u].add(e["title"]["$t"])
    for u in where:
        hosts[urlsplit(u).netloc.lower()].append(u)
    with ThreadPoolExecutor(24) as pool:
        rows = [r for rs in pool.map(check_host, hosts.values()) for r in rs]
    tally = defaultdict(int)
    for u, status, final in rows:
        tally[str(status)] += 1
    print("SUMMARY", json.dumps({"posts": len(entries), "links": len(rows), "by_result": tally}))
    for u, status, final in sorted(rows, key=lambda r: str(r[1])):
        parts, end = urlsplit(u), urlsplit(final)
        to_home = status == 200 and len(parts.path) > 1 and end.path in ("", "/") and not end.query
        if status != 200 or to_home:
            print("LINK", json.dumps({"r": "sent to homepage" if to_home else status, "u": u, "p": sorted(where[u])}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
