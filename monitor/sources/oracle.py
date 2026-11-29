"""Oracle Recruiting Cloud career sites (used by JPMorgan Chase, Dell, TI, American Express).

companies.yaml:  {name: JPMorgan Chase, ats: oracle, host: jpmc.fa.oraclecloud.com, site: CX_1001}
"host" and "site" come from the job site address:
    https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001
"""

from ..models import Job
from .base import keyword_search, short_locations

PAGE = 25


def search(company, ctx):
    host, site = company["host"], company["site"]
    api = f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    public = company.get("public_host", host)

    def fetch_page(term, offset):
        params = {
            "onlyData": "true",
            "expand": "requisitionList.secondaryLocations",
            "finder": f"findReqs;siteNumber={site},keyword={term},limit={PAGE},offset={offset}",
        }
        items = ctx.http.get_json(api, params=params).get("items") or [{}]
        block = items[0]
        page = []
        for r in block.get("requisitionList", []):
            seconds = r.get("secondaryLocations") or []
            countries = [r.get("PrimaryLocationCountry")] + [s.get("CountryCode") for s in seconds]
            countries = [c for c in countries if c]
            page.append(Job(
                company=company["name"], source="oracle", job_id=str(r["Id"]),
                title=r.get("Title", ""),
                location=short_locations([r.get("PrimaryLocation", "")] + [s.get("Name", "") for s in seconds]),
                url=f"https://{public}/hcmUI/CandidateExperience/en/sites/{site}/job/{r['Id']}",
                posted=r.get("PostedDate", "") or "",
                us_hint=("US" in countries) if countries else None,
            ))
        return page, block.get("TotalJobsCount")

    return keyword_search(ctx, fetch_page, PAGE)


def details(job, company, ctx):
    host, site = company["host"], company["site"]
    url = f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails"
    params = {"onlyData": "true", "expand": "all", "finder": f'ById;Id="{job.job_id}",siteNumber={site}'}
    items = ctx.http.get_json(url, params=params).get("items") or [{}]
    d = items[0]
    job.description = "\n".join(d.get(k) or "" for k in (
        "ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr"))
