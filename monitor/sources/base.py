"""Tools shared by every job system connector."""

from dataclasses import dataclass
from datetime import datetime, timezone

from ..filters import TitleFilter
from ..http import PoliteSession


@dataclass
class Context:
    http: PoliteSession
    title_filter: TitleFilter
    search_terms: list[str]     # words typed into the search box of sites that have one
    max_pages: int              # how many result pages to read per search word


def keyword_search(ctx: Context, fetch_page, page_size: int) -> list:
    """For job sites with a search box (Workday, Oracle, Eightfold...).

    Searches each word in ctx.search_terms and reads result pages until a page
    has no finance titles left, the results run out, or max_pages is reached.
    fetch_page(term, offset) must return (list of Job, total or None).
    """
    found = {}
    for term in ctx.search_terms:
        offset = 0
        for _ in range(ctx.max_pages):
            page, total = fetch_page(term, offset)
            relevant = [j for j in page if ctx.title_filter.mentions(j.title)]
            for job in relevant:
                found.setdefault(job.job_id, job)
            offset += page_size
            if not relevant or len(page) < page_size or (total is not None and offset >= total):
                break
    return list(found.values())


def from_timestamp(value) -> str:
    """Converts a Unix timestamp (seconds or milliseconds) to YYYY-MM-DD."""
    if not value:
        return ""
    value = float(value)
    if value > 1e11:  # milliseconds
        value /= 1000
    return datetime.fromtimestamp(value, tz=timezone.utc).date().isoformat()


def short_locations(locations: list[str], limit: int = 3) -> str:
    """Joins several locations into one short text: 'A; B; C (+4 more)'."""
    unique = list(dict.fromkeys(l.strip() for l in locations if l and l.strip()))
    text = "; ".join(unique[:limit])
    if len(unique) > limit:
        text += f" (+{len(unique) - limit} more)"
    return text
