"""Greenhouse public Job Board API. Docs: https://developers.greenhouse.io/job-board.html

companies.yaml:  {name: Stripe, ats: greenhouse, board: stripe}
"""

from ..models import Job
from .base import short_locations


def search(company, ctx):
    url = f"https://boards-api.greenhouse.io/v1/boards/{company['board']}/jobs"
    data = ctx.http.get_json(url, params={"content": "true"})
    jobs = []
    for j in data.get("jobs", []):
        location = (j.get("location") or {}).get("name", "")
        offices = [o.get("location") or o.get("name") or "" for o in j.get("offices", [])]
        jobs.append(Job(
            company=company["name"], source="greenhouse", job_id=str(j["id"]),
            title=j.get("title", ""),
            location=location or short_locations(offices),
            url=j.get("absolute_url", ""),
            posted=(j.get("first_published") or j.get("updated_at") or "")[:10],
            description=j.get("content", ""),
        ))
    return jobs
