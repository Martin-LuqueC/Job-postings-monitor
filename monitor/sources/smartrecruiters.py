"""SmartRecruiters public Posting API. Docs: https://developers.smartrecruiters.com/docs/posting-api

companies.yaml:  {name: ServiceNow, ats: smartrecruiters, board: ServiceNow}
"""

from ..models import Job

API = "https://api.smartrecruiters.com/v1/companies"
PAGE = 100


def search(company, ctx):
    board = company["board"]
    jobs, offset = [], 0
    while True:
        data = ctx.http.get_json(f"{API}/{board}/postings", params={"limit": PAGE, "offset": offset})
        content = data.get("content", [])
        for j in content:
            loc = j.get("location") or {}
            country = (loc.get("country") or "").lower()
            location = loc.get("fullLocation") or ", ".join(
                x for x in (loc.get("city"), loc.get("region"), country.upper()) if x)
            if loc.get("remote"):
                location += " (Remote)"
            jobs.append(Job(
                company=company["name"], source="smartrecruiters", job_id=str(j["id"]),
                title=j.get("name", ""),
                location=location,
                url=f"https://jobs.smartrecruiters.com/{board}/{j['id']}",
                posted=(j.get("releasedDate") or "")[:10],
                us_hint=(country == "us") if country else None,
                extra={"ref": j.get("ref")},
            ))
        offset += PAGE
        if not content or offset >= data.get("totalFound", 0):
            break
    return jobs


def details(job, company, ctx):
    data = ctx.http.get_json(job.extra["ref"])
    sections = ((data.get("jobAd") or {}).get("sections") or {})
    job.description = "\n".join((s or {}).get("text", "") for s in sections.values())
