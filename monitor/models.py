"""The shape of one job posting, shared by every part of the program."""

from dataclasses import dataclass, field


@dataclass
class Job:
    company: str          # e.g. "Stripe"
    source: str           # job system it came from, e.g. "greenhouse"
    job_id: str           # the ID the job system gives this posting
    title: str            # e.g. "Senior Financial Analyst, FP&A"
    location: str         # e.g. "New York, NY" or "Remote - US"
    url: str              # direct link to apply
    posted: str = ""      # publication date (YYYY-MM-DD) if the source gives one
    description: str = "" # full job description text (used to read years of experience)
    years_required: int | None = None  # filled in by the experience filter
    # True/False when the job system says outright whether the job is in the US,
    # None when we have to guess from the location text
    us_hint: bool | None = None
    # Extra data a job system needs to look up the job's full details later
    extra: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        """Unique, permanent identifier used to remember jobs already sent."""
        return f"{self.source}:{self.company}:{self.job_id}"
