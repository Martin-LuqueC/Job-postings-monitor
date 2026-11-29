"""Workday career sites (the public JSON feed that every Workday job site uses).

companies.yaml:  {name: PayPal, ats: workday, tenant: paypal, wd: wd1, site: jobs}
These three values come from the job site address:
    https://paypal.wd1.myworkdayjobs.com/jobs
            tenant  wd                  site
"""

import re
from datetime import date, timedelta

from ..filters import is_us_location
from ..models import Job
from .base import keyword_search

PAGE = 20


def _estimate_date(posted_on: str) -> str:
    """Turns 'Posted Today', 'Posted 3 Days Ago' or 'Posted 30+ Days Ago' into a date."""
    text = (posted_on or "").lower()
    if "today" in text:
        days = 0
    elif "yesterday" in text:
        days = 1
    else:
        m = re.search(r"(\d+)\+?\s*days?", text)
        if not m:
            return ""
        days = int(m.group(1)) + (1 if "+" in text else 0)
    return (date.today() - timedelta(days=days)).isoformat()


def _base(company):
    return f"https://{company['tenant']}.{company['wd']}.myworkdayjobs.com"


def search(company, ctx):
    api = f"{_base(company)}/wday/cxs/{company['tenant']}/{company['site']}/jobs"

    def fetch_page(term, offset):
        body = {"appliedFacets": {}, "limit": PAGE, "offset": offset, "searchText": term}
        data = ctx.http.post_json(api, json=body)
        page = []
        for j in data.get("jobPostings", []):
            path = j.get("externalPath", "")
            location = j.get("locationsText", "")
            # "3 Locations" says nothing yet; the details step will check the country
            us_hint = None if "location" in location.lower() else is_us_location(location)
            page.append(Job(
                company=company["name"], source="workday", job_id=path,
                title=j.get("title", ""), location=location,
                url=f"{_base(company)}/en-US/{company['site']}{path}",
                posted=_estimate_date(j.get("postedOn", "")),
                us_hint=us_hint, extra={"path": path},
            ))
        return page, data.get("total")

    return keyword_search(ctx, fetch_page, PAGE)


def details(job, company, ctx):
    url = f"{_base(company)}/wday/cxs/{company['tenant']}/{company['site']}{job.extra['path']}"
    info = ctx.http.get_json(url).get("jobPostingInfo", {})
    job.description = info.get("jobDescription", "")
    job.posted = info.get("startDate", "") or job.posted
    extra_places = info.get("additionalLocations") or []
    if info.get("location"):
        job.location = info["location"] + (f" (+{len(extra_places)} more)" if extra_places else "")
    country = ((info.get("country") or {}).get("descriptor") or "").lower()
    if country == "united states of america" or any(is_us_location(p) for p in extra_places):
        job.us_hint = True
    elif country:
        job.us_hint = False
