"""
measures.py

A local cache of PowerSearch's ballot measures, and searching it, so the CLI
can list measures and suggest the exact title PowerSearch expects.
"""

import json
import os
import re
import time

import platformdirs
import requests

from .powersearch import fetch_ballot_measures

# Refetch the list after this long, since new measures get added
CACHE_MAX_AGE_SECONDS = 7 * 24 * 60 * 60


# A download listing fewer than this fraction of the saved measures is treated
# as PowerSearch having a problem, and doesn't replace the saved list
MIN_REFRESH_FRACTION = 0.5


# Set this environment variable to save the cache somewhere else
CACHE_DIR_ENV_VAR = "POWERSEARCH_DOWNLOAD_CACHE_DIR"


def cache_path() -> str:
    """Where the ballot measure list is saved.

    Uses the operating system's folder for app caches:
      macOS:   ~/Library/Caches/powersearch-download
      Linux:   ~/.cache/powersearch-download (or $XDG_CACHE_HOME/powersearch-download)
      Windows: %LOCALAPPDATA%\\powersearch-download\\Cache
    The POWERSEARCH_DOWNLOAD_CACHE_DIR environment variable overrides it.
    """
    cache_dir = os.environ.get(CACHE_DIR_ENV_VAR) or platformdirs.user_cache_dir("powersearch-download", appauthor=False)
    return os.path.join(cache_dir, "measures.json")


def read_cached_measures():
    """The saved list of ballot measures, or None if there isn't one."""
    try:
        with open(cache_path(), encoding="utf-8") as f:
            return json.load(f)["measures"]
    except (OSError, ValueError, KeyError):
        return None


def _cache_age_seconds():
    try:
        return time.time() - os.path.getmtime(cache_path())
    except OSError:
        return None


def refresh_measures(user_agent: str) -> list[dict]:
    """Download the list of ballot measures from PowerSearch and save it.

    Raises requests.RequestException if the download fails, or ValueError if
    the page has no ballot measures (e.g. PowerSearch changed its page) or far
    fewer than the saved list (e.g. PowerSearch is serving a partial list). In
    those cases the saved list is left alone.
    """
    measures = fetch_ballot_measures(user_agent)
    if not measures:
        raise ValueError("PowerSearch's advanced search page didn't list any ballot measures")
    cached = read_cached_measures()
    if cached and len(measures) < len(cached) * MIN_REFRESH_FRACTION:
        raise ValueError(
            f"PowerSearch listed only {len(measures)} ballot measures, far fewer than the {len(cached)} saved before, "
            f"so PowerSearch may be having problems. Keeping the saved list. "
            f"To accept the new list anyway, delete {cache_path()}"
        )
    path = cache_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": time.time(), "measures": measures}, f, ensure_ascii=False, indent=1)
    return measures


def load_measures(user_agent: str) -> list[dict]:
    """Return PowerSearch's ballot measures, using the saved list when it's fresh.

    Downloads a new list when there's no saved list or it's older than
    CACHE_MAX_AGE_SECONDS. If downloading fails, falls back to an older saved
    list. Raises the download error only when there's no saved list.
    """
    cached = read_cached_measures()
    age = _cache_age_seconds()
    if cached and age is not None and age < CACHE_MAX_AGE_SECONDS:
        return cached
    try:
        return refresh_measures(user_agent)
    except (requests.RequestException, ValueError):
        if cached:
            return cached
        raise


def describe_measures(measures: list[dict]) -> str:
    """How many measures there are and which years they cover, e.g. "26 ballot measures from 2014-2016"."""
    years = sorted({m["election"][:4] for m in measures if m.get("election")})
    count = f"{len(measures)} ballot measure{'' if len(measures) == 1 else 's'}"
    if not years:
        return count
    if years[0] == years[-1]:
        return f"{count} from {years[0]}"
    return f"{count} from {years[0]}-{years[-1]}"


def _measure_number(title: str):
    """The measure's number, e.g. 39 for "PROPOSITION 039 - ..." or "PROP 39 - ..."."""
    m = re.match(r"PROP(?:OSITION)?\.?\s+0*(\d+)", title, re.I)
    return int(m.group(1)) if m else None


def _matches(measure: dict, words: list[str]) -> bool:
    title = measure["title"].upper()
    number = _measure_number(measure["title"])
    for word in words:
        if word.isdigit():
            # A number matches the measure number ("39" finds "PROPOSITION 039")
            # or a year in the election date ("2026")
            if int(word) != number and word not in measure["election"]:
                return False
        elif word.upper() not in title and word not in measure["election"]:
            return False
    return True


def search_measures(query: str, measures: list[dict]) -> list[dict]:
    """Find measures matching every word in `query`.

    "prop" and "proposition" are ignored, since almost every title has one of
    them, so "prop 39 2026" means "measure number 39 in 2026". If nothing
    matches every word, words are dropped from the end until something does.
    """
    words = [w for w in re.split(r"[\s,]+", query) if w and w.upper().rstrip(".") not in ("PROP", "PROPOSITION")]
    for end in range(len(words), 0, -1):
        found = [m for m in measures if _matches(m, words[:end])]
        if found:
            return found
    return []
