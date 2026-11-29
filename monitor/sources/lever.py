"""Lever public Postings API. Docs: https://github.com/lever/postings-api

companies.yaml:  {name: Spotify, ats: lever, board: spotify}
"""

from ..models import Job
from .base import from_timestamp, short_locations


def search(company, ctx):
    url = f"https://api.lever.co/v0/postings/{company['board']}"
    data = ctx.http.get_json(url, params={"mode": "json"})
    jobs = []
    for j in data:
        cats = j.get("categories") or {}
        locations = cats.get("allLocations") or [cats.get("location", "")]
        parts = [j.get("descriptionPlain", "")]
        parts += [f"{l.get('text', '')} {l.get('content', '')}" for l in j.get("lists", [])]
        parts.append(j.get("additionalPlain", ""))
        country = j.get("country")
        jobs.append(Job(
            company=company["name"], source="lever", job_id=j["id"],
            title=j.get("text", ""),
            location=short_locations(locations),
            url=j.get("hostedUrl", ""),
            posted=from_timestamp(j.get("createdAt")),
            description="\n".join(parts),
            us_hint=(country == "US") if country else None,
        ))
    return jobs
