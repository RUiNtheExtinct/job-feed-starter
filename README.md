# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed,
and `app.py` serves it over HTTP (backend track). See `ISSUE.md` for the task and `NOTES.md` for what changed.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest -q                      # 15 tests (3 original + 12 new)
uvicorn app:app --reload       # page: http://127.0.0.1:8000/   API: /jobs?city=Pune&q=analyst
```

## API

`GET /` is a small mobile page (city filter + search) built on the endpoints below. `GET /cities` lists cities with fresher posts; `GET /stats` gives fresher counts per city.


`GET /jobs` returns a JSON list of posts, newest `posted_on` first.

| param          | default | meaning                                                        |
|----------------|---------|----------------------------------------------------------------|
| `city`         | any     | city or alias, case-insensitive (`bangalore` → Bengaluru)      |
| `q`            | any     | case-insensitive text in the job title                         |
| `fresher_only` | `true`  | only posts that accept 0–1 years of experience                 |

Interactive docs at `/docs`. Deploys to Vercel as-is (FastAPI `app` in `app.py`, deps in `requirements.txt`).

All 325 listings are fictional; their links point to `jobs.example.com`, a reserved placeholder domain (RFC 2606).
