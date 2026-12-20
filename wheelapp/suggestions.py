"""suggestions — part of the Wheel of Choice server (see server.py).

Restaurant wheels can ask for *suggestions*: well-rated places near a
postcode set per wheel. On purpose we only listen to curated sources —
review sites like Google or Tripadvisor are too noisy:

  - the MICHELIN Guide (stars, Bib Gourmand, optionally "selected"),
    read from a community-maintained CSV export of the guide;
  - Gault&Millau (a score out of 20), from the guide's own map data;
  - food blogs (Culy, Bart's Boekje) — their per-town RSS feeds surface
    new openings, pop-ups and dinners in unusual places that the guides
    don't cover;
  - the wheel's own *exceptions*: places members always want suggested
    (a garden pop-up, a dinner at the zoo), guide score or not.

Every outside host is fixed here (or set by the server admin through an
environment variable), never taken from a user, so there's no SSRF
surface. Network calls happen outside the database lock and are cached
in memory; a source that's down just drops out of the answer.
"""
import csv
import io
import json
import math
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from html import unescape

from flask import abort, jsonify, request

from .core import DATA_DIR, _lock, app
from . import accounts, storage, validation

USER_AGENT = "wheel-of-choice (restaurant suggestions)"
HTTP_TIMEOUT = 12  # seconds per outside request

COUNTRIES = ("NL", "BE", "LU", "DE", "FR")
RADIUS_MIN, RADIUS_MAX, RADIUS_DEFAULT = 2, 150, 25  # km
PRICE_LEVELS = (1, 2, 3, 4)  # € … €€€€
GM_MIN, GM_MAX, GM_DEFAULT = 12, 19, 14  # Gault&Millau score floor (/20)
MAX_EXTRAS = 50
MAX_HIDDEN = 500
MAX_RESULTS = 60
MAX_BLOG_TOWNS = 14  # towns whose blog feeds we read (ones the blogs write about)
MAX_BLOG_FALLBACK_TOWNS = 8  # …or the nearest ones, when we can't tell
MAX_BLOG_ITEMS = 30
BLOG_MAX_AGE_DAYS = 1095  # older posts are likely stale news


def default_settings():
    return {
        "postcode": "",
        "country": "NL",
        "radius_km": RADIUS_DEFAULT,
        "max_price": 4,
        "min_gm": GM_DEFAULT,
        "selected": False,  # also Michelin "selected" (no star / Bib)
        "blogs": True,
        "center": None,  # {"lat", "lng", "label", "town", "towns": [...]}
        "extras": [],
        "hidden": [],
    }


def settings_of(wheel):
    stored = wheel.get("suggest") or {}
    out = default_settings()
    out.update({k: v for k, v in stored.items() if k in out})
    return out


# ── Small helpers ────────────────────────────────────────────────────
def _http_get(url, accept="*/*", max_bytes=40_000_000, timeout=HTTP_TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed hosts)
        return resp.read(max_bytes)


def haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def name_key(name):
    """A loose key for matching the same restaurant across sources:
    accents, case, punctuation and filler words don't count."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    words = [w for w in s.split() if w not in {"restaurant", "the", "de", "het", "le", "la", "t", "by"}]
    return " ".join(words) or s.strip()


def slugify(text):
    s = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _point(wkt):
    """'POINT(lon lat)' → (lat, lng)."""
    m = re.match(r"POINT\(([-0-9.]+) ([-0-9.]+)\)", wkt or "")
    return (float(m.group(2)), float(m.group(1))) if m else None


def clean_postcode(value, country):
    pc = " ".join(str(value or "").upper().split())[:12]
    if country == "NL":
        m = re.fullmatch(r"(\d{4}) ?([A-Z]{2})?", pc)
        if not m:
            raise ValueError("that doesn't look like a Dutch postcode (1234 AB)")
        return m.group(1) + (m.group(2) or "")
    if not re.fullmatch(r"[A-Z0-9 -]{3,10}", pc):
        raise ValueError("that doesn't look like a postcode")
    return pc


def clamp_int(value, lo, hi, fallback):
    try:
        return min(hi, max(lo, int(value)))
    except (TypeError, ValueError):
        return fallback


# ── Geocoding (postcode → centre + nearby towns) ─────────────────────
PDOK = "https://api.pdok.nl/bzk/locatieserver/search/v3_1"
NOMINATIM = "https://nominatim.openstreetmap.org/search"


def geocode(postcode, country):
    """Where a postcode is: {'lat', 'lng', 'label', 'town', 'towns'}.
    Dutch postcodes go to PDOK (the Kadaster's free locatieserver), which
    also tells us the nearby towns for the blog feeds; other countries go
    to OpenStreetMap's Nominatim. Raises LookupError when not found."""
    if country == "NL":
        q = urllib.parse.urlencode({"q": postcode, "fq": "type:postcode", "rows": 1,
                                    "fl": "weergavenaam,woonplaatsnaam,centroide_ll"})
        data = json.loads(_http_get(f"{PDOK}/free?{q}", "application/json", 1_000_000))
        docs = data.get("response", {}).get("docs", [])
        if not docs or not _point(docs[0].get("centroide_ll")):
            raise LookupError(postcode)
        lat, lng = _point(docs[0]["centroide_ll"])
        town = docs[0].get("woonplaatsnaam", "")
        return {"lat": lat, "lng": lng, "label": docs[0].get("weergavenaam", postcode),
                "town": town, "towns": [{"name": town, "km": 0}] if town else []}
    q = urllib.parse.urlencode({"postalcode": postcode, "countrycodes": country.lower(),
                                "format": "json", "limit": 1, "addressdetails": 1})
    data = json.loads(_http_get(f"{NOMINATIM}?{q}", "application/json", 1_000_000))
    if not data:
        raise LookupError(postcode)
    hit = data[0]
    addr = hit.get("address") or {}
    town = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality") or ""
    return {"lat": float(hit["lat"]), "lng": float(hit["lon"]),
            "label": hit.get("display_name", postcode)[:200], "town": town,
            "towns": [{"name": town, "km": 0}] if town else []}


def nearby_towns(lat, lng, radius_km):
    """Dutch towns around a point, nearest first — the places whose blog
    tag feeds are worth reading. Only PDOK knows these. Both the nearest
    100 woonplaatsen *and* every gemeente in the radius: from a village
    the nearest hundred places are all villages, and the cities the
    blogs write about (Tilburg, Eindhoven, 's-Hertogenbosch) are
    gemeenten a little further out."""
    towns, seen = [], set()
    for kind, field in (("woonplaats", "woonplaatsnaam"), ("gemeente", "gemeentenaam")):
        q = urllib.parse.urlencode({"lat": lat, "lon": lng, "type": kind, "rows": 100,
                                    "distance": int(radius_km * 1000), "fl": f"{field},afstand"})
        data = json.loads(_http_get(f"{PDOK}/reverse?{q}", "application/json", 2_000_000))
        for doc in data.get("response", {}).get("docs", []):
            name = doc.get(field, "")
            if name and slugify(name) not in seen:
                seen.add(slugify(name))
                towns.append({"name": name, "km": round(float(doc.get("afstand", 0)) / 1000, 1)})
    towns.sort(key=lambda t: t["km"])
    return towns


def towns_for(center, radius_km, country):
    """The towns around a wheel's centre, looked up fresh (and cached) so
    a wheel saved before a better lookup still gets it; what was stored
    with the postcode is the fallback."""
    stored = center.get("towns") or []
    if country != "NL":
        return stored
    try:
        return cached(("towns", round(center["lat"], 3), round(center["lng"], 3), radius_km),
                      24 * 3600, lambda: nearby_towns(center["lat"], center["lng"], radius_km)) or stored
    except Exception as err:  # noqa: BLE001
        app.logger.info("nearby towns failed: %s", err)
        return stored


# ── In-memory caching ────────────────────────────────────────────────
_cache = {}
CACHE_TTL = 6 * 3600


FAIL_TTL = 30 * 60  # a failed fetch isn't retried sooner…
MISSING_TTL = 24 * 3600  # …and a 404 (a town the blog has no tag for) not for a day


class CachedFailure(Exception):
    """A fetch that failed recently — not retried until FAIL_TTL passes."""


def cached(key, ttl, fetch):
    """fetch() once per ttl; a failure re-raises but keeps serving a
    stale value when there is one (stale beats blank). Failures are
    remembered for FAIL_TTL so a missing feed doesn't cost a request on
    every look."""
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < (ttl if hit[2] else hit[3]):
        if hit[2]:
            return hit[1]
        raise CachedFailure(key)
    try:
        value = fetch()
    except Exception as err:
        if hit and hit[2]:
            return hit[1]
        missing = isinstance(err, urllib.error.HTTPError) and err.code in (404, 410)
        _cache[key] = (now, None, False, MISSING_TTL if missing else FAIL_TTL)
        raise
    _cache[key] = (now, value, True, 0)
    return value


# ── MICHELIN ─────────────────────────────────────────────────────────
# A community-maintained export of the whole guide (github.com/ngshiheng/
# michelin-my-maps), refreshed regularly. The server keeps a trimmed copy
# on disk and re-downloads it weekly. WHEEL_MICHELIN_CSV_URL="" disables.
MICHELIN_CSV_URL = os.environ.get(
    "WHEEL_MICHELIN_CSV_URL",
    "https://raw.githubusercontent.com/ngshiheng/michelin-my-maps/main/data/michelin_my_maps.csv",
)
MICHELIN_TTL = 7 * 24 * 3600
MICHELIN_FILE = DATA_DIR / "cache" / "michelin.json"
AWARDS = {"3 Stars": "3star", "2 Stars": "2star", "1 Star": "1star",
          "Bib Gourmand": "bib", "Selected Restaurants": "selected"}


def parse_michelin_csv(raw):
    rows = []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))):
        award = AWARDS.get((r.get("Award") or "").strip())
        try:
            lat, lng = float(r["Latitude"]), float(r["Longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if not award:
            continue
        price = (r.get("Price") or "").strip()
        rows.append({
            "name": (r.get("Name") or "").strip()[:80],
            "address": (r.get("Address") or "").strip()[:200],
            "town": (r.get("Location") or "").split(",")[0].strip()[:60],
            "lat": lat, "lng": lng,
            "price": len(price) if price and len(set(price)) == 1 and len(price) <= 4 else None,
            "cuisine": (r.get("Cuisine") or "").strip()[:60],
            "award": award,
            "green": (r.get("GreenStar") or "0").strip() == "1",
            "url": (r.get("Url") or "").strip()[:300],
            "website": (r.get("WebsiteUrl") or "").strip()[:300],
        })
    return rows


def michelin_rows():
    if not MICHELIN_CSV_URL:
        return []

    def fetch():
        try:
            if MICHELIN_FILE.exists() and time.time() - MICHELIN_FILE.stat().st_mtime < MICHELIN_TTL:
                return json.loads(MICHELIN_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        try:
            rows = parse_michelin_csv(_http_get(MICHELIN_CSV_URL, "text/csv", timeout=60))
        except Exception:
            if MICHELIN_FILE.exists():  # an old copy beats nothing
                return json.loads(MICHELIN_FILE.read_text(encoding="utf-8"))
            raise
        if rows:
            MICHELIN_FILE.parent.mkdir(parents=True, exist_ok=True)
            MICHELIN_FILE.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        return rows

    return cached("michelin", 3600, fetch)


def michelin_near(lat, lng, radius_km, include_selected):
    out = []
    for r in michelin_rows():
        if r["award"] == "selected" and not include_selected:
            continue
        if abs(r["lat"] - lat) > radius_km / 100 or abs(r["lng"] - lng) > radius_km / 60:
            continue  # cheap box test before the real distance
        km = haversine_km(lat, lng, r["lat"], r["lng"])
        if km <= radius_km:
            out.append({**r, "km": round(km, 1)})
    return out


# ── Gault&Millau ─────────────────────────────────────────────────────
# The Benelux guide sites share one platform whose map asks
# /api/annotations for the restaurants in a region, with the same
# filters as the search page (s[] = score buckets, p[] = price 1–3).
# Price isn't in the answer, so we ask once per price level to tag it.
GM_HOSTS = [h.strip().rstrip("/") for h in os.environ.get(
    "WHEEL_GAULTMILLAU_HOSTS", "https://www.gaultmillau.be").split(",")
    if h.strip().startswith("https://")]
GM_PRICES = (1, 2, 3)
_SCORE = re.compile(r'score__value">\s*([0-9]+(?:[.,]5)?)')
_HREF = re.compile(r'href="(https://[^"?]+)')


def gm_query(host, lat, lng, radius_km, min_score, price=None):
    dlat = 2 * radius_km / 111.0
    dlng = 2 * radius_km / (111.0 * max(0.2, math.cos(math.radians(lat))))
    params = [("lat", 0), ("lng", 0), ("a[]", 1), ("locale", "nl")]
    params += [("s[]", s) for s in range(min_score, 20)]
    params += [("r[]", f"{v:.5f}") for v in (lat, lng, dlat, dlng)]
    if price:
        params.append(("p[]", price))
    raw = _http_get(f"{host}/api/annotations?{urllib.parse.urlencode(params)}",
                    "application/json", 5_000_000)
    out = []
    for item in json.loads(raw) or []:
        html = item.get("calloutHtml") or ""
        score = _SCORE.search(html)
        href = _HREF.search(html)
        try:
            out.append({
                "id": f"{host}#{item['id']}",
                "name": unescape(str(item.get("title", "")))[:80],
                "lat": float(item["lat"]), "lng": float(item["lng"]),
                "score": float(score.group(1).replace(",", ".")) if score else None,
                "url": href.group(1) if href else "",
            })
        except (KeyError, TypeError, ValueError):
            continue
    return out


def gm_near(lat, lng, radius_km, min_score):
    """Gault&Millau restaurants scoring min_score+ within the radius,
    over every configured host. Returns (rows, {host: ok?})."""
    key_base = (round(lat, 3), round(lng, 3), radius_km, min_score)
    status, found = {}, {}

    def one(host, price):
        return cached(("gm", host, price) + key_base, CACHE_TTL,
                      lambda: gm_query(host, lat, lng, radius_km, min_score, price))

    jobs = [(h, p) for h in GM_HOSTS for p in (None,) + GM_PRICES]
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {(h, p): pool.submit(one, h, p) for h, p in jobs}
    for (host, price), fut in futures.items():
        try:
            rows = fut.result()
        except Exception as err:  # noqa: BLE001 — a host that's down drops out
            app.logger.info("gault&millau %s failed: %s", host, err)
            status.setdefault(host, False)
            continue
        status[host] = True
        for r in rows:
            entry = found.setdefault(r["id"], {**r, "price": None})
            if price:
                entry["price"] = price
    out = []
    for r in found.values():
        if r["score"] is not None and r["score"] < min_score:
            continue
        km = haversine_km(lat, lng, r["lat"], r["lng"])
        if km <= radius_km:
            out.append({**r, "km": round(km, 1)})
    return out, status


# ── Food blogs ───────────────────────────────────────────────────────
# Per-town tag feeds ({town} becomes a slug like "eindhoven" or
# "son-en-breugel"), plus feeds that are about special dinners anywhere —
# those only count when a post is tagged with a town near the wheel.
# "tag_sitemap" (optional) lists every tag a blog has, so we only ask for
# feeds of towns it has actually written about.
BLOG_SOURCES = [
    {"name": "Culy", "town_feed": "https://www.culy.nl/tag/{town}/feed/", "feeds": [],
     "tag_sitemap": "https://www.culy.nl/post_tag-sitemap.xml"},
    {"name": "Bart's Boekje", "town_feed": "https://www.bartsboekje.com/tag/{town}/feed/",
     "feeds": ["https://www.bartsboekje.com/tag/pop-up/feed/"]},
]
if os.environ.get("WHEEL_BLOG_SOURCES"):
    try:
        BLOG_SOURCES = [s for s in json.loads(os.environ["WHEEL_BLOG_SOURCES"]) if isinstance(s, dict)]
    except ValueError:
        pass
# a post must carry one of these categories to count as food news
FOOD_WORDS = ("eten", "drinken", "restaurant", "dineren", "diner", "lunch", "ontbijt", "pop-up",
              "popup", "hotspot", "culinair", "keuken", "borrel", "wijnbar", "bar", "food",
              "sterren", "michelin", "brunch", "koffie", "bakker", "maaltuin")


def parse_feed(raw):
    items = []
    root = ET.fromstring(raw)
    for it in root.iter("item"):
        title = unescape((it.findtext("title") or "").strip())
        link = (it.findtext("link") or "").strip()
        if not title or not link.startswith("https://"):
            continue
        cats = [unescape((c.text or "").strip()) for c in it.findall("category") if c.text]
        desc = re.sub(r"<[^>]+>", " ", unescape(it.findtext("description") or ""))
        desc = " ".join(desc.split())
        # WordPress appends "The post X appeared first on Y." — not news
        desc = re.split(r"\s(?:The post|Het bericht)\s", desc)[0].rstrip(" .…[]")[:240]
        date = ""
        try:
            date = parsedate_to_datetime(it.findtext("pubDate") or "").date().isoformat()
        except (TypeError, ValueError):
            pass
        items.append({"title": title[:160], "url": link[:400], "categories": cats[:20],
                      "summary": desc, "date": date})
    return items


def is_food_post(item):
    text = " ".join(item["categories"]).lower()
    return any(w in text for w in FOOD_WORDS)


# The name a town goes by in blog tags, where it differs from the official one.
TOWN_ALIASES = {
    "s-hertogenbosch": ["den-bosch"],
    "s-gravenhage": ["den-haag"],
    "nuenen-gerwen-en-nederwetten": ["nuenen"],
    "bergen-noord-holland": ["bergen"],
}


def town_slugs(name):
    slug = slugify(name)
    return [slug] + TOWN_ALIASES.get(slug, [])


def blog_tags(src):
    """Every tag slug a blog has (from its tag sitemap), or None when it
    publishes no such list or the list can't be read."""
    url = str(src.get("tag_sitemap") or "")
    if not url.startswith("https://"):
        return None
    try:
        return cached(("tags", url), 24 * 3600, lambda: set(re.findall(
            r"<loc>[^<]*/tag/([^/<]+)/?</loc>", _http_get(url, "application/xml", 5_000_000).decode("utf-8", "replace"))))
    except Exception as err:  # noqa: BLE001
        app.logger.info("blog tag list %s failed: %s", url, err)
        return None


def pick_towns(towns, known):
    """Which towns' feeds to read, nearest first: with a list of the tags
    the blogs use, every town in the radius they've written about (that's
    what reaches the city 30 km away from a village); without one, just
    the nearest few. The home town always comes along."""
    named = [t for t in towns if t.get("name")]
    if known:
        picked = [t for t in named if any(sl in known for sl in town_slugs(t["name"]))]
        if named and named[0] not in picked:
            picked.insert(0, named[0])
        return picked[:MAX_BLOG_TOWNS]
    return named[:MAX_BLOG_FALLBACK_TOWNS]


def blog_posts(towns):
    """Recent food posts about the given towns (nearest first), newest
    first. Returns (posts, {source: ok?})."""
    if not BLOG_SOURCES or not any(t.get("name") for t in towns):
        return [], {}
    tag_sets = {src["name"]: blog_tags(src) for src in BLOG_SOURCES}
    known = set().union(*[t for t in tag_sets.values() if t])
    picked = pick_towns(towns, known)
    # every town in the radius counts for matching a post's tags — only
    # the feeds we fetch are limited to the picked ones
    by_slug = {}
    for t in towns:
        for sl in town_slugs(t.get("name") or ""):
            by_slug.setdefault(sl, t["name"])
    jobs = []
    for src in BLOG_SOURCES:
        tmpl = str(src.get("town_feed") or "")
        own = tag_sets[src["name"]]
        if tmpl.startswith("https://"):
            for t in picked:
                slugs = town_slugs(t["name"])
                if own is not None:  # this blog says which towns it has
                    slugs = [sl for sl in slugs if sl in own]
                if slugs:
                    jobs.append((src["name"], tmpl.replace("{town}", slugs[-1] if len(slugs) > 1 else slugs[0]), t["name"]))
        jobs += [(src["name"], url, None) for url in src.get("feeds", []) if str(url).startswith("https://")]

    def one(url):
        return cached(("blog", url), CACHE_TTL, lambda: parse_feed(_http_get(url, "application/rss+xml", 3_000_000)))

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [(name, town, pool.submit(one, url)) for name, url, town in jobs]
    status, posts = {}, {}
    cutoff = time.strftime("%Y-%m-%d", time.gmtime(time.time() - BLOG_MAX_AGE_DAYS * 86400))
    for name, town, fut in futures:
        try:
            items = fut.result()
        except Exception:  # noqa: BLE001 — a missing tag feed is a 404; that's fine
            status.setdefault(name, False)
            continue
        status[name] = True
        for item in items:
            if not is_food_post(item) or (item["date"] and item["date"] < cutoff):
                continue
            # the post has to be about a nearby town: tagged with it, or (in
            # that town's own feed) naming it in the title — a feed that
            # falls back to the whole blog can't sneak in other places
            where = next((by_slug[slugify(c)] for c in item["categories"] if slugify(c) in by_slug), None)
            if where is None and town and any(sl in slugify(item["title"]) for sl in town_slugs(town)):
                where = town
            if where is None:
                continue
            posts.setdefault(item["url"], {**item, "source": name, "town": where})
    ordered = sorted(posts.values(), key=lambda p: p["date"], reverse=True)[:MAX_BLOG_ITEMS]
    for p in ordered:
        p.pop("categories", None)
    return ordered, status


# ── Merging & ranking ────────────────────────────────────────────────
MICHELIN_RANK = {"3star": 100, "2star": 92, "1star": 84, "bib": 66, "selected": 45}


def same_place(a, b, km):
    """Two guides, one restaurant? The same name a short way apart (the
    guides pin the same address a little differently), or one name
    inside the other ("GEM." / "GEM. by Soenil Bahadoer") close by."""
    if a == b:
        return km < 2.0
    short, long_ = sorted((a, b), key=len)
    return len(short) >= 3 and re.search(rf"\b{re.escape(short)}\b", long_) is not None and km < 1.0


def merge(michelin, gm, max_price):
    """One list: a restaurant in both guides becomes one suggestion with
    both badges. Ranked by the better of the two verdicts, a little
    extra for being in both."""
    merged = []
    for m in michelin:
        merged.append({
            "key": name_key(m["name"]), "name": m["name"], "address": m["address"],
            "town": m["town"], "lat": m["lat"], "lng": m["lng"], "km": m["km"],
            "price": m["price"], "cuisine": m["cuisine"],
            "michelin": {"award": m["award"], "green": m["green"], "url": m["url"]},
            "gault_millau": None, "website": m["website"],
        })
    for g in gm:
        k = name_key(g["name"])
        twin = next((s for s in merged if s["gault_millau"] is None and same_place(
            k, s["key"], haversine_km(s["lat"], s["lng"], g["lat"], g["lng"]))), None)
        if twin:
            twin["gault_millau"] = {"score": g["score"], "url": g["url"]}
            if twin["price"] is None:
                twin["price"] = g["price"]
            continue
        merged.append({
            "key": k, "name": g["name"], "address": "", "town": "",
            "lat": g["lat"], "lng": g["lng"], "km": g["km"], "price": g["price"],
            "cuisine": "", "michelin": None,
            "gault_millau": {"score": g["score"], "url": g["url"]}, "website": "",
        })
    out = []
    for s in merged:
        if s["price"] is not None and s["price"] > max_price:
            continue
        m_rank = MICHELIN_RANK.get((s["michelin"] or {}).get("award"), 0)
        score = (s["gault_millau"] or {}).get("score")
        g_rank = (score - 10) * 10 if score else 0
        s["rank"] = max(m_rank, g_rank) + (6 if m_rank and g_rank else 0)
        out.append(s)
    out.sort(key=lambda s: (-s["rank"], s["km"]))
    return out[:MAX_RESULTS]


# ── Validation of the wheel-level bits ───────────────────────────────
def clean_extra(payload):
    if not isinstance(payload, dict):
        raise ValueError("expected a JSON object")
    name = " ".join(str(payload.get("name", "")).split())[:60]
    if not name:
        raise ValueError("name is required")
    url = str(payload.get("url", "") or "").strip()[:300]
    if url and not url.startswith(("http://", "https://")):
        url = ""
    price = payload.get("price")
    return {
        "id": "x-" + uuid.uuid4().hex[:10],
        "name": name,
        "location": str(payload.get("location", "") or "").strip()[:200],
        "price": price if price in PRICE_LEVELS else None,
        "url": url,
        "note": str(payload.get("note", "") or "").strip()[:300],
    }


def food_wheel(db, user, wheel_id):
    wheel = validation.get_wheel(db, user, wheel_id)
    if not storage.is_food(wheel):
        abort(400, description="suggestions are only for restaurant wheels")
    return wheel


def public_settings(s):
    return {k: s[k] for k in ("postcode", "country", "radius_km", "max_price", "min_gm",
                              "selected", "blogs", "center", "extras")} | {"hidden_count": len(s["hidden"])}


# ── API ──────────────────────────────────────────────────────────────
@app.get("/api/wheels/<wheel_id>/suggestions/settings")
def get_suggest_settings(wheel_id):
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        return jsonify(public_settings(settings_of(wheel)))


@app.put("/api/wheels/<wheel_id>/suggestions/settings")
def put_suggest_settings(wheel_id):
    """Save where and what to suggest — for everyone on the wheel. A new
    postcode is looked up right away so a typo shows up here, not later."""
    payload = request.get_json(force=True, silent=True) or {}
    with _lock:
        db = storage.load_db()
        s = settings_of(food_wheel(db, accounts.current_user(db), wheel_id))
    country = str(payload.get("country", s["country"])).upper()
    if country not in COUNTRIES:
        country = "NL"
    try:
        postcode = clean_postcode(payload.get("postcode", s["postcode"]), country) \
            if str(payload.get("postcode", s["postcode"]) or "").strip() else ""
    except ValueError as err:
        abort(400, description=str(err))
    radius = clamp_int(payload.get("radius_km", s["radius_km"]), RADIUS_MIN, RADIUS_MAX, RADIUS_DEFAULT)
    center = s["center"]
    moved = (postcode, country) != (s["postcode"], s["country"]) or radius != s["radius_km"]
    if not postcode:
        center = None
    elif moved or not center:
        try:
            center = geocode(postcode, country)
        except LookupError:
            abort(400, description="couldn't find that postcode")
        except Exception as err:  # noqa: BLE001
            app.logger.info("geocoding failed: %s", err)
            abort(502, description="couldn't look up that postcode just now — try again")
        if country == "NL":
            try:
                center["towns"] = nearby_towns(center["lat"], center["lng"], radius) or center["towns"]
            except Exception as err:  # noqa: BLE001 — the blog feeds just get fewer towns
                app.logger.info("nearby towns failed: %s", err)
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        s = settings_of(wheel)
        s.update({
            "postcode": postcode, "country": country, "radius_km": radius, "center": center,
            "max_price": clamp_int(payload.get("max_price", s["max_price"]), 1, 4, 4),
            "min_gm": clamp_int(payload.get("min_gm", s["min_gm"]), GM_MIN, GM_MAX, GM_DEFAULT),
            "selected": bool(payload.get("selected", s["selected"])),
            "blogs": bool(payload.get("blogs", s["blogs"])),
        })
        wheel["suggest"] = s
        storage.save_db(db)
        return jsonify(public_settings(s))


@app.get("/api/wheels/<wheel_id>/suggestions")
def list_suggestions(wheel_id):
    """Guide picks near the wheel's postcode, the wheel's exceptions and
    recent blog posts. Places already on the wheel are flagged, ones a
    member hid are left out."""
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        s = settings_of(wheel)
        on_wheel = {name_key(d["name"]) for d in wheel["destinations"]}
    hidden = set(s["hidden"])
    extras = [{**x, "on_wheel": name_key(x["name"]) in on_wheel} for x in s["extras"]
              if x.get("price") is None or x["price"] <= s["max_price"]]
    answer = {"settings": public_settings(s), "extras": extras, "results": [], "blogs": [],
              "sources": {}}
    c = s["center"]
    if not c:
        return jsonify(answer)
    sources = answer["sources"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        # the blogs are fetched while the guides are worked out
        blogs = pool.submit(lambda: blog_posts(towns_for(c, s["radius_km"], s["country"]))) \
            if s["blogs"] else None
        try:
            michelin = michelin_near(c["lat"], c["lng"], s["radius_km"], s["selected"])
            sources["michelin"] = True
        except Exception as err:  # noqa: BLE001
            app.logger.info("michelin data unavailable: %s", err)
            michelin, sources["michelin"] = [], False
        gm, gm_status = gm_near(c["lat"], c["lng"], s["radius_km"], s["min_gm"]) if GM_HOSTS else ([], {})
        sources["gault_millau"] = gm_status
        results = merge(michelin, gm, s["max_price"])
        answer["results"] = [{**r, "on_wheel": r["key"] in on_wheel} for r in results if r["key"] not in hidden]
        if blogs:
            try:
                posts, blog_status = blogs.result()
            except Exception as err:  # noqa: BLE001
                app.logger.info("blog lookup failed: %s", err)
                posts, blog_status = [], {}
            sources["blogs"] = blog_status
            answer["blogs"] = [p for p in posts if "blog:" + p["url"] not in hidden]
    return jsonify(answer)


@app.post("/api/wheels/<wheel_id>/suggestions/extras")
def add_extra(wheel_id):
    """An exception: a place to always suggest, guide verdict or not."""
    payload = request.get_json(force=True, silent=True)
    try:
        extra = clean_extra(payload)
    except ValueError as err:
        abort(400, description=str(err))
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        s = settings_of(wheel)
        if any(name_key(x["name"]) == name_key(extra["name"]) for x in s["extras"]):
            abort(409, description="that one is already on the list")
        if len(s["extras"]) >= MAX_EXTRAS:
            abort(400, description="that's a long list already — remove one first")
        s["extras"].append(extra)
        wheel["suggest"] = s
        storage.save_db(db)
        return jsonify(public_settings(s)), 201


@app.delete("/api/wheels/<wheel_id>/suggestions/extras/<extra_id>")
def delete_extra(wheel_id, extra_id):
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        s = settings_of(wheel)
        s["extras"] = [x for x in s["extras"] if x["id"] != extra_id]
        wheel["suggest"] = s
        storage.save_db(db)
        return jsonify(public_settings(s))


@app.post("/api/wheels/<wheel_id>/suggestions/hide")
def hide_suggestion(wheel_id):
    """Stop suggesting this one (a guide pick by name, a blog post by
    link) — for everyone on the wheel."""
    key = str((request.get_json(force=True, silent=True) or {}).get("key", "")).strip()[:420]
    if not key:
        abort(400, description="nothing to hide")
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        s = settings_of(wheel)
        if key not in s["hidden"]:
            s["hidden"] = (s["hidden"] + [key])[-MAX_HIDDEN:]
        wheel["suggest"] = s
        storage.save_db(db)
        return jsonify(public_settings(s))


@app.delete("/api/wheels/<wheel_id>/suggestions/hidden")
def unhide_all(wheel_id):
    with _lock:
        db = storage.load_db()
        wheel = food_wheel(db, accounts.current_user(db), wheel_id)
        s = settings_of(wheel)
        s["hidden"] = []
        wheel["suggest"] = s
        storage.save_db(db)
        return jsonify(public_settings(s))
