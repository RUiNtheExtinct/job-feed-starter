"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, os, re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DEFAULT_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.json")

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

# Query params that only track where a click came from; they never change which post a URL points to.
TRACKING_PARAMS = {"gclid", "fbclid", "msclkid", "ref", "ref_src"}


def load(path=DEFAULT_DATA):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    c = " ".join(city.split())  # trim + collapse inner whitespace
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1


def canonical_url(url):
    """Lower-case scheme/host, drop the fragment, trailing slash and tracking params (utm_*, gclid, ...)."""
    if not url:
        return ""
    p = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), urlencode(query), ""))


def _dedupe_key(job):
    # Same company + title + city, ignoring case/aliases, AND the same post URL once tracking params are gone.
    # The URL is part of the key on purpose: the data has many different posts (different URL, date and
    # experience) that share company + title + city, and a looser key would drop real fresher posts.
    return (
        " ".join(job["company"].split()).casefold(),
        " ".join(job["title"].split()).casefold(),
        normalize_city(job["city"]),
        canonical_url(job.get("url", "")),
    )


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city + URL, ignoring case and tracking params).
    Keeps the first copy."""
    seen, out = set(), []
    for j in jobs:
        k = _dedupe_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter the cleaned feed.

    city:          match after alias/case normalisation ("bangalore" finds Bengaluru). None/"" = any city.
    role_contains: case-insensitive substring of the title. None/"" = any role.
    fresher_only:  True = only posts that accept 0-1 years.
    Returns new dicts (city normalised), newest `posted_on` first; ties keep input order.
    """
    if fresher_only:
        results = fresher_feed(jobs)
    else:
        results = [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)]
    if city and city.strip():
        want = normalize_city(city)
        results = [j for j in results if j["city"] == want]
    if role_contains and role_contains.strip():
        needle = " ".join(role_contains.split()).casefold()
        results = [j for j in results if needle in " ".join(j["title"].split()).casefold()]
    # ISO dates (YYYY-MM-DD) sort correctly as strings; sort is stable so ties stay in input order.
    return sorted(results, key=lambda j: j.get("posted_on") or "", reverse=True)
