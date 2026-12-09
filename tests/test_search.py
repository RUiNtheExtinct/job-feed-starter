"""Extra tests for the backend track (the original tests/test_feed.py is unchanged)."""
import pytest

from jobfeed.feed import canonical_url, dedupe, fresher_feed, is_fresher, load, search

JOBS = load()


def test_real_duplicates_only_differ_by_tracking_param():
    # 25 posts are re-listed with ?utm_source=feed; nothing else should be dropped.
    assert len(dedupe(JOBS)) == 300


def test_same_company_title_city_but_different_post_is_kept():
    a = {"company": "Kite Finance", "title": "Graphic Designer Intern", "city": "New Delhi", "url": "https://x/5", "experience": "3-5 years"}
    b = {"company": "Kite Finance", "title": "Graphic Designer Intern", "city": "Delhi", "url": "https://x/24", "experience": "Fresher"}
    assert len(fresher_feed([a, b])) == 1  # the fresher post survives even though the senior one came first


def test_canonical_url_keeps_real_params():
    assert canonical_url("https://X/1/?utm_source=feed&id=7#top") == "https://x/1?id=7"


def test_feed_has_only_freshers_and_clean_cities():
    feed = fresher_feed(JOBS)
    assert feed and all(is_fresher(j) for j in feed)
    assert not {j["city"] for j in feed} & {"bangalore", "PUNE", "Gurgaon", "Delhi", "Navi Mumbai"}


def test_search_city_alias_and_query_case_insensitive():
    res = search(JOBS, city="bangalore", role_contains="ANALYST")
    assert res and all(j["city"] == "Bengaluru" and "analyst" in j["title"].lower() for j in res)


def test_search_sorted_newest_first():
    dates = [j["posted_on"] for j in search(JOBS)]
    assert dates == sorted(dates, reverse=True)


def test_search_fresher_only_false_includes_senior_posts():
    assert len(search(JOBS, fresher_only=False)) > len(search(JOBS))


def test_search_no_match_is_empty_list():
    assert search(JOBS, city="Atlantis") == []


def test_search_does_not_mutate_input():
    before = [dict(j) for j in JOBS]
    search(JOBS, city="pune", role_contains="analyst")
    assert JOBS == before


def test_http_endpoint():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from app import app

    r = TestClient(app).get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert r.status_code == 200
    body = r.json()
    assert body == search(JOBS, city="Pune", role_contains="analyst")
    assert all(j["city"] == "Pune" for j in body)


def test_http_cities_and_home_page():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from app import app

    c = TestClient(app)
    cities = c.get("/cities").json()
    assert cities == sorted(cities) and "Bengaluru" in cities and "bangalore" not in cities
    home = c.get("/")
    assert home.status_code == 200 and "text/html" in home.headers["content-type"]


def test_http_stats_counts_add_up():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from app import app

    s = TestClient(app).get("/stats").json()
    assert s["total"] == len(fresher_feed(JOBS)) == sum(c["count"] for c in s["cities"])
    counts = [c["count"] for c in s["cities"]]
    assert counts == sorted(counts, reverse=True)
