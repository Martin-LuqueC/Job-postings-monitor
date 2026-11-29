"""Ashby public Job Postings API. Docs: https://developers.ashbyhq.com/docs/public-job-posting-api

companies.yaml:  {name: Snowflake, ats: ashby, board: snowflake}
"""

from ..models import Job
from .base import short_locations

_US_NAMES = {"united states", "united states of america", "usa", "us"}


def _country(place: dict) -> str:
    return (((place or {}).get("address") or {}).get("postalAddress") or {}).get("addressCountry", "") or ""


def search(company, ctx):
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company['board']}"
    data = ctx.http.get_json(url)
    jobs = []
    for j in data.get("jobs", []):
        if j.get("isListed") is False:
            continue
        places = [j] + list(j.get("secondaryLocations") or [])
        names = [p.get("location", "") for p in places]
        countries = [_country(p).lower() for p in places]
        if any(c in _US_NAMES for c in countries):
            us_hint = True
        elif countries and all(countries):
            us_hint = False
        else:
            us_hint = None
        jobs.append(Job(
            company=company["name"], source="ashby", job_id=j["id"],
            title=j.get("title", ""),
            location=short_locations(names),
            url=j.get("jobUrl") or j.get("applyUrl", ""),
            posted=(j.get("publishedAt") or "")[:10],
            description=j.get("descriptionPlain") or j.get("descriptionHtml", ""),
            us_hint=us_hint,
        ))
    return jobs
