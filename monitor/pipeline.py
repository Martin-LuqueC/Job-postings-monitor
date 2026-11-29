"""Goes company by company: fetch jobs, filter them and collect the new ones."""

from dataclasses import dataclass, field

from .filters import TitleFilter, is_too_old, is_us_job, passes_experience, years_required
from .http import PoliteSession
from .models import Job
from .sources import FETCHERS
from .sources.base import Context


@dataclass
class CompanyResult:
    name: str
    ats: str
    status: str = "ok"          # ok | unsupported | error
    note: str = ""              # reason when unsupported or error
    finance_us: int = 0         # finance titles in the US found today (new or not)
    already_sent: int = 0       # of those, how many were emailed before
    too_senior: int = 0         # dropped because they ask for too many years
    too_old: int = 0            # dropped because they were published too long ago
    new_jobs: list[Job] = field(default_factory=list)


def build_context(settings: dict) -> Context:
    tf = settings["title_filters"]
    http_cfg = settings.get("http", {})
    search = settings.get("search", {})
    return Context(
        http=PoliteSession(http_cfg.get("delay_seconds", 1.5), http_cfg.get("timeout_seconds", 30)),
        title_filter=TitleFilter(tf["include"], tf["exclude"]),
        search_terms=search.get("terms") or tf["include"],
        max_pages=search.get("max_pages_per_term", 3),
    )


def check_company(company: dict, ctx: Context, settings: dict, seen: dict) -> CompanyResult:
    ats = company.get("ats", "pending")
    result = CompanyResult(company["name"], ats)
    module = FETCHERS.get(ats)
    if module is None:
        result.status = "unsupported"
        result.note = company.get("note", "Not researched yet" if ats == "pending" else "")
        return result

    exp = settings.get("experience", {})
    max_years = exp.get("max_years_required", 10)
    keep_unknown = exp.get("keep_if_not_stated", True)
    us_only = settings.get("location", {}).get("us_only", True)
    max_age = (settings.get("age") or {}).get("max_age_days", 0)

    try:
        candidates = module.search(company, ctx)
    except Exception as e:  # the site failed: report it and move on
        result.status = "error"
        result.note = f"{type(e).__name__}: {e}"[:160]
        return result

    for job in candidates:
        if not ctx.title_filter.matches(job.title):
            continue
        if us_only and not is_us_job(job):
            continue
        if job.key in seen:
            result.finance_us += 1
            result.already_sent += 1
            continue
        if is_too_old(job.posted, max_age):  # checked early to skip needless requests
            result.finance_us += 1
            result.too_old += 1
            continue
        if hasattr(module, "details") and not job.description:
            try:
                module.details(job, company, ctx)
            except Exception:
                pass  # keep the job even if its details could not be read
            if us_only and not is_us_job(job):  # details may reveal it is outside the US
                continue
        result.finance_us += 1
        if is_too_old(job.posted, max_age):  # some sites only give the date in the details
            result.too_old += 1
            continue
        job.years_required = years_required(job.description)
        if not passes_experience(job.years_required, max_years, keep_unknown):
            result.too_senior += 1
            continue
        result.new_jobs.append(job)
    return result


def run(companies: list[dict], settings: dict, seen: dict, progress=print) -> list[CompanyResult]:
    ctx = build_context(settings)
    results = []
    for i, company in enumerate(companies, 1):
        r = check_company(company, ctx, settings, seen)
        progress(f"[{i}/{len(companies)}] {r.name}: {r.status}"
                 + (f", {len(r.new_jobs)} new" if r.status == "ok" else f" ({r.note})"))
        results.append(r)
    return results
