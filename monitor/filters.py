"""Decides which jobs to keep: by title keywords, US location and years of experience."""

import html
import re
from datetime import date

US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "DC": "District of Columbia",
}

# Words that clearly mean "United States"
_US_WORDS = re.compile(
    r"\b(united states|usa|u\.s\.a?\.?|us|amer|americas|nationwide)\b", re.IGNORECASE
)
# A US state abbreviation after a comma, e.g. "Austin, TX"
_STATE_ABBR = re.compile(r",\s*(" + "|".join(US_STATES) + r")\b")
# A full state name, e.g. "Seattle, Washington"
_STATE_NAME = re.compile(
    r"\b(" + "|".join(re.escape(n) for n in US_STATES.values()) + r")\b", re.IGNORECASE
)


def _compile(words: list[str]) -> re.Pattern | None:
    """Builds one search pattern that matches any of the words, as whole words."""
    if not words:
        return None
    parts = [r"(?<!\w)" + re.escape(w) + r"(?!\w)" for w in words]
    return re.compile("|".join(parts), re.IGNORECASE)


class TitleFilter:
    def __init__(self, include: list[str], exclude: list[str]):
        self.include = _compile(include)
        self.exclude = _compile(exclude)

    def mentions(self, title: str) -> bool:
        """True if the title has an include word (ignores the exclude list)."""
        return bool(self.include is None or self.include.search(title or ""))

    def matches(self, title: str) -> bool:
        title = title or ""
        if self.include and not self.include.search(title):
            return False
        if self.exclude and self.exclude.search(title):
            return False
        return True


# Countries and big non-US cities. Needed because some abbreviations are shared,
# for example "IN" is Indiana but also India, "CA" is California but also Canada.
_FOREIGN = re.compile(
    r"\b(india|canada|mexico|brazil|argentina|colombia|chile|united kingdom|england|uk|"
    r"ireland|germany|france|spain|italy|netherlands|poland|portugal|switzerland|sweden|"
    r"denmark|norway|finland|israel|czech|romania|hungary|bulgaria|serbia|costa rica|"
    r"singapore|japan|china|hong kong|taiwan|korea|philippines|malaysia|vietnam|thailand|"
    r"indonesia|australia|new zealand|south africa|egypt|uae|dubai|saudi|turkey|"
    r"bengaluru|bangalore|hyderabad|pune|mumbai|chennai|gurgaon|gurugram|noida|delhi|"
    r"toronto|vancouver|montreal|ottawa|calgary|london|dublin|berlin|munich|paris|"
    r"amsterdam|madrid|barcelona|warsaw|krakow|tel aviv|tokyo|shanghai|beijing|shenzhen|"
    r"sydney|melbourne|manila|kuala lumpur|sao paulo|são paulo|bogota|bogotá|"
    r"mexico city|guadalajara|emea|apac|apj|latam)\b",
    re.IGNORECASE,
)
# Location texts that do not say where the job is ("3 Locations", "Remote", empty)
_AMBIGUOUS = re.compile(r"^\s*(\d+\s+locations?|multiple locations?|remote|anywhere|various)?\s*$", re.IGNORECASE)


# Big US cities and the short forms some companies use ("SF, NYC, SEA")
_US_CITIES = re.compile(
    r"\b(new york|nyc|san francisco|south san francisco|sf|ssf|seattle|sea|chicago|chi|"
    r"los angeles|la|boston|austin|dallas|houston|atlanta|atl|denver|miami|"
    r"washington d\.?c\.?|dc|philadelphia|phoenix|san diego|san jose|santa clara|"
    r"sunnyvale|mountain view|menlo park|palo alto|redwood city|los gatos|cupertino|"
    r"bellevue|redmond|portland|salt lake city|minneapolis|detroit|pittsburgh|"
    r"charlotte|raleigh|durham|cary|research triangle|rtp|nashville|columbus|"
    r"jersey city|hoboken|stamford|plano|irving|reston|mclean|tampa|orlando|"
    r"st\.? louis|kansas city|baltimore|richmond|wilmington|boulder|lehi)\b",
    re.IGNORECASE,
)


def is_us_location(location: str) -> bool:
    """True if the location text looks like it is in the United States."""
    if not location:
        return False
    if _US_WORDS.search(location):
        return True
    if _FOREIGN.search(location):
        return False
    return bool(_STATE_ABBR.search(location) or _STATE_NAME.search(location)
                or _US_CITIES.search(location))


def is_us_job(job) -> bool:
    """Decides if a job is in the US. Gives the benefit of the doubt when unclear."""
    if job.us_hint is not None:
        return job.us_hint
    if _AMBIGUOUS.match(job.location or ""):
        return True
    return is_us_location(job.location)


# ---------------- Years of experience ----------------

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15,
}
_NUM = r"(?<![\w.])(\d{1,2}|" + "|".join(_NUMBER_WORDS) + r")"
# Matches "5+ years", "5 or more years", "ten (10) years", "8-12 years", "8 to 12 years"
_YEARS = re.compile(
    _NUM + r"\s*(?:\(\d+\)\s*)?"
    r"(?:(?:-|–|—|to)\s*" + _NUM + r"\s*(?:\(\d+\)\s*)?)?"
    r"\+?\s*(?:or more\s+|plus\s+)?years?\b",
    re.IGNORECASE,
)


def _clean(text: str) -> str:
    """Removes HTML tags and extra spaces from a job description."""
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)  # some sources encode HTML twice
    return re.sub(r"\s+", " ", text).lower()


def _to_int(word: str) -> int:
    return int(word) if word.isdigit() else _NUMBER_WORDS[word.lower()]


def years_required(description: str) -> int | None:
    """Reads the years of experience a job asks for. None if not mentioned.

    Only counts numbers followed closely by the word "experience", so phrases
    like "a 25-year history" are ignored. If several are found (for example
    "6+ years in finance, 2+ years managing people") the biggest one wins.
    For a range like "8-12 years" the lower number counts.
    """
    text = _clean(description)
    found = []
    for m in _YEARS.finditer(text):
        # look only at the rest of the same sentence, up to 80 characters
        after = re.split(r"[.;!?•]|\s-\s", text[m.end(): m.end() + 80])[0]
        if not re.search(r"\bexperience\b", after):
            continue
        years = _to_int(m.group(1))
        if 0 < years <= 30:
            found.append(years)
    return max(found) if found else None


def is_too_old(posted: str, max_age_days: int) -> bool:
    """True if the job was published more than max_age_days ago. Unknown dates are kept."""
    if not max_age_days or not posted:
        return False
    try:
        published = date.fromisoformat(posted[:10])
    except ValueError:
        return False
    return (date.today() - published).days > max_age_days


def passes_experience(years: int | None, max_years: int, keep_if_not_stated: bool) -> bool:
    if years is None:
        return keep_if_not_stated
    return years <= max_years
