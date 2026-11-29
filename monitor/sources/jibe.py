"""Jibe (iCIMS) career sites with a public search feed, such as careers.amd.com.

companies.yaml:  {name: AMD, ats: jibe, host: careers.amd.com}
"""

from ..models import Job
from .base import keyword_search

PAGE = 100


def search(company, ctx):
    host = company["host"]

    def fetch_page(term, offset):
        params = {"keywords": term, "page": offset // PAGE + 1, "limit": PAGE}
        data = ctx.http.get_json(f"https://{host}/api/jobs", params=params)
        page = []
        for item in data.get("jobs", []):
            j = item.get("data", item)
            country = j.get("country_code") or ""
            location = ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
            page.append(Job(
                company=company["name"], source="jibe", job_id=str(j.get("req_id") or j.get("slug")),
                title=j.get("title", ""),
                location=location or j.get("location_name", ""),
                url=f"https://{host}/careers-home/jobs/{j.get('slug')}",
                posted=(j.get("posted_date") or "")[:10],
                description="\n".join(j.get(k) or "" for k in ("description", "responsibilities", "qualifications")),
                us_hint=(country == "US") if country else None,
            ))
        return page, data.get("totalCount")

    return keyword_search(ctx, fetch_page, PAGE)
