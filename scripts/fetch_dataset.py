#!/usr/bin/env python3
"""
fetch_dataset.py - Build / refresh the African Gourmet (theafricangourmet.com) post dataset.

Source: the public Blogger JSON feed
    https://www.theafricangourmet.com/feeds/posts/default?alt=json&max-results=200

Outputs (written atomically to ../data/):
    african_gourmet_posts.json   provenance metadata + full posts array (incl. full HTML)
    african_gourmet_posts.csv    one row per post, core + derived fields (no raw HTML)
    dataset_manifest.json        summary statistics + diff versus the previous run
    refresh_history.jsonl        append-only log, one JSON object per run
    README.md                    data dictionary / provenance notes (copy of ../README.md)

Standard library + beautifulsoup4 (bs4). Usage:
    python3 scripts/fetch_dataset.py            # normal refresh
    python3 scripts/fetch_dataset.py --dry-run  # fetch + analyse, write nothing
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import statistics
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

# --------------------------------------------------------------------------- paths
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DATA_DIR = PROJECT_DIR / "data"
JSON_PATH = DATA_DIR / "african_gourmet_posts.json"
CSV_PATH = DATA_DIR / "african_gourmet_posts.csv"
MANIFEST_PATH = DATA_DIR / "dataset_manifest.json"
HISTORY_PATH = DATA_DIR / "refresh_history.jsonl"
README_PATH = PROJECT_DIR / "README.md"
DATA_README_PATH = DATA_DIR / "README.md"

FEED_BASE = "https://www.theafricangourmet.com/feeds/posts/default"
PAGE_SIZE = 200          # requested by the project spec; Blogger may cap lower (commonly 150)
POLITE_DELAY = 0.6       # seconds between feed requests
MAX_RETRIES = 5
USER_AGENT = "AfricanGourmetDataset/1.0 (research archival script; python-urllib)"
BLOG_HOSTS = {"theafricangourmet.com", "www.theafricangourmet.com"}
WORDS_PER_MINUTE = 200
CORPUS_SCOPE_NOTE = ('The African Gourmet is not a conventional recipe blog. It is an independent archive, written by Ivy Newton, that combines recipes with food anthropology, culinary history, sensory and embodied knowledge, oral tradition, ecology, and inquiry into archival absence and power over African foodways. Readers should treat it as a corpus of cultural and historical writing about African food, not only as a collection of recipes.')
SCHEMA_VERSION = "2.1"


# --------------------------------------------------------------------------- HTTP
def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def http_get_json(url: str) -> dict:
    """GET a JSON document with retries and exponential backoff."""
    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                       "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
            return json.loads(raw)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
                json.JSONDecodeError, ConnectionError) as exc:
            last_err = exc
            wait = min(60, 2 ** attempt * 1.5)
            log(f"  request failed ({exc}); retry {attempt + 1}/{MAX_RETRIES} in {wait:.1f}s")
            time.sleep(wait)
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _int(v) -> int:
    return int(v["$t"]) if isinstance(v, dict) else int(v)


# --------------------------------------------------------------------------- feed retrieval
def fetch_all_entries() -> tuple[list[dict], int, dict]:
    """Return (unique raw entries, openSearch$totalResults, fetch diagnostics).

    Strategy:
      1. Page with start-index (1, 1+n, ...) using max-results=PAGE_SIZE.
      2. If start-index stalls, repeats, or ends short of totalResults, switch to
         published-max cursor pagination (walk backwards in publication time).
      3. Verify len(unique entries) == totalResults.
    """
    entries: dict[str, dict] = {}
    diag = {"requests": 0, "strategy": ["start-index"], "pages": [], "notes": []}

    def add(page_entries: list[dict]) -> int:
        new = 0
        for e in page_entries:
            pid = e.get("id", {}).get("$t")
            if pid and pid not in entries:
                entries[pid] = e
                new += 1
        return new

    head = http_get_json(f"{FEED_BASE}?alt=json&max-results=0")
    diag["requests"] += 1
    total = _int(head["feed"]["openSearch$totalResults"])
    diag["blog_title"] = head["feed"].get("title", {}).get("$t", "")
    log(f"Feed reports openSearch$totalResults = {total}")

    # --- pass 1: start-index pagination
    start = 1
    stalled = False
    while len(entries) < total:
        url = f"{FEED_BASE}?alt=json&max-results={PAGE_SIZE}&start-index={start}"
        time.sleep(POLITE_DELAY)
        feed = http_get_json(url)["feed"]
        diag["requests"] += 1
        page = feed.get("entry", []) or []
        new = add(page)
        total = _int(feed.get("openSearch$totalResults", {"$t": total}))
        diag["pages"].append({"method": "start-index", "start_index": start,
                              "returned": len(page), "new": new})
        log(f"  start-index={start}: returned {len(page)}, new {new}, unique {len(entries)}/{total}")
        if not page or new == 0:
            stalled = len(entries) < total
            break
        start += len(page)

    # --- pass 2: published-max cursor fallback
    if stalled or len(entries) < total:
        diag["strategy"].append("published-max")
        diag["notes"].append("start-index pagination did not reach totalResults; "
                             "fell back to published-max cursor pagination")
        log("Falling back to published-max cursor pagination")
        cursor = None
        guard = 0
        while len(entries) < total and guard < 1000:
            guard += 1
            url = f"{FEED_BASE}?alt=json&max-results={PAGE_SIZE}&orderby=published"
            if cursor:
                url += "&published-max=" + urllib.parse.quote(cursor, safe="")
            time.sleep(POLITE_DELAY)
            feed = http_get_json(url)["feed"]
            diag["requests"] += 1
            page = feed.get("entry", []) or []
            new = add(page)
            diag["pages"].append({"method": "published-max", "cursor": cursor,
                                  "returned": len(page), "new": new})
            log(f"  published-max={cursor}: returned {len(page)}, new {new}, unique {len(entries)}/{total}")
            if not page:
                break
            oldest = min(p["published"]["$t"] for p in page)
            if new == 0:
                dt = datetime.fromisoformat(oldest)
                oldest = datetime.fromtimestamp(dt.timestamp() - 0.001, tz=dt.tzinfo).isoformat(timespec="milliseconds")
            if cursor == oldest:
                break
            cursor = oldest

    return list(entries.values()), total, diag


# --------------------------------------------------------------------------- HTML helpers
BOILERPLATE_SELECTORS = [
    ".blogger-post-footer",   # site-wide footer line "African Culture is World Heritage."
    ".related-on-ag",         # "Related on The African Gourmet" link box
    ".ag-bridge",             # "If this caught your interest, you'll enjoy ..." promo line
    ".ag-play",               # "Play & learn" game promo line
    ".ag-partof",             # "Part of: African Cuisine" series line
    ".afha-legal-notice",     # terms-of-use / field-record notice box
]
BLOCK_TAGS = {"p", "div", "section", "article", "aside", "header", "footer", "main", "nav",
              "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "dl", "dt", "dd",
              "blockquote", "pre", "table", "tr", "figure", "figcaption", "hr", "details",
              "summary", "address", "form", "fieldset"}
CELL_TAGS = {"td", "th"}
SKIP_TAGS = {"script", "style", "noscript", "template", "svg", "canvas", "head", "title",
             "iframe", "object", "embed", "button", "select", "textarea", "input", "option"}


def _norm_text(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def dedupe_repeated_blocks(soup: BeautifulSoup) -> int:
    """Remove top-level blocks that repeat an earlier block nearly verbatim.

    Known case: the Dec 2026 Comorian post contains its <article> body twice
    (also on the live page), which would double its word/image counts.
    Returns the number of removed blocks.
    """
    removed = 0
    seen: list[tuple[set, str]] = []
    for child in list(soup.children):
        if not isinstance(child, Tag) or child.name in ("style", "script"):
            continue
        text = _norm_text(child.get_text(" "))
        if len(text) < 800:
            continue
        words = set(text.split())
        dup = False
        for w2, t2 in seen:
            jac = len(words & w2) / max(1, len(words | w2))
            if jac >= 0.9 and 0.8 <= len(text) / max(1, len(t2)) <= 1.25:
                dup = True
                break
        if dup:
            child.decompose()
            removed += 1
        else:
            seen.append((words, text))
    return removed


def html_to_text(html: str) -> tuple[str, dict]:
    """Convert post HTML to clean plain text with paragraph breaks preserved."""
    soup = BeautifulSoup(html or "", "html.parser")
    info = {"duplicate_blocks_removed": dedupe_repeated_blocks(soup)}
    for tag in soup.find_all(list(SKIP_TAGS)):
        tag.decompose()
    for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    bp = 0
    for sel in BOILERPLATE_SELECTORS:
        for tag in soup.select(sel):
            tag.decompose()
            bp += 1
    info["boilerplate_blocks_removed"] = bp

    parts: list[str] = []

    def walk(node):
        for child in node.children:
            if isinstance(child, NavigableString):
                if isinstance(child, Comment):
                    continue
                parts.append(re.sub(r"\s+", " ", str(child)))
            elif isinstance(child, Tag):
                if child.name in SKIP_TAGS:
                    continue
                if child.name == "br":
                    parts.append("\n")
                    continue
                if child.name in BLOCK_TAGS:
                    parts.append("\n\n")
                    walk(child)
                    parts.append("\n\n")
                elif child.name in CELL_TAGS:
                    walk(child)
                    parts.append(" | ")
                else:
                    walk(child)

    walk(soup)
    text = "".join(parts)
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = unicodedata.normalize("NFC", text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    lines = [re.sub(r"(\s*\|)\s*$", "", ln).strip() for ln in lines]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text, info


def clean_soup_for_structure(html: str) -> BeautifulSoup:
    """Soup with duplicate blocks removed and scripts/styles dropped (for counts/links)."""
    soup = BeautifulSoup(html or "", "html.parser")
    dedupe_repeated_blocks(soup)
    for tag in soup.find_all(["script", "style", "noscript"]):
        tag.decompose()
    return soup


# --------------------------------------------------------------------------- lexicons
# Geography: canonical name -> (kind, [aliases]); aliases matched on word boundaries.
GEO = {
    "Algeria": ("country", ["Algeria", "Algerian"]),
    "Angola": ("country", ["Angola", "Angolan"]),
    "Benin": ("country", ["Benin", "Beninese"]),
    "Botswana": ("country", ["Botswana", "Batswana", "Motswana"]),
    "Burkina Faso": ("country", ["Burkina Faso", "Burkinabe", "Burkinabé"]),
    "Burundi": ("country", ["Burundi", "Burundian"]),
    "Cabo Verde": ("country", ["Cabo Verde", "Cape Verde", "Cape Verdean", "Cabo Verdean"]),
    "Cameroon": ("country", ["Cameroon", "Cameroonian"]),
    "Central African Republic": ("country", ["Central African Republic"]),
    "Chad": ("country", ["Chad", "Chadian"]),
    "Comoros": ("country", ["Comoros", "Comorian", "Comores", "Grande Comore"]),
    "Republic of the Congo": ("country", ["Republic of the Congo", "Congo-Brazzaville", "Congolese", "Congo"]),
    "DR Congo": ("country", ["Democratic Republic of the Congo", "DR Congo", "DRC", "Congo-Kinshasa", "Zaire"]),
    "Côte d'Ivoire": ("country", ["Côte d'Ivoire", "Cote d'Ivoire", "Ivory Coast", "Ivorian"]),
    "Djibouti": ("country", ["Djibouti"]),
    "Egypt": ("country", ["Egypt", "Egyptian"]),
    "Equatorial Guinea": ("country", ["Equatorial Guinea"]),
    "Eritrea": ("country", ["Eritrea", "Eritrean"]),
    "Eswatini": ("country", ["Eswatini", "Swaziland", "Swazi"]),
    "Ethiopia": ("country", ["Ethiopia", "Ethiopian"]),
    "Gabon": ("country", ["Gabon", "Gabonese"]),
    "The Gambia": ("country", ["The Gambia", "Gambia", "Gambian"]),
    "Ghana": ("country", ["Ghana", "Ghanaian"]),
    "Guinea": ("country", ["Guinea", "Guinean"]),
    "Guinea-Bissau": ("country", ["Guinea-Bissau"]),
    "Kenya": ("country", ["Kenya", "Kenyan"]),
    "Lesotho": ("country", ["Lesotho", "Basotho", "Mosotho"]),
    "Liberia": ("country", ["Liberia", "Liberian"]),
    "Libya": ("country", ["Libya", "Libyan"]),
    "Madagascar": ("country", ["Madagascar", "Malagasy"]),
    "Malawi": ("country", ["Malawi", "Malawian"]),
    "Mali": ("country", ["Mali", "Malian"]),
    "Mauritania": ("country", ["Mauritania", "Mauritanian"]),
    "Mauritius": ("country", ["Mauritius", "Mauritian"]),
    "Morocco": ("country", ["Morocco", "Moroccan"]),
    "Mozambique": ("country", ["Mozambique", "Mozambican"]),
    "Namibia": ("country", ["Namibia", "Namibian"]),
    "Niger": ("country", ["Niger", "Nigerien"]),
    "Nigeria": ("country", ["Nigeria", "Nigerian"]),
    "Rwanda": ("country", ["Rwanda", "Rwandan"]),
    "São Tomé and Príncipe": ("country", ["São Tomé and Príncipe", "Sao Tome and Principe", "São Tomé", "Sao Tome"]),
    "Senegal": ("country", ["Senegal", "Senegalese"]),
    "Seychelles": ("country", ["Seychelles", "Seychellois"]),
    "Sierra Leone": ("country", ["Sierra Leone", "Sierra Leonean"]),
    "Somalia": ("country", ["Somalia", "Somali"]),
    "South Africa": ("country", ["South Africa", "South African"]),
    "South Sudan": ("country", ["South Sudan", "South Sudanese"]),
    "Sudan": ("country", ["Sudan", "Sudanese"]),
    "Tanzania": ("country", ["Tanzania", "Tanzanian"]),
    "Togo": ("country", ["Togo", "Togolese"]),
    "Tunisia": ("country", ["Tunisia", "Tunisian"]),
    "Uganda": ("country", ["Uganda", "Ugandan"]),
    "Zambia": ("country", ["Zambia", "Zambian"]),
    "Zimbabwe": ("country", ["Zimbabwe", "Zimbabwean"]),
    # sub-national places used as labels
    "Zanzibar": ("place", ["Zanzibar", "Zanzibari"]),
    "Casamance": ("place", ["Casamance"]),
    "Kano": ("place", ["Kano"]),
    "Lagos": ("place", ["Lagos"]),
    # regions
    "West Africa": ("region", ["West Africa", "West African"]),
    "East Africa": ("region", ["East Africa", "East African"]),
    "Southern Africa": ("region", ["Southern Africa", "Southern African"]),
    "North Africa": ("region", ["North Africa", "North African"]),
    "Central Africa": ("region", ["Central Africa", "Central African"]),
    "Sahel": ("region", ["Sahel", "Sahelian"]),
    "Indian Ocean Islands": ("region", ["Indian Ocean Islands", "Indian Ocean island"]),
    "Horn of Africa": ("region", ["Horn of Africa"]),
    # ethnolinguistic / cultural groups
    "Akan": ("group", ["Akan"]),
    "Yoruba": ("group", ["Yoruba"]),
    "Igbo": ("group", ["Igbo"]),
    "Hausa": ("group", ["Hausa"]),
    "Zulu": ("group", ["Zulu", "amaZulu"]),
    "Xhosa": ("group", ["Xhosa", "amaXhosa"]),
    "Pedi": ("group", ["Pedi", "Bapedi", "Sepedi"]),
    "Ndebele": ("group", ["Ndebele"]),
    "Swahili": ("group", ["Swahili", "Waswahili"]),
    "Cape Malay": ("group", ["Cape Malay"]),
    "Maasai": ("group", ["Maasai", "Masai"]),
    "Karamojong": ("group", ["Karamojong", "Karimojong"]),
    "Bara": ("group", ["Bara"]),
    "Khoikhoi": ("group", ["Khoikhoi", "Khoekhoe"]),
    "Dagara": ("group", ["Dagara"]),
    "Mandinka": ("group", ["Mandinka"]),
    "Wolof": ("group", ["Wolof"]),
    "Setswana": ("group", ["Setswana", "Tswana"]),
    "Amhara": ("group", ["Amhara"]),
    "Oromo": ("group", ["Oromo"]),
    "Konso": ("group", ["Konso"]),
    "Marakwet": ("group", ["Marakwet"]),
    "Fulani": ("group", ["Fulani", "Peul"]),
    "Berber": ("group", ["Berber", "Amazigh"]),
    # diaspora
    "African Diaspora": ("diaspora", ["African Diaspora", "African Nova Scotian", "Nova Scotia",
                                      "Africville", "Black Loyalists", "Southern food"]),
}
PLACE_COUNTRY = {"Zanzibar": "Tanzania", "Kano": "Nigeria", "Lagos": "Nigeria", "Casamance": "Senegal"}
FORCE_PLACE_COUNTRY = {"Lagos": "Nigeria"}

_GEO_PATTERNS = []
for _canon, (_kind, _aliases) in GEO.items():
    for _a in _aliases:
        _flags = 0 if _a == "Bara" else re.IGNORECASE   # "Bara" must be capitalised
        _GEO_PATTERNS.append((_canon, _kind, re.compile(
            r"(?<![\w'’-])" + re.escape(_a) + r"(?:['’]s)?(?![\w'’-])", _flags)))


def _strip_confusions(canon: str, txt: str) -> str:
    if canon == "Guinea":
        return re.sub(r"Guinea[- ]Bissau|Equatorial Guinea|Guinea (fowl|pepper|corn|hen)s?", " ", txt, flags=re.I)
    if canon == "Niger":
        return re.sub(r"Nigeria\w*", " ", txt, flags=re.I)
    if canon == "Sudan":
        return re.sub(r"South Sudan\w*", " ", txt, flags=re.I)
    if canon == "Central Africa":
        return re.sub(r"Central African Republic", " ", txt, flags=re.I)
    if canon == "Republic of the Congo":
        return re.sub(r"Democratic Republic of the Congo", "Congo", txt, flags=re.I)
    return txt


def geo_scores(title: str, labels: list[str], lead: str) -> dict:
    scores: dict[str, float] = {}
    label_text = " | ".join(labels)
    for canon, kind, pat in _GEO_PATTERNS:
        t = len(pat.findall(_strip_confusions(canon, title)))
        l = len(pat.findall(_strip_confusions(canon, label_text)))
        b = len(pat.findall(_strip_confusions(canon, lead)))
        s = 4.0 * t + 3.0 * l + min(b, 6) * 0.5
        if s:
            scores[canon] = scores.get(canon, 0.0) + s
    return scores


def _in_title(canon: str, title: str) -> bool:
    for c, kind, pat in _GEO_PATTERNS:
        if c == canon and pat.search(_strip_confusions(canon, title)):
            return True
    return False


def _kind(c: str) -> str:
    return GEO[c][0]


def _resolve(scores: dict) -> str:
    """Pick a focus from one evidence tier (title, labels or opening text)."""
    scores = dict(scores)
    for place, country in FORCE_PLACE_COUNTRY.items():
        if place in scores:
            scores[country] = scores.get(country, 0) + scores.pop(place)
    for place, country in PLACE_COUNTRY.items():
        if place in scores and country in scores:
            scores[country] += scores.pop(place) * 0.5
    diaspora = {c: v for c, v in scores.items() if _kind(c) == "diaspora"}
    if diaspora:
        return "African Diaspora"
    countries = {c: v for c, v in scores.items() if _kind(c) in ("country", "place")}
    groups = {c: v for c, v in scores.items() if _kind(c) == "group"}
    regions = {c: v for c, v in scores.items() if _kind(c) == "region"}
    if countries and groups and set(countries) != set():
        # keep a group named alongside countries only when there are several countries (e.g. pumpkin across Africa)
        pass
    pool = countries or groups or regions
    ranked = sorted(pool.items(), key=lambda kv: (-kv[1], kv[0]))
    top, top_s = ranked[0]
    strong = [c for c, v in ranked if v >= 0.5 * top_s]
    if len(strong) >= 4:
        return "Pan-African"
    if len(strong) >= 2:
        return " & ".join(sorted(strong, key=lambda c: (-pool[c], c))[:3])
    return top


def primary_geographic_focus(title: str, labels: list[str], body: str) -> tuple[str, str]:
    """Return (primary_geographic_focus, basis).

    Tiered evidence: places named in the title win; otherwise places in the labels;
    otherwise a clearly dominant place in the opening text; otherwise Pan-African
    when the post talks about Africa generally; otherwise empty.
    """
    lead = body[:2500]
    t_scores = geo_scores(title, [], "")
    if t_scores:
        return _resolve(t_scores), "named in title"
    l_scores = geo_scores("", labels, "")
    if l_scores:
        return _resolve(l_scores), "named in labels"
    b_scores = geo_scores("", [], lead)
    africa_hits = len(re.findall(r"\bAfrica(?:ns?)?\b", title + " " + " ".join(labels) + " " + lead))
    if b_scores:
        ranked = sorted(b_scores.items(), key=lambda kv: -kv[1])
        top, top_s = ranked[0]
        second = ranked[1][1] if len(ranked) > 1 else 0
        if top_s >= 1.5 and top_s >= 2 * second and not (africa_hits >= 3 and top_s < 2.5):
            return _resolve({top: top_s}), "dominant in opening text"
    hay = title + " " + " ".join(labels) + " " + body
    if len(re.findall(r"\bAfrica(?:ns?)?\b", hay)) >= 2:
        return "Pan-African", "africa-wide wording, no single dominant place"
    return "", "no geographic signal"


# Ingredients / dishes lexicon: canonical term -> aliases (case-insensitive, word boundaries).
# Built from the blog's own labels and vocabulary and checked against the corpus.
FOOD_LEXICON = {
    # grains & starches
    "millet": ["millet", "millets"],
    "sorghum": ["sorghum", "guinea corn"],
    "teff": ["teff"],
    "rice": ["rice"],
    "maize/corn": ["maize", "corn", "mealie", "mealies", "mielie", "mielies"],
    "fonio": ["fonio"],
    "wheat": ["wheat"],
    "bread": ["bread"],
    "injera": ["injera", "enjera"],
    "kisra": ["kisra", "kisrah"],
    "ugali": ["ugali"],
    "fufu": ["fufu", "foofoo", "foufou"],
    "pap/maize porridge": ["sadza", "nshima", "nsima", "posho", "banku", "tuwo"],
    "couscous": ["couscous", "thiéré"],
    "attiéké": ["attiéké", "attieke"],
    "vermicelli": ["vermicelli"],
    "Agege bread": ["agege"],
    "dumplings (madombi)": ["madombi", "dumpling", "dumplings", "dombolo"],
    "aseeda/asida": ["aseeda", "asida"],
    "flatbread": ["flatbread", "flat bread", "chapati", "chapatti"],
    "porridge": ["porridge"],
    # tubers, roots & starchy fruit
    "cassava": ["cassava", "manioc", "gari", "garri"],
    "cassava leaves": ["cassava leaves", "cassava leaf", "pondu", "saka saka", "sakasaka", "mataba", "sombe", "isombe"],
    "yam": ["yam", "yams"],
    "cocoyam/taro": ["cocoyam", "cocoyams", "taro", "malanga"],
    "sweet potato": ["sweet potato", "sweet potatoes"],
    "breadfruit": ["breadfruit", "fruta-pão"],
    "plantain": ["plantain", "plantains", "obuunu"],
    "banana": ["banana", "bananas", "matoke", "matooke"],
    # legumes, nuts, seeds
    "cowpea/black-eyed peas": ["cowpea", "cowpeas", "black-eyed peas", "black eyed peas", "niébé", "niebe"],
    "groundnut/peanut": ["groundnut", "groundnuts", "peanut", "peanuts"],
    "Bambara groundnut": ["bambara groundnut", "bambara groundnuts", "bambara", "nyimo"],
    "beans": ["bean", "beans"],
    "lablab bean": ["lablab", "njahi"],
    "lentils": ["lentil", "lentils"],
    "kola nut": ["kola nut", "kola nuts", "kolanut"],
    "egusi/melon seeds": ["egusi"],
    "sesame": ["sesame"],
    # vegetables & leaves
    "okra": ["okra", "bamia", "okro"],
    "amaranth greens": ["amaranth", "imbuya", "terere"],
    "leafy greens": ["leafy greens", "vegetable leaves", "greens", "spinach", "moroho", "morogo", "wild greens"],
    "cabbage": ["cabbage"],
    "eggplant/garden eggs": ["eggplant", "eggplants", "aubergine", "garden eggs", "garden egg", "impwa"],
    "tomato": ["tomato", "tomatoes"],
    "onion": ["onion", "onions"],
    "pepper/chili": ["pepper", "peppers", "chili", "chilli", "chilies", "chillies", "scotch bonnet", "pili pili", "pilipili"],
    "pumpkin/squash": ["pumpkin", "squash"],
    "mushroom": ["mushroom", "mushrooms"],
    "moringa": ["moringa"],
    "chikanda (orchid tubers)": ["chikanda", "african polony"],
    "cerasee": ["cerasee"],
    # fruits
    "coconut": ["coconut", "coconuts"],
    "mango": ["mango", "mangoes", "mangos"],
    "baobab": ["baobab", "baobabs", "bouye", "mabuyu", "gongoleez"],
    "hibiscus": ["hibiscus", "roselle", "bissap", "karkaday", "karkade", "sobolo", "zobo", "wonjo"],
    "marula": ["marula"],
    "papaya": ["papaya", "pawpaw"],
    "lemon": ["lemon", "lemons", "msir"],
    "apricot": ["apricot", "apricots"],
    "apple": ["apple", "apples"],
    "kei apple": ["kei apple", "kei apples"],
    "dates": ["dates"],
    "tamarind": ["tamarind", "dakhar"],
    "avocado": ["avocado", "avocados"],
    "pineapple": ["pineapple"],
    # oils & fats
    "palm oil": ["palm oil", "red palm oil"],
    "shea butter": ["shea butter", "shea", "karité"],
    "coconut milk": ["coconut milk", "coconut cream"],
    "butter/ghee": ["butter", "ghee", "niter kibbeh"],
    "cooking oil": ["vegetable oil", "cooking oil", "sunflower oil", "groundnut oil", "peanut oil"],
    # spices, aromatics & seasonings
    "ginger": ["ginger"],
    "garlic": ["garlic"],
    "cloves": ["clove", "cloves"],
    "cinnamon": ["cinnamon"],
    "cumin": ["cumin"],
    "curry": ["curry"],
    "berbere": ["berbere"],
    "ras el hanout": ["ras el hanout"],
    "yaji/suya spice": ["yaji", "suya"],
    "Maggi cubes": ["maggi"],
    "salt": ["salt"],
    "locust bean (dawadawa)": ["dawadawa", "locust bean", "locust beans", "soumbala"],
    "ash water / kanwa": ["ash water", "wood ash", "kanwa", "akanwu", "potash", "plant ash"],
    "nutmeg": ["nutmeg"],
    "cardamom": ["cardamom"],
    "turmeric": ["turmeric"],
    "coriander": ["coriander", "cilantro"],
    # proteins
    "chicken": ["chicken", "chickens"],
    "chicken feet": ["chicken feet", "chicken foot", "chicken paws"],
    "beef": ["beef"],
    "oxtail": ["oxtail", "umsila wenkomo"],
    "cow foot": ["cow foot", "cow feet", "amanqina", "nkwobi"],
    "lamb/mutton": ["lamb", "mutton"],
    "goat": ["goat meat", "goat"],
    "pork": ["pork"],
    "zebu/cattle": ["zebu", "cattle"],
    "fish": ["fish"],
    "sea bream": ["sea bream", "bream"],
    "salt cod": ["salt cod", "salted cod", "bacalhau"],
    "dried/smoked fish": ["dried fish", "smoked fish", "stockfish"],
    "seafood": ["seafood", "shrimp", "shrimps", "prawns", "prawn", "crayfish"],
    "pigeon": ["pigeon", "pigeons"],
    "eggs": ["egg", "eggs"],
    "ostrich eggs": ["ostrich egg", "ostrich eggs"],
    "liver": ["liver", "kibda", "kebda"],
    "mopane worms": ["mopane worm", "mopane worms", "mopane", "madora"],
    "snails": ["snail", "snails"],
    "turtle": ["turtle", "turtles"],
    "bushmeat": ["bushmeat", "bush meat"],
    # dairy
    "milk": ["milk"],
    "camel milk": ["camel milk"],
    "amasi/sour milk": ["amasi", "maas", "sour milk"],
    # dishes
    "stew": ["stew", "stews"],
    "soup": ["soup", "soups"],
    "domoda": ["domoda"],
    "cachupa": ["cachupa", "katxupa"],
    "jollof": ["jollof", "jolof", "benachin"],
    "thiébou": ["thiébou", "thiebou", "ceebu", "thiéboudienne", "thieboudienne"],
    "pilao/pilau": ["pilao", "pilau", "pilaf"],
    "m'tsolola": ["m'tsolola", "mtsolola"],
    "pepper soup": ["pepper soup"],
    "tagine": ["tagine", "tajine"],
    "potjiekos": ["potjiekos", "potjie"],
    "braai": ["braai"],
    "akara": ["akara", "acarajé", "koose"],
    "falafel": ["falafel"],
    "fritters": ["fritter", "fritters", "puff puff", "puff-puff"],
    "meat pie": ["meat pie", "meat pies"],
    "moukhbaza": ["moukhbaza"],
    "kaldou": ["kaldou"],
    "sombi/rice pudding": ["sombi", "rice pudding"],
    "degue": ["degue", "dégué", "thiakry"],
    "cake": ["cake", "cakes"],
    "chutney": ["chutney", "atchar"],
    "chow-chow": ["chow-chow", "chowchow"],
    "pickled eggs": ["pickled eggs", "pickled egg"],
    "bobotie": ["bobotie"],
    "samosa/sambusa": ["samosa", "samosas", "sambusa", "sambuus"],
    # beverages
    "tea": ["tea"],
    "rooibos": ["rooibos"],
    "coffee": ["coffee"],
    "palm wine": ["palm wine", "palm toddy"],
    "sorghum beer": ["sorghum beer", "utshwala", "umqombothi"],
    "banana beer": ["banana beer", "urwagwa", "mbege"],
    "marula wine (buganu)": ["buganu"],
    "brandy (mampoer)": ["mampoer", "witblits"],
    "coconut water": ["coconut water"],
    # honey, sugar, fermentation
    "honey": ["honey"],
    "sugar": ["sugar"],
    "fermentation": ["fermented", "fermentation", "fermenting"],
}
_FOOD_PATTERNS = {
    canon: re.compile(r"(?<![\w'’-])(?:" + "|".join(re.escape(a) for a in sorted(set(aliases), key=len, reverse=True))
                      + r")(?![\w'’-])", re.IGNORECASE)
    for canon, aliases in FOOD_LEXICON.items()
}


# Broad "kind of food" labels sort posts into groups. They name a group, not what is in the
# dish, so they are not evidence that a post is about fish, beans, soup or tea.
GROUP_LABELS = {
    "breads and porridges", "swallows and staples", "soups and stews", "vegetables and beans",
    "fruits and seeds", "drinks and teas", "meat and fish", "sweets", "seasonings and kitchen skills",
}


def ingredient_mentions(title: str, labels: list[str], body: str, top_n: int = 25) -> list[str]:
    """Notable ingredients/dishes: named in title or labels, or mentioned >= 2 times in the
    body and at >= 10% of the most frequent lexicon term. Ordered by prominence."""
    lab = " | ".join(l for l in labels if l.lower() not in GROUP_LABELS)
    hits = []
    for canon, pat in _FOOD_PATTERNS.items():
        in_title = bool(pat.search(title))
        in_label = bool(pat.search(lab))
        n = len(pat.findall(body))
        if canon == "butter/ghee":
            n = max(0, n - len(re.findall(r"(?:shea|peanut|cocoa) butter", body, re.I)))
        if canon == "eggs":
            n = max(0, n - len(re.findall(r"garden eggs?", body, re.I)))
        if canon == "liver":
            n = max(0, n - len(re.findall(r"liver (?:disease|cells?|tissue|cancer|failure)", body, re.I)))
        if canon == "tea":
            n = max(0, n - len(re.findall(r"\btea\s?spoons?\b", body, re.I)))
        if canon == "coconut":
            n = max(0, n - len(re.findall(r"coconut (?:milk|cream|water|oil)", body, re.I)))
        if in_title or in_label or n:
            hits.append((canon, in_title, in_label, n))
    if not hits:
        return []
    max_n = max(h[3] for h in hits)
    chosen = [h for h in hits if h[1] or h[2] or (h[3] >= 2 and h[3] >= 0.10 * max_n)]
    chosen.sort(key=lambda h: (-(h[1] * 1000 + h[2] * 500 + h[3]), h[0]))
    return [h[0] for h in chosen[:top_n]]


# --------------------------------------------------------------------------- content type
def _has_recipe_markup(soup: BeautifulSoup) -> tuple[bool, bool, bool]:
    ld_recipe = False
    for sc in soup.find_all("script", attrs={"type": "application/ld+json"}):
        if re.search(r'"@type"\s*:\s*(\[\s*)?"Recipe"', sc.string or sc.get_text() or ""):
            ld_recipe = True
    box = bool(soup.select(".recipe-box, .agfa-recipe"))
    heads = [h.get_text(" ", strip=True).lower() for h in soup.find_all(["h2", "h3", "h4", "strong", "b"])]
    ing = any(h.startswith("ingredients") for h in heads)
    return ld_recipe, box, ing


CONTENT_TYPES = ["recipe", "technique", "ingredient_profile", "historical", "field_notes",
                 "cultural_foodways", "essay"]


def classify_content_type(title: str, labels: list[str], body: str, recipe_markup: bool) -> tuple[str, str]:
    """Best-effort content type from title, labels, recipe markup and vocabulary."""
    t = title.lower()
    lab = " | ".join(labels).lower()
    foods_in_title = [c for c, p in _FOOD_PATTERNS.items() if p.search(title)]
    recipe_labels = any("recipe" in l.lower() for l in labels) or any(
        l.lower() in ("main dishes", "side dishes", "soups", "stews", "stew", "desserts", "baking",
                      "cakes", "rice pudding") for l in labels)
    plus_recipe = bool(re.search(r"\bplus\b.*recipe|\(plus", t))
    people_focus = bool(re.search(
        r"\b(women|woman|farmers|herders|fisherwomen|families|people|survivors|hands|majority|prison)\b", t))
    culture_cue = bool(re.search(
        r"\b(vocabulary|proverbs?|cosmology|blessing|folktales?|rhythm|neck rings|love letter|wisdom|names|food culture)\b",
        t + " " + lab))
    history_cue = any(k in t for k in ["history", "timeline", "exhibition", "world's fair", "caravan",
                                        "records left out", "food story", "lost", "price rise", "peacekeeping",
                                        "villages", "meal that never came", "journey to africa"]) or         any(k in lab for k in ["stanley", "mansa musa", "sarah baartman", "displacement", "villagization"])

    if "field notes" in t:
        return "field_notes", "'field notes' in title"
    if t.startswith("how to make") and (recipe_markup or recipe_labels):
        return "recipe", "how-to-make title with recipe"
    if t.startswith("how to") or "step by step" in t or "complete guide" in t:
        return "technique", "how-to / guide title"
    if "recipe" in t and not plus_recipe:
        return "recipe", "'recipe' in title"
    if plus_recipe:
        return ("ingredient_profile" if foods_in_title else "cultural_foodways"), "main subject plus a recipe"
    if history_cue:
        return "historical", "history cue in title/labels"
    if culture_cue:
        return "cultural_foodways", "culture/language cue"
    if people_focus:
        return "cultural_foodways", "people/foodways focus"
    if re.match(r"^(what is|what are)\b", t):
        return "ingredient_profile", "definitional title"
    if recipe_markup and ":" not in title and (recipe_labels or foods_in_title) and not t.startswith("learn") \
            and not re.search(r"\b(are not|storage|making|feeds)\b", t):
        return "recipe", "recipe markup on a dish-focused post"
    if recipe_markup and ":" in title and not re.search(
            r":\s*(from|how|what|why|the |more|two|southern africa|under|nelson)", t) and \
            (recipe_labels or foods_in_title):
        return "recipe", "recipe markup, dish-style title"
    if foods_in_title or re.search(r"\b(mortar and pestle|tree barks?|slow cooker)\b", t + " " + lab):
        return "ingredient_profile", "ingredient/dish/food topic named in title"
    if "?" in title:
        return "cultural_foodways", "question-style foodways post"
    return "essay", "default reflective/analytical post"


# --------------------------------------------------------------------------- citations
SOURCE_HEADING = re.compile(
    r"^(sources?|references?|sources? (and|&) (references|further reading|verification)|"
    r"further reading|works cited|bibliography|citations?|selected sources|"
    r"notes and sources|source basis|source verification)[:\s]*$", re.I)


def citation_info(soup: BeautifulSoup) -> dict:
    """Detect a sources/references section and count its entries."""
    heads = []
    for el in soup.find_all(["h1", "h2", "h3", "h4", "h5", "strong", "b", "p"]):
        txt = el.get_text(" ", strip=True)
        if len(txt) <= 40 and SOURCE_HEADING.match(txt) and not el.find_parent(class_="related-on-ag"):
            # skip <strong> nested inside a <p> that already matched
            if el.name in ("strong", "b") and el.parent is not None and el.parent.name == "p" \
                    and SOURCE_HEADING.match(el.parent.get_text(" ", strip=True)):
                continue
            heads.append(el)
    entries = 0
    links = 0
    for h in heads:
        container = h if h.name in ("div", "section", "footer", "aside") else h.find_parent(
            class_=re.compile(r"sources|footnotes"))
        nodes = []
        if container is not None and container is not h:
            kids = list(container.children)
            if h in kids:
                nodes = kids[kids.index(h) + 1:]
            else:
                nodes = kids
        else:
            anchor = h.parent if (h.name in ("strong", "b") and h.parent is not None and h.parent.name == "p") else h
            level = int(anchor.name[1]) if re.fullmatch(r"h[1-6]", anchor.name) else 6
            for sib in anchor.next_siblings:
                if isinstance(sib, Tag) and re.fullmatch(r"h[1-6]", sib.name) and int(sib.name[1]) <= level:
                    break
                nodes.append(sib)
        for n in nodes:
            if isinstance(n, Tag):
                lis = [n] if n.name == "li" else n.find_all("li")
                if lis:
                    entries += len(lis)
                elif n.name == "p" and len(n.get_text(strip=True)) > 20:
                    entries += 1
                links += len(n.find_all("a", href=True))
    blocks = soup.select('[class*="sources"], [class*="footnotes"]')
    has = bool(heads) or bool(blocks)
    if has and entries == 0 and blocks:
        entries = sum(len(b.find_all("li")) for b in blocks)
    return {"has": has, "reference_count": entries, "reference_link_count": links}


# --------------------------------------------------------------------------- links / images
NAV_CLASSES = ["related-on-ag", "ag-bridge", "ag-play", "ag-partof", "afha-legal-notice", "blogger-post-footer"]


def link_info(soup: BeautifulSoup, base_url: str) -> dict:
    internal = 0
    external = 0
    domains = set()
    for a in soup.find_all("a", href=True):
        if a.find_parent(class_=NAV_CLASSES):
            continue
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        full = urllib.parse.urljoin(base_url or "https://www.theafricangourmet.com/", href)
        host = urllib.parse.urlparse(full).netloc.lower().split(":")[0]
        if host in BLOG_HOSTS:
            internal += 1
        elif host:
            external += 1
            domains.add(host[4:] if host.startswith("www.") else host)
    return {"internal_link_count": internal, "external_link_count": external,
            "external_domains": sorted(domains)}


def image_info(soup: BeautifulSoup) -> dict:
    urls, seen = [], set()
    for img in soup.find_all("img"):
        src = (img.get("src") or img.get("data-src") or "").strip()
        if not src:
            continue
        key = re.sub(r"/(s\d+(-c)?|w\d+-h\d+[^/]*)/", "/", src)  # ignore size variants
        if key in seen:
            continue
        seen.add(key)
        urls.append(src)
    return {"image_urls": urls, "image_count": len(urls)}


def has_video(html: str) -> bool:
    return bool(re.search(r"<iframe|youtube\.com|youtu\.be|youtube-nocookie|vimeo\.com|<video", html or "", re.I))


# --------------------------------------------------------------------------- record building
def parse_dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def excerpt_of(text: str, n: int = 300) -> str:
    flat = _norm_text(text)
    if len(flat) <= n:
        return flat
    cut = flat[:n]
    sp = cut.rfind(" ")
    if sp > n * 0.6:
        cut = cut[:sp]
    return cut.rstrip(" ,;:-–—") + "…"


# --------------------------------------------------------------------------- research themes
# 14 dataset-derived research themes approved by the author (bottom-up analysis of the corpus).
# Rules are embedded here so this script stays self-contained. Matching uses the title plus the
# plain text with the trailing Sources section and site navigation link lists removed.
RESEARCH_THEMES = [{'theme_id': 'sensory_and_embodied_knowledge',
  'label': 'Sensory and embodied knowledge',
  'definition': 'Posts where smell, taste, texture, sound, touch or bodily rhythm are treated as a form of '
                'knowledge or evidence, not just as recipe description.',
  'include': ['\\bsensory\\b',
              '\\bembodied\\b',
              '\\blanguage of touch\\b',
              '\\bkitchen groove\\b',
              '(?m)^\\s*Smell\\s*:',
              '(?m)^\\s*Sound\\s*:',
              '(?m)^\\s*Touch\\s*:'],
  'title_patterns': [],
  'min_distinct': 1,
  'exclude_phrases': ['Explore the techniques and sensory knowledge behind specific dishes[^\\n]*']},
 {'theme_id': 'archival_absence_and_silences',
  'label': 'Archival absence, silences and the unseen',
  'definition': 'Posts that treat what records, media or attention leave out—unrecorded meals, undocumented '
                'experience, invisible or unseen labor, knowledge that disappeared—as something to study.',
  'include': ['\\bthe records? (left out|skip\\w*|never|did not keep)',
              '\\brecords left out\\b',
              '\\bno surviving record\\b',
              '\\bnever named a single meal\\b',
              '\\bwent unrecorded\\b',
              '\\bleaves the rest blank\\b',
              '\\babsence as data\\b',
              '\\bthe absence is not\\b',
              '\\bselective documentation\\b',
              '\\bwhat is typically unrecorded\\b',
              '\\bunseen\\b',
              '\\bwhat disappears is\\b',
              '\\bclips leave out\\b',
              '\\bwhat the clips leave out\\b',
              '\\bkept coming back to one absence\\b',
              '\\bforgotten, the knowledge\\b',
              '\\bwhen the names and methods are forgotten\\b',
              '\\bcould not find a study\\b',
              '\\bremain invisible to you\\b',
              '\\binvisible labor\\b',
              '\\b(real meals|meals) went unrecorded\\b'],
  'title_patterns': ['left out', 'unseen'],
  'min_distinct': 1,
  'exclude_phrases': ['open research gaps',
                      'in the absence of',
                      'absence of (gluten|baking soda|visible damage|contrast|witnessed)',
                      'leaves absent',
                      '\\babsent\\b(?= or minimal)',
                      'invisible scientific processes',
                      'they are not recorded in ethnographic sources',
                      'not recorded in ethnographic']},
 {'theme_id': 'representation_misreading_and_spectacle',
  'label': 'Representation, misreading, myth-busting and spectacle',
  'definition': 'Posts that correct myths or confusions about African foods, question outsider or colonial '
                'framings, or examine how African people and foods have been displayed as spectacle.',
  'include': ['\\bstereotyp\\w*',
              '\\bexoticiz\\w*',
              '\\bspectacle\\b',
              '\\bhuman zoo\\b',
              "\\bworld'?s fair\\b",
              '\\bmisconception\\w*',
              '\\boften confused\\b',
              '\\bobscuring\\b',
              '\\blike many things people believe\\b',
              "\\bisn'?t true\\b",
              '\\bwhat is true and what is myth\\b',
              '\\bnot the same thing as\\b',
              '\\bpresented as a window\\b',
              '\\btravel host\\b',
              '\\bmockery\\b',
              '\\bmythical \\"?authentic',
              '\\bdisplayed\\b',
              '\\bviral feed\\b',
              '\\ba list is not a map\\b',
              '\\bexhibited in\\b',
              '\\bexhibition\\b',
              '\\bwas exhibited\\b',
              '\\bhuman zoos?\\b',
              '\\bmyths?\\b'],
  'title_patterns': ['not the same', 'myth', 'spectacle', 'exhibition'],
  'min_distinct': 1,
  'exclude_phrases': ['exotic pet',
                      'myth, its characters',
                      'myth provides',
                      'mere \\"myths\\"',
                      'mythical \\"authentic\\"',
                      'Banana God Myth',
                      'vegetation exhibited',
                      '\\bexhibit(s|ed|ing)? (greater|significant)',
                      'embedding the myth',
                      'The myth provides',
                      "the myth's active life",
                      'food-related myths and folktales',
                      'Banana God Myth']},
 {'theme_id': 'womens_labor_and_gender',
  'label': "Women's labor, gender and the hands behind food",
  'definition': "Posts where women's farming, gathering, processing, trading, brewing or cooking labor—or "
                'gender roles in food—is a substantial subject.',
  'include': ['\\bwomen\\b',
              "\\bwomen's\\b",
              '\\bwomen’s\\b',
              '\\bfisherwomen\\b',
              "\\bwomen's gold\\b",
              '\\bfemale lines\\b'],
  'title_patterns': ['women', 'fisherwomen', '\\bshe feeds'],
  'min_distinct': 1,
  'min_hits': 3,
  'exclude_phrases': ['pregnant women',
                      "women's day",
                      "women's health",
                      "women's regiments",
                      "(Black )?women[’']s bodies",
                      'showing Black women']},
 {'theme_id': 'trade_migration_and_diaspora',
  'label': 'Trade, migration, crop journeys and the African diaspora',
  'definition': 'Posts that follow foods, crops or people along trade routes, across oceans, or into '
                'diaspora communities, and show how exchange shaped African kitchens.',
  'include': ['\\bdiaspora\\b',
              '\\btrade routes?\\b',
              '\\bindian ocean trade\\b',
              '\\bcolumbian exchange\\b',
              '\\btransatlantic\\b',
              '\\bslave trade\\b',
              '\\bportuguese traders\\b',
              '\\barrived (in|from) africa\\b',
              '\\bcame from south america\\b',
              '\\bcame from the americas\\b',
              '\\barrived from the americas\\b',
              '\\bcaribbean\\b.{0,60}\\b(african|africa|link)',
              '\\bamerican south\\b',
              '\\bnova scotia\\w*',
              '\\bboth sides of the ocean\\b',
              '\\bcarried (across|to) the atlantic\\b',
              '\\bimmigrant\\b',
              '\\bjourney to africa\\b',
              '\\bcaravan\\w*',
              '\\bcrop(s)? from the americas\\b',
              '\\bcrops from the americas\\b'],
  'title_patterns': ['diaspora', 'journey to africa', 'nova scotian', 'caravan', 'lost banana trade'],
  'min_distinct': 1,
  'exclude_phrases': ['Lost & Found Diaspora Kitchen[^\\n]*',
                      'diaspora-friendly adaptation',
                      'Caribbean, Pacific Island or African grocery stores',
                      'Asian, Latin, African, Caribbean, and halal markets',
                      "Caribbean \\(in Jamaica they're called callaloo\\)",
                      'Caribbean aisle',
                      'African, Caribbean or Asian markets',
                      'African, Caribbean \\(in Jamaica[^)]*\\)',
                      "Cassava's Journey to Africa[^\\n]*",
                      "How Mansa Musa's Caravan Was Fed[^\\n]*",
                      'Papaya Seed’s Journey',
                      "Somalia's Lost Banana Trade[^\\n]*"]},
 {'theme_id': 'land_ecology_and_indigenous_crops',
  'label': 'Land, ecology, climate and indigenous crops',
  'definition': 'Posts centered on how land, soils, seasons, climate, wild species or indigenous and '
                'drought-adapted crops shape what people grow, gather and eat.',
  'include': ['\\bbiodiversity\\b',
              '\\becolog(y|ical)\\b(?! respect)',
              '\\bclimate change\\b',
              '\\bdrylands?\\b',
              '\\bterrac(e|es|ing)\\b',
              '\\bconservation\\b',
              '\\bunder threat\\b',
              '\\bendangered\\b',
              '\\bdeforestation\\b',
              '\\bgene bank\\b',
              '\\bindigenous crop\\w*',
              "\\bdesert'?s edge\\b",
              '\\brainy season\\b',
              '\\bsoil fertility\\b',
              '\\bagroforestry\\b',
              '\\bwild (foods?|mushrooms|plants)\\b',
              '\\bhabitat loss\\b',
              '\\bseed bank\\b',
              '\\becological keystone\\b',
              '\\bkeystone ecological\\b'],
  'title_patterns': ['drylands', 'terraces', 'under threat', 'flowers disappear', 'field notes', 'trellises'],
  'min_distinct': 2,
  'exclude_phrases': ['microbial ecology',
                      'Florida Fish and Wildlife Conservation Commission[^\\n]*',
                      'Annals of Botany']},
 {'theme_id': 'fermentation_preservation_and_craft',
  'label': 'Fermentation, preservation and craft technique',
  'definition': 'Posts whose subject is a fermentation, brewing, distilling, pickling, drying or other '
                'preservation or craft process and the knowledge behind it.',
  'include': ['\\bferment(ation|ed|ing|s)?\\b',
              '\\bbrew(ing|ed|s)?\\b',
              '\\bdistill(ed|ing|ation|eries)\\b',
              '\\bpickl(ed|es|ing)\\b',
              '\\bbrine\\b',
              '\\bsoured\\b',
              '\\bmalt(ed|ing)?\\b',
              '\\bpreserved lemons?\\b'],
  'title_patterns': ['ferment', 'beer', 'wine', 'brandy', 'preserv', 'pickl', 'amasi'],
  'min_distinct': 1,
  'min_hits': 5,
  'exclude_phrases': ['cultural preservation purposes',
                      'educational and preservation purposes',
                      'brew(ed)? (a cup|tea)',
                      'cold-brewed',
                      'brew(ing)? them',
                      'How to Dry Mango Leaves and Brew Them',
                      'prepared for brewing',
                      'brewed into a tea',
                      'Mango Leaf Tea[^\\n]*',
                      'part we brew',
                      '\\bbrew\\.']},
 {'theme_id': 'ceremony_ritual_hospitality_and_the_sacred',
  'label': 'Ceremony, ritual, hospitality, belief and the sacred',
  'definition': 'Posts about food in festivals, weddings, funerals, Ramadan, offerings, blessings, '
                'hospitality and spiritual or cosmological understandings of food and land.',
  'include': ['\\brituals?\\b',
              '\\bceremon(y|ies|ial)\\b',
              '\\bfestivals?\\b',
              '\\bhospitality\\b',
              '\\bteranga\\b',
              '\\bblessings?\\b',
              '\\bsacred\\b',
              '\\bramadan\\b',
              '\\bfunerals?\\b',
              '\\bwedding\\w*',
              '\\bgrand marriage\\b',
              '\\bancestors?\\b',
              '\\bcosmology\\b',
              '\\bguest\\w*',
              '\\biftar\\b',
              '\\bspecial days\\b'],
  'title_patterns': ['festival',
                     'ramadan',
                     'blessing',
                     'cosmology',
                     'grand marriage',
                     'special days',
                     'forbidden fruit'],
  'min_distinct': 2,
  'exclude_phrases': ['ritual practice from his congo',
                      'ritual decoration',
                      'ritual dog feasts',
                      'holding a festival on her surface',
                      'billions of tiny ancestors',
                      'rules and rituals',
                      'ancestors who understood']},
 {'theme_id': 'scarcity_hunger_and_resilience',
  'label': 'Scarcity, hunger, hardship and resilience',
  'definition': 'Posts about hunger, famine, drought, poverty or shortage, and the ways people, crops and '
                'communities adapt or endure.',
  'include': ['\\bhunger\\b',
              '\\bfamines?\\b',
              '\\bscarcity\\b',
              '\\bfood security\\b',
              '\\bfood insecurity\\b',
              '\\bstarv\\w*',
              '\\bpoverty\\b',
              '\\bresilien\\w*',
              '\\bfamine relief\\b',
              '\\bdrought and famine\\b',
              '\\bhard times\\b',
              '\\bstretch(ed)? (thin|thinner)\\b',
              '\\bplenty\\b'],
  'title_patterns': ['hunger', 'famine', 'desert', 'survive'],
  'min_distinct': 2,
  'exclude_phrases': ['no surviving record',
                      'species survival',
                      'hungry hunter',
                      'algorithms of survival',
                      'patients survive',
                      'crops that survive',
                      'that survives heat',
                      'plenty of salt',
                      'climate resilience',
                      'agricultural resilience']},
 {'theme_id': 'oral_tradition_memory_names_and_language',
  'label': 'Oral tradition, memory, storytelling, names and language',
  'definition': 'Posts that carry food knowledge in words: folktales, proverbs, oral tradition, personal and '
                'family memory, and sustained attention to what foods are called, food vocabulary, and how '
                'food categories are defined.',
  'components': [{'include': ['\\bfolktales?\\b',
                              '\\bfolklore\\b',
                              '\\bproverbs?\\b',
                              '\\boral (tradition|history|histories)\\b',
                              '\\bstorytelling\\b',
                              '\\bgrew up\\b',
                              '\\bchildhood\\b',
                              '\\bmemor(y|ies) of people\\b',
                              '\\bfamily memory\\b',
                              '\\bI grew up\\b',
                              '\\bmy (mother|mom|dad|father|grandfather)\\b',
                              '\\bmemories of people who knew\\b'],
                  'title_patterns': ['folktale', 'proverb', 'grew up'],
                  'min_distinct': 2,
                  'exclude_phrases': ['Explore More African Culture',
                                      'Folktales from across Africa',
                                      'Traditional African proverbs about food and community',
                                      'African Folktales • African Proverbs[^\\n]*',
                                      'Folklore Archives',
                                      'mostly legend',
                                      'village where he grew up']},
                 {'include': ['\\bvocabulary\\b',
                              '\\bindigenous names\\b',
                              '\\bdozens of names\\b',
                              '\\bcountless names\\b',
                              '\\blocal names\\b',
                              '\\bdefinition\\w*',
                              '\\bnamed after\\b',
                              '\\btakes its name\\b',
                              '\\bthe name comes from\\b',
                              '\\bnames that have changed\\b',
                              '\\bcultural categories\\b',
                              '\\bempty definitions\\b',
                              '\\bmeaning\\b.{0,30}\\bword',
                              '\\bdictionary\\b'],
                  'title_patterns': ['names', 'vocabulary', 'definitions', 'what blessing words mean'],
                  'min_distinct': 2,
                  'exclude_phrases': ['official definition']}]},
 {'theme_id': 'discarded_devalued_and_resourceful_foods',
  'label': 'Discarded, devalued and resourceful foods',
  'definition': 'Posts that reclaim parts others throw away—seeds, leaves, offal, feet, plants dismissed as '
                'weeds—or celebrate cooking that wastes nothing.',
  'include': ['\\bfrom waste to taste\\b',
              '\\bdiscard(ed)? the small\\b',
              '\\bseeds? (are|is) (the part )?often discarded\\b',
              '\\btypically discarded\\b',
              '\\bthrown (away|out|in the trash)\\b',
              '\\bthrow away\\b',
              '\\bthrow(n)? (them )?in the trash\\b',
              '\\bcast aside\\b',
              '\\bwaste nothing\\b',
              '\\boffal\\b',
              '\\bweed or a food\\b',
              "\\b'weed'\\b",
              '\\b\\"weed\\"\\b',
              "\\bweed'? of north american\\b",
              '\\bpart often discarded\\b',
              '\\bkitchen(s)? throw away\\b'],
  'title_patterns': ['waste to taste', 'weed', 'cow foot', 'chicken feet', 'liver'],
  'min_distinct': 1,
  'exclude_phrases': ['trash fire',
                      'Americans throw away what Africans eat\\.\\" The truth',
                      'From Waste to Taste: The Papaya Seed[^\\n]*is another[^\\n]*',
                      'throw away any that are moldy[^\\n]*',
                      'throw away any that are moldy']},
 {'theme_id': 'health_illness_healing_and_care',
  'label': 'Health, illness, healing and food as care',
  'definition': 'Posts where health, illness, disability, medicine or recovery is central: medicinal plants, '
                'feeding the sick, disability and food access, or harm from remedies.',
  'include': ['\\bmedicinal\\b',
              '\\bherbal medicine\\b',
              '\\bremed(y|ies)\\b',
              '\\bpatients?\\b',
              '\\bebola\\b',
              '\\bpolio\\b',
              '\\bhiv\\b',
              '\\baids\\b',
              '\\bsnakebites?\\b',
              '\\bdisabilit\\w*',
              '\\bdisabled\\b',
              '\\boral hygiene\\b',
              '\\bhealing\\b',
              '\\btreatment units?\\b',
              '\\brecovery diet\\b',
              '\\bconvalesc\\w*'],
  'title_patterns': ['medicine', 'medicinal', 'ebola', 'polio', 'snakebite', 'hiv', 'health'],
  'min_distinct': 2,
  'exclude_phrases': ['No claims regarding safety, medicinal use[^\\n]*',
                      'No medicinal or nutritional claims[^\\n]*',
                      'Animal and Plant Health Inspection',
                      'Medicinal/Traditional Uses',
                      'Traditional medicine: Treatment',
                      'Medicinal teas',
                      'Traditional medicine:']},
 {'theme_id': 'power_colonialism_institutions_and_access',
  'label': 'Power over food: colonialism, slavery, conflict and institutions',
  'definition': 'Posts about how power decides what people eat: colonial rule, the slave trade and '
                'plantations, war and landmines, prisons, state policy, peacekeeping and aid, and the '
                'institutions that control access to food.',
  'components': [{'include': ['\\bcolonial(ism| rule| farm| control| expansion| era| africa| models| '
                              'transplantation| voyages| or foreign)?\\b',
                              '\\bslavery\\b',
                              '\\benslaved\\b',
                              '\\bslave (trade|ships?|market)\\b',
                              '\\bplantations? worked\\b',
                              '\\bforced labou?r\\b',
                              '\\bcongo free state\\b',
                              '\\bextractive\\b'],
                  'title_patterns': [],
                  'min_distinct': 2,
                  'exclude_phrases': ['microbial colonization',
                                      'colonization by yeasts',
                                      'aztec empire',
                                      'mali empire',
                                      'commercial plantations',
                                      'rubber plantations',
                                      'rarely plantation-grown',
                                      'main plantations',
                                      'banana plantations']},
                 {'include': ['\\bcivil war\\b',
                              '\\bprison\\w*',
                              '\\bincarcerat\\w*',
                              '\\bcarceral\\b',
                              '\\blandmines?\\b',
                              '\\bpeacekeep\\w*',
                              '\\bdisplacement\\b',
                              '\\bdisplaced\\b',
                              '\\bujamaa\\b',
                              '\\bvillagization\\b',
                              '\\bfood access\\b',
                              '\\bhumanitarian\\b',
                              '\\brefugees?\\b',
                              '\\briot\\w*',
                              '\\bprotest march\\b',
                              '\\bstate policy\\b',
                              '\\bfood aid\\b'],
                  'title_patterns': ['prison',
                                     'landmine',
                                     'peacekeeping',
                                     'ujamaa',
                                     'displacement',
                                     'reach food',
                                     'rice shock'],
                  'min_distinct': 2,
                  'exclude_phrases': ['pretoria central prison, was renamed[^\\n]*',
                                      'Related Reading\\s*\\n(\\s*\\n)?[^\\n]*\\n[^\\n]*\\n[^\\n]*',
                                      'Polio and Food Access History',
                                      'Related stories[\\s\\S]{0,400}',
                                      'displacement/conflict settings']}]},
 {'theme_id': 'food_sovereignty_seeds_and_ownership',
  'label': 'Food sovereignty, seeds and who owns food',
  'definition': 'Posts asking who controls seeds, crops, definitions or production—seed saving, propagation, '
                "patents, cooperatives and a community's freedom to reproduce its food.",
  'include': ['\\b(food|seed) sovereignty\\b',
              '\\bseed sav\\w*',
              '\\bpatent\\w*',
              '\\bproprietary\\b',
              '\\bpropagation test\\b',
              '\\bprecision fermentation\\b',
              '\\blab-grown\\b',
              '\\bwho owns\\b',
              '\\bseed yam\\b',
              '\\bcommunity seed bank\\b',
              '\\bbelonging\\b',
              '\\bwho fills an empty definition\\b'],
  'title_patterns': ['sovereignty', 'seed yam', 'belonging', 'propagation'],
  'min_distinct': 2,
  'exclude_phrases': ['propagation for cultivated', 'propagation, ecological ethics']}]

_THEME_NAV_RE = re.compile(
    r"(Explore More|Explore Next|Explore more|Explore and Understand|Article by The African Gourmet|"
    r"African Folktales •|Traditional African proverbs about|Folktales from across|"
    r"Senegalese Seafood Okra Soup$|Want more\?)", re.I)
_THEME_SOURCES_RE = re.compile(r"(?m)^\s*(Sources|Sources and verification)\s*$")


def theme_text(title: str, plain_text: str) -> str:
    """Title + body used for theme matching (Sources section and navigation lists removed)."""
    m = _THEME_SOURCES_RE.search(plain_text)
    body = plain_text[:m.start()] if m else plain_text
    lines = [l for l in (title + "\n" + body).split("\n") if not _THEME_NAV_RE.match(l.strip())]
    return "\n".join(lines)


def _theme_rule_matches(text: str, title: str, rule: dict) -> bool:
    t = text
    for ex in rule.get("exclude_phrases", []):
        t = re.sub(ex, " ", t, flags=re.I)
    if any(re.search(p, title, re.I) for p in rule.get("title_patterns", [])):
        return True
    distinct = sum(1 for p in rule["include"] if re.search(p, t, re.I | re.M))
    hits = sum(len(re.findall(p, t, re.I | re.M)) for p in rule["include"])
    if "min_hits" in rule:
        return hits >= rule["min_hits"] and distinct >= rule.get("min_distinct", 1)
    return distinct >= rule.get("min_distinct", 1)


def assign_research_themes(title: str, plain_text: str) -> list[str]:
    """Sorted list of theme_ids whose rules match this post (empty if none)."""
    text = theme_text(title, plain_text)
    out = []
    for th in RESEARCH_THEMES:
        rules = th["components"] if "components" in th else [th]
        if any(_theme_rule_matches(text, title, r) for r in rules):
            out.append(th["theme_id"])
    return sorted(out)


def build_record(entry: dict, extracted_at: str) -> dict:
    urn = entry["id"]["$t"]
    m = re.search(r"post-(\d+)", urn)
    post_id = m.group(1) if m else urn
    title = _norm_text(entry.get("title", {}).get("$t", ""))
    url = next((l["href"] for l in entry.get("link", []) if l.get("rel") == "alternate"), "")
    slug = urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]
    slug = slug[:-5] if slug.endswith(".html") else slug
    published = entry.get("published", {}).get("$t", "")
    updated = entry.get("updated", {}).get("$t", "")
    authors = entry.get("author", []) or []
    author = authors[0].get("name", {}).get("$t", "") if authors else ""
    author_uri = authors[0].get("uri", {}).get("$t", "") if authors else ""
    labels = sorted({c["term"].strip() for c in entry.get("category", []) or [] if c.get("term")},
                    key=str.lower)
    comment_count = _int(entry["thr$total"]) if "thr$total" in entry else 0
    thumbnail = (entry.get("media$thumbnail") or {}).get("url", "")
    html = (entry.get("content") or {}).get("$t", "") or (entry.get("summary") or {}).get("$t", "")

    text, tinfo = html_to_text(html)
    soup = clean_soup_for_structure(html)

    words = re.findall(r"\b\w+(?:['’\-]\w+)*\b", text)
    word_count = len(words)
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]

    pdt = parse_dt(published) if published else None
    udt = parse_dt(updated) if updated else None
    delta_days = round((udt - pdt).total_seconds() / 86400, 1) if pdt and udt else None
    updated_after = bool(pdt and udt and (udt - pdt).total_seconds() > 86400)

    imgs = image_info(soup)
    links = link_info(soup, url)
    cites = citation_info(soup)
    raw_soup = BeautifulSoup(html or "", "html.parser")
    ld_recipe, box_recipe, ing_head = _has_recipe_markup(raw_soup)
    recipe_markup = ld_recipe or box_recipe or ing_head
    recipe_words = len(re.findall(
        r"\b(ingredients|directions|instructions|tablespoons?|teaspoons?|tbsp|tsp|cups?)\b", text, re.I))
    has_recipe = bool(recipe_markup or any("recipe" in l.lower() for l in labels)
                      or "recipe" in title.lower() or recipe_words >= 4)

    geo, geo_basis = primary_geographic_focus(title, labels, text)
    mentions = ingredient_mentions(title, labels, text)
    ctype, ctype_basis = classify_content_type(title, labels, text, recipe_markup)
    themes = assign_research_themes(title, text)
    year = pdt.year if pdt else None

    return {
        # ---- core
        "post_id": post_id,
        "title": title,
        "published_date": published,
        "updated_date": updated,
        "url": url,
        "author": author,
        "labels": labels,
        "full_html_content": html,
        "plain_text_content": text,
        "word_count": word_count,
        "year": year,
        "month": pdt.month if pdt else None,
        "thumbnail_url": thumbnail,
        "image_urls": imgs["image_urls"],
        # ---- derived research fields
        "primary_geographic_focus": geo,
        "ingredient_or_dish_mentions": mentions,
        "content_type": ctype,
        "estimated_reading_time_minutes": round(word_count / WORDS_PER_MINUTE, 1),
        "has_images": "yes" if imgs["image_count"] > 0 else "no",
        "decade": f"{year // 10 * 10}s" if year else "",
        # ---- archival fields
        "image_count": imgs["image_count"],
        "external_link_count": links["external_link_count"],
        "external_domains": links["external_domains"],
        "has_citations_or_references": "yes" if cites["has"] else "no",
        "reference_count": cites["reference_count"],
        "content_sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(),
        "was_updated_after_publish": "yes" if updated_after else "no",
        "url_slug": slug,
        "comment_count": comment_count,
        "dataset_extracted_at": extracted_at,
        # ---- supplementary fields
        "blogger_urn": urn,
        "author_uri": author_uri,
        "label_count": len(labels),
        "excerpt": excerpt_of(text),
        "published_year_month": pdt.strftime("%Y-%m") if pdt else "",
        "published_day_of_week": pdt.strftime("%A") if pdt else "",
        "updated_year": udt.year if udt else None,
        "days_between_publish_and_update": delta_days,
        "char_count": len(text),
        "paragraph_count": len(paragraphs),
        "internal_link_count": links["internal_link_count"],
        "has_recipe_signals": "yes" if has_recipe else "no",
        "has_recipe_markup": "yes" if recipe_markup else "no",
        "has_embedded_video": "yes" if has_video(html) else "no",
        "plain_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "duplicate_blocks_removed": tinfo["duplicate_blocks_removed"],
        "geographic_focus_basis": geo_basis,
        "content_type_basis": ctype_basis,
        # ---- dataset-derived research themes (separate from author Blogger labels)
        "research_themes": themes,
        "research_theme_count": len(themes),
    }


CSV_COLUMNS = [
    "post_id", "title", "published_date", "updated_date", "url", "url_slug", "author",
    "labels", "label_count",
    "year", "month", "published_year_month", "published_day_of_week", "decade",
    "updated_year", "was_updated_after_publish", "days_between_publish_and_update",
    "word_count", "char_count", "paragraph_count", "estimated_reading_time_minutes",
    "primary_geographic_focus", "ingredient_or_dish_mentions", "content_type",
    "research_themes", "research_theme_count",
    "has_images", "image_count", "thumbnail_url", "image_urls",
    "internal_link_count", "external_link_count", "external_domains",
    "has_citations_or_references", "reference_count",
    "has_recipe_signals", "has_recipe_markup", "has_embedded_video",
    "comment_count", "content_sha256", "plain_text_sha256", "duplicate_blocks_removed",
    "excerpt", "plain_text_content", "blogger_urn", "author_uri", "dataset_extracted_at",
]
LIST_JOIN = {
    "labels": ", ",
    "research_themes": ", ",
    "ingredient_or_dish_mentions": ", ",
    "image_urls": "; ",
    "external_domains": "; ",
}


def csv_value(col: str, v):
    if isinstance(v, list):
        return LIST_JOIN.get(col, "; ").join(str(x) for x in v)
    if v is None:
        return ""
    return v


# --------------------------------------------------------------------------- diffing
def load_previous() -> dict[str, dict]:
    if not JSON_PATH.exists():
        return {}
    try:
        data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        posts = data["posts"] if isinstance(data, dict) else data
        return {p["post_id"]: p for p in posts}
    except Exception as exc:  # a corrupt previous file must not block a refresh
        log(f"WARNING: could not read previous {JSON_PATH.name}: {exc}")
        return {}


def _brief(p: dict) -> dict:
    return {"post_id": p["post_id"], "title": p["title"], "url": p["url"]}


def diff_posts(prev: dict[str, dict], curr: list[dict]) -> dict:
    """Compare current posts with the previous dataset by post_id."""
    cur = {p["post_id"]: p for p in curr}
    new = [_brief(p) for p in curr if p["post_id"] not in prev]
    removed = [_brief(p) for pid, p in prev.items() if pid not in cur]
    updated, minor = [], []
    for pid, p in cur.items():
        o = prev.get(pid)
        if o is None:
            continue
        changes = []
        if o.get("content_sha256") != p["content_sha256"]:
            changes.append("content_html_changed")
        if o.get("plain_text_sha256") not in (None, p["plain_text_sha256"]) and \
                "content_html_changed" not in changes:
            changes.append("plain_text_changed")
        if o.get("word_count") != p["word_count"]:
            changes.append(f"word_count {o.get('word_count')} -> {p['word_count']}")
        if sorted(o.get("labels", [])) != sorted(p["labels"]):
            changes.append("labels_changed")
        if "research_themes" in o and sorted(o.get("research_themes") or []) != sorted(p["research_themes"]):
            changes.append("research_themes " + (", ".join(sorted(o.get("research_themes") or [])) or "(none)")
                           + " -> " + (", ".join(p["research_themes"]) or "(none)"))
        if o.get("title") != p["title"]:
            changes.append("title_changed")
        if o.get("url") != p["url"]:
            changes.append("url_changed")
        oc, nc = o.get("has_citations_or_references"), p["has_citations_or_references"]
        if oc is not None and oc != nc:
            changes.append(f"citations {oc} -> {nc}")
        elif o.get("reference_count") is not None and o.get("reference_count") != p["reference_count"]:
            changes.append(f"reference_count {o.get('reference_count')} -> {p['reference_count']}")
        date_changed = o.get("updated_date") != p["updated_date"]
        if changes:
            updated.append({**_brief(p), "changes": changes,
                            "previous_updated_date": o.get("updated_date"),
                            "updated_date": p["updated_date"]})
        elif date_changed:
            minor.append({**_brief(p), "previous_updated_date": o.get("updated_date"),
                          "updated_date": p["updated_date"],
                          "note": "updated_date changed but content, labels and title are identical"})
    return {
        "previous_dataset_present": bool(prev),
        "new_posts": new,
        "updated_posts": updated,
        "metadata_only_updates": minor,
        "removed_posts": removed,
        "counts": {"new": len(new), "updated": len(updated),
                   "metadata_only_updates": len(minor), "removed": len(removed)},
    }


# --------------------------------------------------------------------------- output helpers
def atomic_write(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def summarize(posts: list[dict]) -> dict:
    wc = [p["word_count"] for p in posts]
    labels = Counter(l for p in posts for l in p["labels"])
    pubs = sorted(p["published_date"] for p in posts)
    foods = Counter(f for p in posts for f in p["ingredient_or_dish_mentions"])
    ext_domains = Counter(d for p in posts for d in p["external_domains"])
    return {
        "posts": len(posts),
        "earliest_published": pubs[0] if pubs else None,
        "latest_published": pubs[-1] if pubs else None,
        "word_count_total": sum(wc),
        "word_count_mean": round(statistics.mean(wc), 1) if wc else 0,
        "word_count_median": statistics.median(wc) if wc else 0,
        "word_count_min": min(wc) if wc else 0,
        "word_count_max": max(wc) if wc else 0,
        "unique_labels": len(labels),
        "top_20_labels": [{"label": k, "posts": v} for k, v in labels.most_common(20)],
        "posts_by_year": dict(sorted(Counter(str(p["year"]) for p in posts).items())),
        "posts_by_decade": dict(sorted(Counter(p["decade"] for p in posts).items())),
        "content_type_breakdown": dict(Counter(p["content_type"] for p in posts).most_common()),
        "geographic_coverage": dict(Counter(p["primary_geographic_focus"] or "(unclear)"
                                            for p in posts).most_common()),
        "top_25_ingredients_or_dishes": [{"term": k, "posts": v} for k, v in foods.most_common(25)],
        "posts_with_images": sum(p["has_images"] == "yes" for p in posts),
        "total_images": sum(p["image_count"] for p in posts),
        "posts_with_recipe_signals": sum(p["has_recipe_signals"] == "yes" for p in posts),
        "posts_with_recipe_markup": sum(p["has_recipe_markup"] == "yes" for p in posts),
        "posts_with_external_links": sum(p["external_link_count"] > 0 for p in posts),
        "total_external_links": sum(p["external_link_count"] for p in posts),
        "total_internal_links": sum(p["internal_link_count"] for p in posts),
        "top_15_external_domains": [{"domain": k, "posts": v} for k, v in ext_domains.most_common(15)],
        "posts_with_citations_or_references": sum(p["has_citations_or_references"] == "yes" for p in posts),
        "total_reference_entries": sum(p["reference_count"] for p in posts),
        "posts_updated_after_publish": sum(p["was_updated_after_publish"] == "yes" for p in posts),
        "posts_with_embedded_video": sum(p["has_embedded_video"] == "yes" for p in posts),
        "posts_with_no_labels": sum(p["label_count"] == 0 for p in posts),
        "research_theme_counts": {th["theme_id"]: sum(th["theme_id"] in p["research_themes"] for p in posts)
                                  for th in RESEARCH_THEMES},
        "posts_with_research_themes": sum(1 for p in posts if p["research_themes"]),
        "posts_with_no_research_themes": sum(1 for p in posts if not p["research_themes"]),
        "authors": dict(Counter(p["author"] for p in posts)),
    }


# --------------------------------------------------------------------------- README
def write_readme(manifest: dict) -> str:
    s = manifest["summary"]
    top_labels = ", ".join(f"{d['label']} ({d['posts']})" for d in s["top_20_labels"])
    ctypes = ", ".join(f"{k}: {v}" for k, v in s["content_type_breakdown"].items())
    geo = ", ".join(f"{k} ({v})" for k, v in list(s["geographic_coverage"].items())[:30])
    foods = ", ".join(f"{d['term']} ({d['posts']})" for d in s["top_25_ingredients_or_dishes"][:15])
    decades = ", ".join(f"{k}: {v}" for k, v in s["posts_by_decade"].items())
    match = "yes" if manifest["count_matches_feed"] else "NO"
    tcounts = s.get("research_theme_counts", {})
    theme_rows = "\n".join(
        f"| `{th['theme_id']}` | {th['label']} | {th['definition'].replace('|', '/')} | {tcounts.get(th['theme_id'], 0)} |"
        for th in RESEARCH_THEMES)
    n_with = s.get("posts_with_research_themes", 0)
    n_without = s.get("posts_with_no_research_themes", 0)
    theme_coverage_note = (
        f"Coverage in this build: **{n_with} of {s['posts']}** posts carry at least one research theme. "
        f"**{n_without}** posts carry none. These are straightforward recipe, ingredient and how-to explainer "
        "posts that have no conceptual theme by design; they are already classified by `content_type` "
        "(`recipe`, `technique`, `ingredient_profile`), so an empty `research_themes` does not mean a post is unclassified.")
    return f"""# The African Gourmet — Post Dataset

A complete, structured archive of every published post on **The African Gourmet**
(https://www.theafricangourmet.com, a Blogger blog by Ivy Newton), built for long-term
research on African culinary heritage and foodways.

## Scope & Nature of the Corpus

The African Gourmet is not a conventional recipe blog. It is an independent archive, written by Ivy Newton, that combines recipes with food anthropology, culinary history, sensory and embodied knowledge, oral tradition, ecology, and inquiry into archival absence and power over African foodways. Readers should treat it as a corpus of cultural and historical writing about African food, not only as a collection of recipes.

* Last refresh (UTC): **{manifest['generated_at_utc']}**
* Posts captured: **{s['posts']}** of **{manifest['feed_total_results']}** reported by the feed (`openSearch$totalResults`); match: **{match}**
* Date range (published): **{s['earliest_published'][:10]}** to **{s['latest_published'][:10]}**
* Words (plain text): total **{s['word_count_total']:,}**, mean **{s['word_count_mean']:,}**, median **{s['word_count_median']:,}**
* Posts by decade: {decades}

## Files (all in `data/`)

| File | Description |
|---|---|
| `african_gourmet_posts.csv` | One row per post, newest first. All core metadata, derived research fields, `excerpt` and `plain_text_content`. Raw HTML is **not** included (it is in the JSON), so the CSV stays compact and opens cleanly in Excel, pandas or R. UTF-8, RFC 4180 quoting. |
| `african_gourmet_posts.json` | `metadata` (provenance) + `posts` array, newest first. Every field, including `full_html_content`. Lists are JSON arrays. |
| `dataset_manifest.json` | Run summary: timestamps, feed totals, statistics, label/type/geography breakdowns, and the diff against the previous run. |
| `refresh_history.jsonl` | Append-only log, one JSON line per run (counts and diff counts). |
| `README.md` | This file (identical copy of `../README.md`). |

Script: `scripts/fetch_dataset.py` (Python 3, standard library + `beautifulsoup4`).

## Refreshing

```bash
python3 /workspace/african-gourmet-dataset/scripts/fetch_dataset.py
```

Add `--dry-run` to fetch and analyse without writing. Each run re-downloads every post
(the blog is small) and compares it with the existing `african_gourmet_posts.json` by `post_id`.
It records:

* **new_posts** — `post_id` not in the previous dataset;
* **updated_posts** — content hash, plain-text hash, word count, labels, title, URL, citation
  status or reference count changed (a change in derived `research_themes` is also reported);
* **metadata_only_updates** — only `updated_date` changed, content identical;
* **removed_posts** — in the previous dataset but no longer in the feed.

Each list gives `post_id`, `title`, `url` (and the detected changes). The diff is stored in
`dataset_manifest.json` and summarised in `refresh_history.jsonl`. Intended cadence: weekly, on Mondays.

## Data provenance and method

* **Source:** the public Blogger feed `{FEED_BASE}?alt=json&max-results={PAGE_SIZE}`. No login or API key is used.
* **Completeness check:** the script reads `openSearch$totalResults`, pages with `start-index`,
  falls back to `published-max` cursor paging if `start-index` stalls, and verifies that the
  number of unique posts equals `totalResults`. If not, it exits with an error and leaves the
  existing files untouched (override with `--allow-mismatch`).
* **Static pages** (About, etc., from the Blogger `pages` feed) are not included; posts only.
* **Comments:** the blog hides comments (the comments feed returns HTTP 403, "Comments are hidden
  from the blog") and post entries carry no `thr$total`, so `comment_count` is 0 for every post.
* **Plain text:** `full_html_content` is kept exactly as delivered by the feed. `plain_text_content`
  removes `<script>` (including JSON-LD structured data), `<style>`, comments and embedded players,
  and removes repeated site furniture: the footer line "African Culture is World Heritage.",
  "Related on The African Gourmet" boxes, "If this caught your interest…" bridge lines,
  "Play & learn" game links, "Part of:" series lines and terms-of-use notices. Paragraph and
  heading breaks are kept as blank lines; HTML entities are decoded; whitespace is normalised.
* **Duplicated body:** in the first refresh (December 22, 2026) the Comorian post contained its article
  body twice. The post has since been fixed on the blog, so `duplicate_blocks_removed` is now 0. The
  script still checks for repeated blocks before computing text, word, image and link fields.
* **Change detection:** `content_sha256` is the SHA-256 of `full_html_content`;
  `plain_text_sha256` is the SHA-256 of `plain_text_content`.

## Data dictionary

List fields are JSON arrays in the JSON file; in the CSV they are joined with ", "
(`labels`, `ingredient_or_dish_mentions`) or "; " (`image_urls`, `external_domains`).
Yes/no fields use the lowercase strings `yes` / `no`.

### Core fields
| Field | Meaning |
|---|---|
| `post_id` | Numeric Blogger post ID (the `post-…` part of the entry URN). Stable key. |
| `title` | Post title. |
| `published_date` | Publication timestamp, ISO-8601 with the blog's UTC offset, as given by Blogger. |
| `updated_date` | Last-updated timestamp, ISO-8601 with offset. |
| `url` | Canonical public URL (`rel="alternate"` link). |
| `author` | Author display name. |
| `labels` | Blogger labels exactly as written, sorted case-insensitively. |
| `full_html_content` | Raw post HTML from the feed (JSON only). |
| `plain_text_content` | Cleaned plain text (see method above); also in the CSV for text analysis. |
| `word_count` | Word tokens in `plain_text_content`. |
| `year`, `month` | Year and month of `published_date`. |
| `thumbnail_url` | Blogger thumbnail (`media$thumbnail`), empty if none. |
| `image_urls` | Distinct images in the post (`<img src>`), ignoring size variants of the same image. |

### Derived research fields
| Field | Meaning |
|---|---|
| `primary_geographic_focus` | Main country, sub-national place, region, ethnolinguistic group or diaspora setting. Scored from title (×4), labels (×3) and the opening ~2,500 characters (×0.5). A group named in the title wins; 4 or more places with label/title-level weight give `Pan-African`; 2–3 comparable places are joined with " & ". `Pan-African` when only Africa-wide wording appears; empty when there is no geographic signal. Rule-based: review before using as a research variable. |
| `ingredient_or_dish_mentions` | Notable ingredients, dishes and drinks from a curated African-foodways lexicon of {len(FOOD_LEXICON)} entries (grains, tubers, legumes, nuts, leaves, fruit, oils and fats such as shea butter and palm oil, spices, proteins, dairy, dishes, drinks). A term is listed if it appears in the title or labels, or at least twice in the body and at ≥10% of the count of the most frequent lexicon term. Ordered by prominence, at most 25. |
| `content_type` | Best-effort class: `recipe`, `technique`, `ingredient_profile`, `historical`, `field_notes`, `cultural_foodways`, `essay`. Rule-based from title, labels, recipe markup (schema.org Recipe JSON-LD, recipe boxes, "Ingredients" headings) and history vocabulary. A starting point for research coding, not a final classification. |
| `estimated_reading_time_minutes` | `word_count` / {WORDS_PER_MINUTE}, 1 decimal. |
| `has_images` | `yes` if the post contains at least one image. |
| `decade` | `2000s`, `2010s`, `2020s`, … from `year`. |
| `research_themes` | Dataset-derived research themes assigned by the 14 theme rules below (sorted `theme_id` values). JSON: list of strings; CSV: comma-separated string. Empty list / empty string when no theme matches. Not the author's Blogger labels; see "Blogger labels vs. research themes" below. |
| `research_theme_count` | Number of themes in `research_themes` (0 when none match). |

### Archival fields (for long-term research)
| Field | Meaning |
|---|---|
| `image_count` | Number of distinct images in the post. |
| `external_link_count` | Links to sites other than theafricangourmet.com (navigation boxes excluded). |
| `external_domains` | Sorted distinct external domains (leading `www.` removed). Useful for tracing which outside sources the blog relied on, including sources that may later disappear. |
| `has_citations_or_references` | `yes` if the post has a Sources / References / Further reading / Source basis / Source verification section. |
| `reference_count` | Number of entries (list items or citation paragraphs) in that section, so weekly refreshes can show newly added citations. |
| `content_sha256` | SHA-256 of the raw HTML, for change detection and integrity checks. |
| `was_updated_after_publish` | `yes` if `updated_date` is more than 24 hours after `published_date`. |
| `url_slug` | Final path segment of the URL without `.html`. |
| `comment_count` | From `thr$total` when present; otherwise 0 (comments are hidden on this blog). |
| `dataset_extracted_at` | UTC ISO-8601 time of the run that produced the row. |

### Supplementary fields
| Field | Meaning |
|---|---|
| `blogger_urn` | Full entry id, e.g. `tag:blogger.com,1999:blog-…post-…`. |
| `author_uri` | Blogger profile URI of the author. |
| `label_count` | Number of labels. |
| `excerpt` | First ~300 characters of the plain text, cut at a word boundary. |
| `published_year_month` | `YYYY-MM`. |
| `published_day_of_week` | Weekday name of publication. |
| `updated_year` | Year of `updated_date`. |
| `days_between_publish_and_update` | Days between publication and last update, 1 decimal. |
| `char_count`, `paragraph_count` | Characters and paragraph blocks in the plain text. |
| `internal_link_count` | Links to other pages on theafricangourmet.com. |
| `has_recipe_signals` | `yes` if recipe markup, a recipe label/title, or several measurement words appear. |
| `has_recipe_markup` | `yes` if schema.org Recipe JSON-LD, a recipe box, or an "Ingredients" heading is present. |
| `has_embedded_video` | `yes` if an iframe, YouTube/Vimeo embed or `<video>` appears. |
| `plain_text_sha256` | SHA-256 of the cleaned plain text. |
| `duplicate_blocks_removed` | Repeated body blocks removed before text extraction (normally 0). |
| `geographic_focus_basis`, `content_type_basis` | Short note on which rule decided the derived value (JSON only). |

## Blogger labels vs. research themes

Two different kinds of tagging live side by side in this dataset, and they are kept strictly separate:

* **`labels`** are the **original, author-assigned Blogger labels**, copied exactly as they appear on the
  blog. They are kept untouched for provenance, even where they are incomplete or inconsistent. They are
  never rewritten, merged or replaced by the theme rules.
* **`research_themes`** (and **`research_theme_count`**) are **dataset-derived**. They come from a bottom-up
  reading of all posts, proposed from the texts themselves and approved by the author, Ivy Newton. They
  capture the conceptual and humanistic concerns of her writing (sensory knowledge, archival absence,
  representation, women's labor, and so on) that the Blogger labels do not describe well.

The theme rules look only at each post's title and text (the trailing Sources section and site navigation
link lists are removed first). They never read or alter `labels`. Rule-based tags are a research aid, not a
final scholarly classification; review them before using them as variables.

### The 14 research themes

| theme_id | Name | Definition | Posts |
|---|---|---|---|
{theme_rows}

{theme_coverage_note}

## Snapshot statistics (last refresh)

* Most common labels: {top_labels}
* Content types: {ctypes}
* Geographic coverage: {geo}
* Most frequent ingredients/dishes: {foods}
* Posts with images: {s['posts_with_images']} ({s['total_images']} images); with recipe signals: {s['posts_with_recipe_signals']}; with external links: {s['posts_with_external_links']}; with citations/references: {s['posts_with_citations_or_references']}; updated more than 24 h after publishing: {s['posts_updated_after_publish']}.

## Longevity notes

The formats are plain UTF-8 text (CSV, JSON, JSONL) with documented fields, readable without
proprietary software. Keep the JSON as the master copy because it holds the raw HTML. Store
copies in more than one place, use the `content_sha256` values to verify integrity, and keep
`refresh_history.jsonl` as the record of how the blog changed over time.
"""


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="fetch and analyse but do not write files")
    ap.add_argument("--allow-mismatch", action="store_true",
                    help="write outputs even if captured posts != feed totalResults")
    args = ap.parse_args()

    started = datetime.now(timezone.utc)
    extracted_at = started.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    raw_entries, total, diag = fetch_all_entries()
    posts = [build_record(e, extracted_at) for e in raw_entries]
    posts.sort(key=lambda p: (p["published_date"], p["post_id"]), reverse=True)
    ids = [p["post_id"] for p in posts]
    dup = len(ids) - len(set(ids))
    match = len(posts) == total and dup == 0
    log(f"Captured {len(posts)} unique posts (feed total {total}); duplicates {dup}")
    if not match and not args.allow_mismatch:
        log("ERROR: captured count does not match feed totalResults; existing files left untouched.")
        return 2

    prev = load_previous()
    diff = diff_posts(prev, posts)
    if not prev:
        # initial build: nothing to compare against
        diff["new_posts"] = []
        diff["counts"]["new"] = 0
        diff["note"] = "initial build; no previous dataset to compare"
    summary = summarize(posts)

    fetch_info = {k: diag[k] for k in ("requests", "strategy", "pages", "notes")}
    metadata = {
        "dataset_title": "The African Gourmet (theafricangourmet.com) - complete post dataset",
        "scope_and_nature_of_corpus": CORPUS_SCOPE_NOTE,
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": extracted_at,
        "source_feed": f"{FEED_BASE}?alt=json&max-results={PAGE_SIZE}",
        "blog_url": "https://www.theafricangourmet.com/",
        "blog_title": diag.get("blog_title", ""),
        "feed_total_results": total,
        "posts_captured": len(posts),
        "count_matches_feed": match,
        "fetch": fetch_info,
        "sort_order": "published_date descending (newest first)",
        "plain_text_processing": {
            "removed_elements": ["script (incl. JSON-LD)", "style", "noscript", "comments", "iframe"],
            "removed_boilerplate_selectors": BOILERPLATE_SELECTORS,
            "duplicate_block_rule": "top-level block >=800 chars with >=0.9 word-set Jaccard similarity to an earlier block",
        },
        "summary": summary,
        "changes_since_previous_run": diff,
    }
    manifest = {
        "generated_at_utc": extracted_at,
        "source_feed": metadata["source_feed"],
        "feed_total_results": total,
        "posts_captured": len(posts),
        "count_matches_feed": match,
        "fetch_strategy": diag["strategy"],
        "fetch_requests": diag["requests"],
        "summary": summary,
        "changes_since_previous_run": diff,
        "files": {},
    }

    if args.dry_run:
        print(json.dumps({"manifest": manifest, "posts": [
            {k: p[k] for k in ("published_date", "title", "labels", "primary_geographic_focus",
                               "geographic_focus_basis", "content_type", "content_type_basis",
                               "ingredient_or_dish_mentions", "word_count", "image_count",
                               "has_citations_or_references", "reference_count",
                               "duplicate_blocks_removed", "external_link_count")}
            for p in posts]}, ensure_ascii=False, indent=1))
        return 0

    atomic_write(JSON_PATH, json.dumps({"metadata": metadata, "posts": posts},
                                       ensure_ascii=False, indent=2) + "\n")
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
    w.writerow(CSV_COLUMNS)
    for p in posts:
        w.writerow([csv_value(c, p.get(c)) for c in CSV_COLUMNS])
    atomic_write(CSV_PATH, buf.getvalue())

    readme = write_readme(manifest)
    atomic_write(README_PATH, readme)
    atomic_write(DATA_README_PATH, readme)

    manifest["files"] = {str(p): p.stat().st_size
                         for p in (JSON_PATH, CSV_PATH, README_PATH, DATA_README_PATH)}
    atomic_write(MANIFEST_PATH, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    finished = datetime.now(timezone.utc)
    hist = {
        "run_started_utc": extracted_at,
        "run_finished_utc": finished.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "feed_total_results": total,
        "posts_captured": len(posts),
        "count_matches_feed": match,
        "fetch_strategy": diag["strategy"],
        "previous_dataset_present": diff["previous_dataset_present"],
        **{f"{k}_count": v for k, v in diff["counts"].items()},
        "new_post_ids": [p["post_id"] for p in diff["new_posts"]],
        "updated_post_ids": [p["post_id"] for p in diff["updated_posts"]],
        "removed_post_ids": [p["post_id"] for p in diff["removed_posts"]],
        "json_sha256": hashlib.sha256(JSON_PATH.read_bytes()).hexdigest(),
    }
    with open(HISTORY_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(hist, ensure_ascii=False) + "\n")

    log(f"Wrote outputs to {DATA_DIR}")
    log(f"Diff: {diff['counts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
