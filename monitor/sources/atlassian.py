"""Atlassian's own public job list (the feed behind atlassian.com/company/careers).

companies.yaml:  {name: Atlassian, ats: atlassian}
"""

from ..models import Job
from .base import short_locations

URL = "https://www.atlassian.com/endpoint/careers/listings"


def search(company, ctx):
    jobs = []
    for j in ctx.http.get_json(URL):
        jobs.append(Job(
            company=company["name"], source="atlassian", job_id=str(j["id"]),
            title=j.get("title", ""),
            location=short_locations(j.get("locations") or []),
            url=(j.get("portalJobPost") or {}).get("portalUrl") or j.get("applyUrl", ""),
            description="\n".join(j.get(k) or "" for k in ("overview", "responsibilities", "qualifications")),
        ))
    return jobs
