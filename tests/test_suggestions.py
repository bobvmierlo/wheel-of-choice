"""Restaurant suggestions: guides, blogs and the wheel's exceptions.

Every outside call is faked — these tests never touch the network."""
import pytest

from conftest import register, make_restaurant_wheel, make_travel_wheel
from wheelapp import suggestions as sg

CENTER = {"lat": 51.4412, "lng": 5.4797, "label": "Stationsplein, 5611AB Eindhoven",
          "town": "Eindhoven", "towns": [{"name": "Eindhoven", "km": 0}]}

MICHELIN_CSV = (
    "Name,Address,Location,Price,Cuisine,Longitude,Latitude,PhoneNumber,Url,WebsiteUrl,Award,GreenStar,FacilitiesAndServices,Description\n"
    'Wiesen,"Kleine Berg 1, Eindhoven","Eindhoven, Netherlands",$$$,Modern Cuisine,5.4752,51.4378,,'
    "https://guide.michelin.com/x/wiesen,https://wiesen.example,1 Star,0,,\n"
    'Lucie,"Markt 2, Eindhoven","Eindhoven, Netherlands",$$,Spanish,5.4790,51.4390,,'
    "https://guide.michelin.com/x/lucie,,Bib Gourmand,0,,\n"
    'Plain,"Elsewhere 3, Eindhoven","Eindhoven, Netherlands",$$,Dutch,5.4800,51.4400,,'
    "https://guide.michelin.com/x/plain,,Selected Restaurants,0,,\n"
    'Far Away,"Damrak 1, Amsterdam","Amsterdam, Netherlands",$$$$,Creative,4.89,52.37,,'
    "https://guide.michelin.com/x/far,,2 Stars,1,,\n"
    'Broken,"x","y",$$,x,notanumber,51.4,,,,1 Star,0,,\n'
).encode()

FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Nieuwe pop-up in de tuin</title><link>https://blog.example/popup</link>
<pubDate>Mon, 02 Nov 2026 10:00:00 +0000</pubDate>
<category><![CDATA[Eten & drinken]]></category><category><![CDATA[Eindhoven]]></category>
<description><![CDATA[<p>Diner tussen de tomaten.</p> The post Nieuwe pop-up appeared first on Blog.]]></description></item>
<item><title>Leukste musea</title><link>https://blog.example/musea</link>
<pubDate>Mon, 02 Nov 2026 10:00:00 +0000</pubDate>
<category><![CDATA[Kunst]]></category><category><![CDATA[Eindhoven]]></category></item>
<item><title>Pop-up in Groningen</title><link>https://blog.example/groningen</link>
<pubDate>Mon, 02 Nov 2026 10:00:00 +0000</pubDate>
<category><![CDATA[pop-up]]></category><category><![CDATA[Groningen]]></category></item>
</channel></rss>"""


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """No network: postcodes, guides and feeds all come from here."""
    sg._cache.clear()
    monkeypatch.setattr(sg, "MICHELIN_FILE", tmp_path / "michelin.json")
    monkeypatch.setattr(sg, "geocode", lambda pc, country: dict(CENTER))
    monkeypatch.setattr(sg, "nearby_towns", lambda lat, lng, r: [
        {"name": "Eindhoven", "km": 0}, {"name": "Son en Breugel", "km": 5}])
    calls = {"gm": 0, "feeds": []}

    def fake_get(url, accept="*/*", max_bytes=0, timeout=0):
        if "michelin" in url or url.endswith(".csv"):
            return MICHELIN_CSV
        calls["feeds"].append(url)
        if "eindhoven" in url:
            return FEED
        raise OSError("404")

    def fake_gm(host, lat, lng, radius_km, min_score, price=None):
        calls["gm"] += 1
        rows = {
            None: [{"id": "h#1", "name": "Wiesen", "lat": 51.4379, "lng": 5.4753, "score": 16.5,
                    "url": "https://gm.example/wiesen"},
                   {"id": "h#2", "name": "Mei Wah", "lat": 51.45, "lng": 5.48, "score": 15.0,
                    "url": "https://gm.example/meiwah"},
                   {"id": "h#3", "name": "Pricey", "lat": 51.45, "lng": 5.49, "score": 17.0,
                    "url": "https://gm.example/pricey"}],
            2: [{"id": "h#2", "name": "Mei Wah", "lat": 51.45, "lng": 5.48, "score": 15.0, "url": ""}],
            3: [{"id": "h#1", "name": "Wiesen", "lat": 51.4379, "lng": 5.4753, "score": 16.5, "url": ""},
                {"id": "h#3", "name": "Pricey", "lat": 51.45, "lng": 5.49, "score": 17.0, "url": ""}],
        }
        return rows.get(price, [])

    monkeypatch.setattr(sg, "_http_get", fake_get)
    monkeypatch.setattr(sg, "gm_query", fake_gm)
    monkeypatch.setattr(sg, "GM_HOSTS", ["https://gm.example"])
    return calls


def setup_wheel(client, **settings):
    s = register(client, "Alice")
    wid, _ = make_restaurant_wheel(s)
    if settings:
        r = s.put(f"/api/wheels/{wid}/suggestions/settings", json=settings)
        assert r.status_code == 200, r.get_json()
    return s, wid


# ── Settings ─────────────────────────────────────────────────────────
def test_settings_default_and_save(client):
    s, wid = setup_wheel(client)
    view = s.get(f"/api/wheels/{wid}/suggestions/settings").get_json()
    assert view["postcode"] == "" and view["center"] is None and view["radius_km"] == 25
    r = s.put(f"/api/wheels/{wid}/suggestions/settings",
              json={"postcode": "5611 ab", "radius_km": 999, "max_price": 2, "min_gm": 3})
    view = r.get_json()
    assert view["postcode"] == "5611AB"
    assert view["radius_km"] == sg.RADIUS_MAX and view["max_price"] == 2 and view["min_gm"] == sg.GM_MIN
    assert view["center"]["label"].startswith("Stationsplein")
    assert [t["name"] for t in view["center"]["towns"]] == ["Eindhoven", "Son en Breugel"]


def test_bad_postcode_is_refused(client):
    s, wid = setup_wheel(client)
    r = s.put(f"/api/wheels/{wid}/suggestions/settings", json={"postcode": "hello"})
    assert r.status_code == 400
    assert "postcode" in r.get_json()["error"]


def test_unknown_postcode(client, monkeypatch):
    s, wid = setup_wheel(client)

    def nowhere(pc, country):
        raise LookupError(pc)
    monkeypatch.setattr(sg, "geocode", nowhere)
    r = s.put(f"/api/wheels/{wid}/suggestions/settings", json={"postcode": "9999ZZ"})
    assert r.status_code == 400


def test_settings_are_shared_by_the_wheel(client):
    s, wid = setup_wheel(client, postcode="5611AB")
    code = s.get("/api/me").get_json()["wheels"][0]["code"]
    bob = register(client, "Bob", code=code)
    assert bob.get(f"/api/wheels/{wid}/suggestions/settings").get_json()["postcode"] == "5611AB"


def test_only_restaurant_wheels(client):
    s = register(client, "Alice")
    wid, _ = make_travel_wheel(s)
    assert s.get(f"/api/wheels/{wid}/suggestions").status_code == 400


# ── The suggestions themselves ───────────────────────────────────────
def test_no_postcode_means_only_exceptions(client):
    s, wid = setup_wheel(client)
    body = s.get(f"/api/wheels/{wid}/suggestions").get_json()
    assert body["results"] == [] and body["blogs"] == [] and body["extras"] == []


def test_guides_are_merged_ranked_and_filtered(client):
    s, wid = setup_wheel(client, postcode="5611AB", radius_km=10)
    body = s.get(f"/api/wheels/{wid}/suggestions").get_json()
    names = [r["name"] for r in body["results"]]
    # Wiesen is in both guides → one entry with both badges, ranked first;
    # Far Away (Amsterdam) is out of range; "selected" and Broken are skipped
    assert names[0] == "Wiesen"
    assert names.count("Wiesen") == 1
    wiesen = body["results"][0]
    assert wiesen["michelin"]["award"] == "1star" and wiesen["gault_millau"]["score"] == 16.5
    assert wiesen["price"] == 3
    assert "Far Away" not in names and "Plain" not in names and "Broken" not in names
    assert {"Lucie", "Mei Wah", "Pricey"} <= set(names)
    assert next(r for r in body["results"] if r["name"] == "Mei Wah")["price"] == 2
    assert body["sources"]["michelin"] is True
    assert body["sources"]["gault_millau"] == {"https://gm.example": True}


def test_budget_and_selected_filters(client):
    s, wid = setup_wheel(client, postcode="5611AB", max_price=2, selected=True)
    names = [r["name"] for r in s.get(f"/api/wheels/{wid}/suggestions").get_json()["results"]]
    assert "Wiesen" not in names and "Pricey" not in names  # €€€
    assert {"Lucie", "Mei Wah", "Plain"} <= set(names)


def test_guide_lookups_are_cached(client, offline):
    s, wid = setup_wheel(client, postcode="5611AB")
    s.get(f"/api/wheels/{wid}/suggestions")
    first = offline["gm"]
    s.get(f"/api/wheels/{wid}/suggestions")
    assert offline["gm"] == first == 4  # one per price level + one without


def test_entries_already_on_the_wheel_are_flagged(client):
    s, wid = setup_wheel(client, postcode="5611AB")
    s.post(f"/api/wheels/{wid}/destinations", json={"name": "wiesen"})
    res = s.get(f"/api/wheels/{wid}/suggestions").get_json()["results"]
    assert next(r for r in res if r["name"] == "Wiesen")["on_wheel"] is True


def test_hide_and_unhide(client):
    s, wid = setup_wheel(client, postcode="5611AB")
    res = s.get(f"/api/wheels/{wid}/suggestions").get_json()["results"]
    key = next(r["key"] for r in res if r["name"] == "Lucie")
    assert s.post(f"/api/wheels/{wid}/suggestions/hide", json={"key": key}).get_json()["hidden_count"] == 1
    names = [r["name"] for r in s.get(f"/api/wheels/{wid}/suggestions").get_json()["results"]]
    assert "Lucie" not in names
    s.delete(f"/api/wheels/{wid}/suggestions/hidden")
    names = [r["name"] for r in s.get(f"/api/wheels/{wid}/suggestions").get_json()["results"]]
    assert "Lucie" in names


def test_a_source_that_is_down_drops_out(client, monkeypatch):
    s, wid = setup_wheel(client, postcode="5611AB")

    def down(*a, **k):
        raise OSError("boom")
    monkeypatch.setattr(sg, "gm_query", down)
    body = s.get(f"/api/wheels/{wid}/suggestions").get_json()
    assert body["sources"]["gault_millau"] == {"https://gm.example": False}
    assert "Wiesen" in [r["name"] for r in body["results"]]  # MICHELIN still answers


# ── Blogs ────────────────────────────────────────────────────────────
def test_blog_posts_about_nearby_towns(client, offline):
    s, wid = setup_wheel(client, postcode="5611AB")
    blogs = s.get(f"/api/wheels/{wid}/suggestions").get_json()["blogs"]
    # only the food post about a nearby town; museums and Groningen drop out
    assert [b["title"] for b in blogs] == ["Nieuwe pop-up in de tuin"]
    assert blogs[0]["town"] == "Eindhoven" and blogs[0]["date"] == "2026-11-02"
    assert blogs[0]["summary"] == "Diner tussen de tomaten"
    assert any("son-en-breugel" in u for u in offline["feeds"])


def test_blogs_can_be_switched_off(client, offline):
    s, wid = setup_wheel(client, postcode="5611AB", blogs=False)
    assert s.get(f"/api/wheels/{wid}/suggestions").get_json()["blogs"] == []
    assert offline["feeds"] == []


def test_failed_feeds_are_not_refetched_right_away(client, offline):
    s, wid = setup_wheel(client, postcode="5611AB")
    s.get(f"/api/wheels/{wid}/suggestions")
    n = len(offline["feeds"])
    s.get(f"/api/wheels/{wid}/suggestions")
    assert len(offline["feeds"]) == n


# ── Exceptions ───────────────────────────────────────────────────────
def test_exceptions_crud(client):
    s, wid = setup_wheel(client)
    r = s.post(f"/api/wheels/{wid}/suggestions/extras",
               json={"name": "Gardining", "location": "Eindhoven", "price": 3,
                     "url": "javascript:alert(1)", "note": "zomer"})
    assert r.status_code == 201
    extra = r.get_json()["extras"][0]
    assert extra["name"] == "Gardining" and extra["url"] == "" and extra["price"] == 3
    assert s.post(f"/api/wheels/{wid}/suggestions/extras", json={"name": "gardining"}).status_code == 409
    assert s.post(f"/api/wheels/{wid}/suggestions/extras", json={"name": "  "}).status_code == 400
    # always listed, even without a postcode
    assert [x["name"] for x in s.get(f"/api/wheels/{wid}/suggestions").get_json()["extras"]] == ["Gardining"]
    r = s.delete(f"/api/wheels/{wid}/suggestions/extras/{extra['id']}")
    assert r.get_json()["extras"] == []


def test_exceptions_respect_the_budget(client):
    s, wid = setup_wheel(client, max_price=2)
    s.post(f"/api/wheels/{wid}/suggestions/extras", json={"name": "Dinner at the Zoo", "price": 4})
    s.post(f"/api/wheels/{wid}/suggestions/extras", json={"name": "Gardining"})
    names = [x["name"] for x in s.get(f"/api/wheels/{wid}/suggestions").get_json()["extras"]]
    assert names == ["Gardining"]  # unknown price stays in


def test_strangers_cannot_touch_a_wheel(client):
    s, wid = setup_wheel(client)
    eve = register(client, "Eve")
    assert eve.get(f"/api/wheels/{wid}/suggestions").status_code == 404
    assert eve.post(f"/api/wheels/{wid}/suggestions/extras", json={"name": "x"}).status_code == 404


# ── Pure helpers ─────────────────────────────────────────────────────
def test_postcodes():
    assert sg.clean_postcode(" 5611 ab ", "NL") == "5611AB"
    assert sg.clean_postcode("5611", "NL") == "5611"
    assert sg.clean_postcode("2000", "BE") == "2000"
    with pytest.raises(ValueError):
        sg.clean_postcode("ABCD", "NL")


def test_same_place():
    assert sg.same_place("gem", "gem by soenil bahadoer", 0.1)
    assert not sg.same_place("gem", "gemini", 0.1)
    assert sg.same_place("treeswijkhoeve", "treeswijkhoeve", 1.2)
    assert not sg.same_place("wiesen", "wiesen", 5)


def test_michelin_csv_price_and_awards():
    rows = sg.parse_michelin_csv(MICHELIN_CSV)
    by = {r["name"]: r for r in rows}
    assert by["Wiesen"]["award"] == "1star" and by["Wiesen"]["price"] == 3
    assert by["Far Away"]["green"] is True
    assert "Broken" not in by


# ── Picking which towns' blog feeds to read ──────────────────────────
TAG_SITEMAP = b"""<?xml version="1.0"?><urlset>
<url><loc>https://blog.example/tag/eindhoven/</loc></url>
<url><loc>https://blog.example/tag/den-bosch/</loc></url>
<url><loc>https://blog.example/tag/pizza/</loc></url>
</urlset>"""


def test_feeds_follow_the_towns_the_blogs_write_about(monkeypatch, offline):
    """From a village the nearest places are all villages: the blogs' own
    tag list steers us to the cities further out — under the name the
    blogs use ('s-Hertogenbosch is tagged den-bosch)."""
    fetched = []

    def fake_get(url, accept="*/*", max_bytes=0, timeout=0):
        fetched.append(url)
        if url.endswith("sitemap.xml"):
            return TAG_SITEMAP
        if "eindhoven" in url:
            return FEED
        raise OSError("404")

    monkeypatch.setattr(sg, "_http_get", fake_get)
    monkeypatch.setattr(sg, "BLOG_SOURCES", [
        {"name": "Blog", "town_feed": "https://blog.example/tag/{town}/feed/", "feeds": [],
         "tag_sitemap": "https://blog.example/post_tag-sitemap.xml"},
        {"name": "Other", "town_feed": "https://other.example/tag/{town}/feed/", "feeds": []},
    ])
    towns = [{"name": "Reusel", "km": 0}] + [{"name": f"Dorp {i}", "km": i} for i in range(1, 30)] + [
        {"name": "Eindhoven", "km": 30}, {"name": "'s-Hertogenbosch", "km": 40}]
    posts, status = sg.blog_posts(towns)
    feeds = sorted(u for u in fetched if u.endswith("/feed/"))
    assert feeds == [
        "https://blog.example/tag/den-bosch/feed/", "https://blog.example/tag/eindhoven/feed/",
        "https://other.example/tag/den-bosch/feed/", "https://other.example/tag/eindhoven/feed/",
        "https://other.example/tag/reusel/feed/",  # the home town always comes along
    ]
    assert [p["title"] for p in posts] == ["Nieuwe pop-up in de tuin"]
    assert status == {"Blog": True, "Other": True}


def test_without_a_tag_list_the_nearest_towns_are_read():
    towns = [{"name": f"Dorp {i}", "km": i} for i in range(20)]
    assert len(sg.pick_towns(towns, set())) == sg.MAX_BLOG_FALLBACK_TOWNS


def test_town_aliases():
    assert sg.town_slugs("'s-Hertogenbosch") == ["s-hertogenbosch", "den-bosch"]
    assert sg.town_slugs("Son en Breugel") == ["son-en-breugel"]


def test_missing_feeds_are_remembered_for_a_day(monkeypatch):
    import urllib.error
    calls = []

    def gone():
        calls.append(1)
        raise urllib.error.HTTPError("https://x", 404, "Not Found", {}, None)

    for _ in range(2):
        with pytest.raises(Exception):
            sg.cached("k404", 60, gone)
    assert len(calls) == 1
    assert sg._cache["k404"][3] == sg.MISSING_TTL


def test_towns_are_looked_up_fresh_for_saved_wheels(client, monkeypatch):
    """A wheel saved before the better town lookup still gets it."""
    s, wid = setup_wheel(client, postcode="5611AB")
    monkeypatch.setattr(sg, "nearby_towns", lambda lat, lng, r: [{"name": "Eindhoven", "km": 0}])
    center = {**CENTER, "towns": [{"name": "Somewhere", "km": 0}]}
    assert [t["name"] for t in sg.towns_for(center, 25, "NL")] == ["Eindhoven"]
    assert [t["name"] for t in sg.towns_for(center, 25, "BE")] == ["Somewhere"]
