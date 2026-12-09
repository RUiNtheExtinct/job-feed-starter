"""HTTP API for the job feed.  Run locally:  uvicorn app:app --reload

GET /                                    -> small mobile page (city filter + search) that uses the API below
GET /jobs?city=Pune&q=analyst            -> fresher posts in Pune whose title contains "analyst", newest first
GET /jobs?fresher_only=false             -> all (deduped) posts
GET /cities                              -> cities that have at least one fresher post
GET /stats                               -> fresher totals per city (used by the page header)
"""
import os
from collections import Counter
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from jobfeed.feed import fresher_feed, load, search

HERE = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Fresher job feed")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])

JOBS = load()  # 325 posts, read once per process
FRESHER = fresher_feed(JOBS)
CITIES = sorted({j["city"] for j in FRESHER})


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(os.path.join(HERE, "static", "index.html"))


@app.get("/jobs")
def jobs(
    city: Optional[str] = Query(None, description="City name or alias, e.g. Pune, bangalore"),
    q: Optional[str] = Query(None, description="Case-insensitive text to find in the job title"),
    fresher_only: bool = Query(True, description="Only posts that accept 0-1 years of experience"),
):
    return search(JOBS, city=city, role_contains=q, fresher_only=fresher_only)


@app.get("/cities")
def cities():
    return CITIES


@app.get("/stats")
def stats():
    counts = Counter(j["city"] for j in FRESHER)
    return {
        "total": len(FRESHER),
        "cities": [{"city": c, "count": n} for c, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))],
        "latest_post": max((j["posted_on"] for j in FRESHER), default=None),
    }
