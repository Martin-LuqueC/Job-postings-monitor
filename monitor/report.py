"""Summary of a run: printed on screen and saved to reports/last_run.md."""

from datetime import datetime

from .config import ROOT


def summary_table(results) -> str:
    lines = [
        "| Company | System | Status | Finance jobs in US | Too old | Too senior | New |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        status = {"ok": "works", "unsupported": "not supported", "error": "error"}[r.status]
        if r.note:
            status += f" ({r.note})"
        if r.status == "ok":
            lines.append(f"| {r.name} | {r.ats} | {status} | {r.finance_us} | {r.too_old} "
                         f"| {r.too_senior} | {len(r.new_jobs)} |")
        else:
            lines.append(f"| {r.name} | {r.ats} | {status} | - | - | - | - |")
    return "\n".join(lines)


def jobs_listing(results) -> str:
    out = []
    for r in results:
        if not r.new_jobs:
            continue
        out.append(f"\n## {r.name} ({len(r.new_jobs)})")
        for j in sorted(r.new_jobs, key=lambda j: j.posted or "", reverse=True):
            years = f"{j.years_required}+ yrs" if j.years_required else "yrs not stated"
            out.append(f"- {j.title} | {j.location} | posted {j.posted or 'n/a'} | {years}\n  {j.url}")
    return "\n".join(out)


def save_report(results) -> str:
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / "last_run.md"
    text = (f"# Run of {datetime.now():%Y-%m-%d %H:%M}\n\n"
            + summary_table(results) + "\n\n# New jobs\n" + jobs_listing(results) + "\n")
    path.write_text(text, encoding="utf-8")
    return str(path)
