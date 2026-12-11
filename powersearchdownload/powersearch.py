"""
powersearch.py

Utilities for building download URLs for the California SOS PowerSearch tool
to get campaign contributions or indepedent expenditures

https://powersearch.sos.ca.gov/
"""

import csv
import html
import io
import re
from urllib.parse import quote, quote_plus

import requests


# ---------------------------------------------------------------------------
# PHP serialize helpers
# ---------------------------------------------------------------------------

def _serialize_list(values: dict) -> str:
    """
    Serialize the *keys* of a dict as a PHP indexed array (i:N => s:LEN:"key").

    Example:
        {"key1": "value1", "key2": "value2"}
        -> 'a:2:{i:0;s:4:"key1";i:1;s:4:"key2";}'
    """
    items = ""
    for idx, key in enumerate(values):
        items += f'i:{idx};s:{len(key)}:"{key}";'
    return f'a:{len(values)}:{{{items}}}'


def _serialize_dict(values: dict) -> str:
    """
    Serialize a dict as a PHP associative array (s:LEN:"key" => s:LEN:"val").

    Example:
        {"key1": "value1", "key2": "value2"}
        -> 'a:2:{s:4:"key1";s:6:"value1";s:4:"key2";s:6:"value2";}'
    """
    items = ""
    for key, val in values.items():
        items += f's:{len(key)}:"{key}";s:{len(val)}:"{val}";'
    return f'a:{len(values)}:{{{items}}}'


# ---------------------------------------------------------------------------
# Create URLs to download contribution data
# ---------------------------------------------------------------------------

# Offices PowerSearch can filter by, from the office list on its advanced
# search page (minus "All Offices", which is the same as no office filter).
# Independent expenditure data uses the same office names.
OFFICES = [
    "Attorney General",
    "Board of Equalization",
    "Governor",
    "Insurance Commissioner",
    "Lieutenant Governor",
    "Public Employees Retirement System",
    "Secretary of State",
    "State Assembly",
    "State Controller",
    "State Senate",
    "State Treasurer",
    "Superintendent of Public Instruction",
    "Supreme Court Justice",
]

# PowerSearch's IDs for a committee's position on a ballot measure
_MEASURE_POSITION_IDS = {"support": 1, "oppose": 2}

def create_contribution_download_url(
    candidate: str | None = None,
    office: str | None = None,
    election_cycles: list | None = None,
    ballot_measure: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    committee: str | None = None,
    committee_id: str | None = None,
    position: str | None = None,
) -> str:
    """
    Build a PowerSearch CSV download URL.

    Parameters
    ----------
    candidate : str, optional
        Candidate name in "Last, First" format (stored as uppercase).
    office : str, optional
        Office name, e.g. "Governor", "State Assembly", "Secretary of State".
    election_cycles : list, optional
        List of election cycle strings in "YYYY-YYYY" format,
        e.g. ["2025-2026"] or ["2015-2016", "2019-2020"].
        Only the first year of each cycle is used, sorted descending.
    ballot_measure : str, optional
        Full ballot measure title exactly as it appears in PowerSearch, e.g.
        "PROPOSITION 039 - ESTABLISHES ADDITIONAL VOTER IDENTIFICATION AND
        CITIZENSHIP VERIFICATION REQUIREMENTS. INITIATIVE CONSTITUTIONAL
        AMENDMENT." Limits data to contributions to committees supporting or
        opposing that measure. The candidate and office filters are ignored.
    from_date : str, optional
        Start of a transaction date range, in "YYYY-MM-DD" format.
    to_date : str, optional
        End of a transaction date range, in "YYYY-MM-DD" format.
    committee : str, optional
        Name of the committee receiving the contributions, exactly as it
        appears in PowerSearch. When provided, switches to committee mode and
        the candidate, office and ballot measure filters are ignored.
    committee_id : str, optional
        ID of the committee receiving the contributions. Works like
        `committee`, but also matches contributions recorded under the
        committee's earlier names. Takes precedence over `committee`.
    position : str, optional
        "support" or "oppose". Only used with `ballot_measure`, to limit data
        to one side of the measure. Without it, both sides are included.
    """
    base = "https://powersearch.sos.ca.gov/download_csv.php"

    # Normalise inputs
    candidate_upper = candidate.upper() if candidate else None

    # Extract and sort cycle years descending (e.g. ["2019-2020","2015-2016"] -> ["2019","2015"])
    cycle_years: list[str] = []
    if election_cycles:
        cycle_years = sorted(
            [ec.split("-")[0] for ec in election_cycles],
            reverse=True,
        )

    date_range = bool(from_date and to_date)
    # Without a candidate, office, ballot measure or committee filter, search
    # contributions to all recipients (candidates, committees, PACs, parties...)
    # instead of only contributions to candidates.
    general_mode = not (candidate_upper or office or ballot_measure or committee or committee_id)

    # ------------------------------------------------------------------
    # Build WHERE clause (w) and positional data list (d)
    # ------------------------------------------------------------------
    where_parts: list[str] = []
    d_values: list[str] = []

    if committee_id:
        where_parts.append("(smry_committees.RecipientCommitteeID = ?)")
        d_values.append(committee_id)
    elif committee:
        where_parts.append("(smry_committees.RecipientCommitteeNameNormalized = ?)")
        d_values.append(committee)
    elif ballot_measure:
        where_parts.append("smry_propositions.Target = ?")
        d_values.append(ballot_measure)
        if position:
            where_parts.append(f"contributions_search.PositionID = {_MEASURE_POSITION_IDS[position.lower()]}")
        where_parts.append("contributions_search.BallotMeasureContribution = 'Y'")
    elif general_mode:
        pass
    else:
        if candidate_upper:
            where_parts.append("smry_candidates.RecipientCandidateNameNormalized = ?")
            d_values.append(candidate_upper)

        if office:
            where_parts.append("smry_offices.RecipientCandidateOffice = ?")
            d_values.append(office)

        where_parts.append("contributions_search.CandidateContribution = 'Y'")

    if cycle_years:
        if len(cycle_years) == 1:
            where_parts.append("(contributions_search.ElectionCycle = ?)")
        else:
            or_clause = " OR ".join(
                "contributions_search.ElectionCycle = ?" for _ in cycle_years
            )
            where_parts.append(f"({or_clause})")
        d_values.extend(cycle_years)

    if date_range:
        where_parts.append(
            "(contributions_search.TransactionDateEnd >= ? "
            "AND contributions_search.TransactionDateEnd <= ?)"
        )
        d_values.extend([from_date, to_date])

    if not where_parts:
        raise ValueError("At least one filter is required; PowerSearch can't return every contribution at once")
    where_clause = "WHERE " + " AND ".join(where_parts)

    # d param: PHP indexed array of positional values
    d_serialized = _serialize_list({v: None for v in d_values})

    # ------------------------------------------------------------------
    # Build caption/context dict (c)
    # ------------------------------------------------------------------
    c: dict[str, str] = {}

    c["00Contributor(s)"] = "All"
    c["01Contributor_State"] = "All"

    if committee_id:
        c["02Recipient(s)"] = f"Committee ID: {committee_id}"
    elif committee:
        c["02Recipient(s)"] = f"Committee: {committee}"
    elif ballot_measure:
        c["02Recipient(s)"] = f"Ballot measure: {ballot_measure}"
    elif general_mode:
        c["02Recipient(s)"] = "All"
    elif candidate_upper:
        c["02Recipient(s)"] = f"Candidate: {candidate_upper}"
    else:
        c["02Recipient(s)"] = "All candidates"

    c["07Contribution_Dates_and_Cycles"] = "" if (cycle_years or date_range) else "All"

    if committee or committee_id:
        pass
    elif ballot_measure:
        c["06Exclude_Allied_Committees"] = "No"
        if position:
            c["04Ballot_Position"] = position.upper()
    elif office:
        c["03Recipient_Office"] = office

    if cycle_years:
        c["09Contribution_Cycles"] = ", ".join(cycle_years)

    if date_range:
        c["08Contribution_Dates"] = f"{from_date} - {to_date}"

    c_serialized = _serialize_dict(c)

    # ------------------------------------------------------------------
    # Encode and assemble
    # ------------------------------------------------------------------
    w_encoded = quote_plus(where_clause)
    d_encoded = quote_plus(d_serialized)
    c_encoded = quote_plus(c_serialized)

    return f"{base}?w={w_encoded}&d={d_encoded}&c={c_encoded}"

# ---------------------------------------------------------------------------
# Create URLs to download independent expenditure data
# ---------------------------------------------------------------------------
def create_ie_download_url(
    election_cycles: list | None = None,
    committee: str | None = None,
    position: str | None = None,
    candidate: str | None = None,
    office: str | None = None,
    measure: str | None = None,
) -> str:
    """
    Build a PowerSearch CSV download URL for independent expenditures.

    Parameters
    ----------
    election_cycles : list, optional
        Election cycle strings in "YYYY-YYYY" format, e.g. ["2025-2026"].
        Only the first year of each cycle is used, sorted descending.
    committee : str, optional
        Name of the committee making the expenditures.
    position : str, optional
        "support" or "oppose", to limit data to one side of a measure.
    candidate : str, optional
        Candidate name in "Last, First" format.
    office : str, optional
        Office name, e.g. "Governor".
    measure : str, optional
        Full ballot measure title exactly as it appears in PowerSearch's
        independent expenditure data, which uses different titles than
        contributions.
    """
    base = "https://powersearch.sos.ca.gov:3000/ie/csvDownload"
    _enc = lambda v: quote(v, safe="(),")

    params = ""
    if committee:
        params += f"expendername={_enc(committee)}&"
    if position:
        params += f"stance={_enc(position)}&"
    if candidate:
        params += f"candidatename={_enc(candidate)}&"
    if office:
        params += f"candidateoffice={_enc(office)}&"
    if measure:
        params += f"propositionname={_enc(measure)}&"
    if election_cycles:
        cycle_years = sorted(
            [ec.split("-")[0] for ec in election_cycles],
            reverse=True,
        )
        params += f"electioncycle={','.join(cycle_years)}&"

    return f"{base}?{params}"


# ---------------------------------------------------------------------------
# Look up committee names with PowerSearch's typeahead
# ---------------------------------------------------------------------------

COMMITTEE_SEARCH_URL = "https://powersearch.sos.ca.gov/xml/get_committee_list.php"


def search_committees(search_text: str, user_agent: str, timeout: int = 30) -> list[dict]:
    """
    Search committee names using the typeahead on PowerSearch's advanced search.

    `search_text` can be part of a committee name or a committee ID. Returns a
    list of {"name": ..., "id": ...} dicts with duplicate names removed. One
    committee ID can have several names because committees get renamed.
    """
    r = requests.post(
        COMMITTEE_SEARCH_URL,
        data={"search_text": search_text},
        timeout=timeout,
        headers={
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Origin": "https://powersearch.sos.ca.gov",
            "Referer": "https://powersearch.sos.ca.gov/advanced.php",
            "User-Agent": user_agent,
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    r.raise_for_status()

    committees: list[dict] = []
    seen: set[str] = set()
    for row in r.json() or []:
        name = row.get("RecipientCommitteeNameNormalized")
        if name and name not in seen:
            seen.add(name)
            committees.append({"name": name, "id": row.get("RecipientCommitteeID")})
    return committees


# ---------------------------------------------------------------------------
# List ballot measures from PowerSearch's advanced search page
# ---------------------------------------------------------------------------

ADVANCED_SEARCH_URL = "https://powersearch.sos.ca.gov/advanced.php"


def parse_ballot_measures(page_html: str) -> list[dict]:
    """
    Read the ballot measures out of the advanced search page's
    `propositions_list` dropdown.

    Each option's value is "ELECTION_DATE#TITLE", e.g.
    "2026-11-03#PROPOSITION 039 - ESTABLISHES ...". The "ALL" options (all
    measures, or all measures in one election) are skipped. Returns a list of
    {"election": "YYYY-MM-DD", "title": ...} dicts in page order (newest first).
    """
    select = re.search(r'<select[^>]*id="propositions_list".*?</select>', page_html, re.S | re.I)
    if not select:
        return []
    measures = []
    for value in re.findall(r'<option[^>]*value="([^"]*)"', select.group(0), re.I):
        value = html.unescape(value)
        if value.startswith("ALL") or "#" not in value:
            continue
        election, title = value.split("#", 1)
        measures.append({"election": election, "title": title})
    return measures


def fetch_ballot_measures(user_agent: str, timeout: int = 60) -> list[dict]:
    """Download the advanced search page and return its list of ballot measures."""
    r = requests.get(ADVANCED_SEARCH_URL, timeout=timeout, headers={"User-Agent": user_agent})
    r.raise_for_status()
    return parse_ballot_measures(r.text)


# ---------------------------------------------------------------------------
# Clean up downloaded CSVs
# ---------------------------------------------------------------------------

# Contribution downloads end with a block describing the search, starting with
# this line. Independent expenditure downloads don't have it.
FOOTER_MARKER = '"Search criteria used to create this report:"'


def strip_footer(lines: list[str]) -> list[str]:
    """
    Remove PowerSearch's "Search criteria used to create this report:" footer,
    everything after it, and the blank lines at the end of the data.

    The footer has one line per search setting, so its length depends on the
    query. Responses without a footer only lose their trailing blank lines.
    """
    kept = list(lines)
    for i, line in enumerate(kept):
        if line.strip() == FOOTER_MARKER:
            kept = kept[:i]
            break
    while kept and not kept[-1].strip():
        kept.pop()
    return kept


def count_records(lines: list[str]) -> int:
    """Number of data records in CSV `lines`, not counting the header.

    Parses the CSV rather than counting lines, since a quoted field can
    contain a line break.
    """
    if not lines:
        return 0
    return max(sum(1 for _ in csv.reader(io.StringIO("\n".join(lines)))) - 1, 0)
