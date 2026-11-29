"""Eightfold career sites (used by Microsoft, Netflix, Qualcomm and others).

Eightfold has two versions of its public search feed. companies.yaml says which one:
  {name: Netflix, ats: eightfold, host: explore.jobs.netflix.net, domain: netflix.com, api: v2}
  {name: Microsoft, ats: eightfold, host: apply.careers.microsoft.com, domain: microsoft.com, api: pcsx}
"""

from ..models import Job
from .base import from_timestamp, keyword_search, short_locations

PAGE = 10


def search(company, ctx):
    host, domain = company["host"], company["domain"]
    pcsx = company.get("api") == "pcsx"

    def fetch_page(term, offset):
        params = {"domain": domain, "start": offset, "query": term, "location": "United States"}
        if pcsx:
            data = ctx.http.get_json(f"https://{host}/api/pcsx/search", params=params).get("data") or {}
            items, total = data.get("positions", []), data.get("count")
        else:
            params["num"] = PAGE
            data = ctx.http.get_json(f"https://{host}/api/apply/v2/jobs", params=params)
            items, total = data.get("positions", []), data.get("count")
        page = []
        for p in items:
            if pcsx:
                locations = p.get("standardizedLocations") or p.get("locations") or []
                url = f"https://{host}{p.get('positionUrl', '')}"
                posted = from_timestamp(p.get("postedTs") or p.get("creationTs"))
            else:
                locations = p.get("locations") or [p.get("location", "")]
                url = p.get("canonicalPositionUrl") or f"https://{host}/careers/job/{p['id']}"
                posted = from_timestamp(p.get("t_create"))
            page.append(Job(
                company=company["name"], source="eightfold", job_id=str(p["id"]),
                title=p.get("name", ""), location=short_locations(locations),
                url=url, posted=posted,
            ))
        return page, total

    return keyword_search(ctx, fetch_page, PAGE)


def details(job, company, ctx):
    host, domain = company["host"], company["domain"]
    if company.get("api") == "pcsx":
        data = ctx.http.get_json(f"https://{host}/api/pcsx/position_details",
                                 params={"domain": domain, "position_id": job.job_id}).get("data") or {}
        job.description = data.get("jobDescription", "")
        job.url = data.get("publicUrl") or job.url
    else:
        data = ctx.http.get_json(f"https://{host}/api/apply/v2/jobs/{job.job_id}", params={"domain": domain})
        job.description = data.get("job_description", "")
