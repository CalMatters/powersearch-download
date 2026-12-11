import sys

import click
import requests
from .powersearch import ADVANCED_SEARCH_URL, OFFICES, count_records, create_contribution_download_url, create_ie_download_url, search_committees, strip_footer
from .measures import describe_measures, load_measures, read_cached_measures, refresh_measures, search_measures

_DEFAULT_USER_AGENT = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36'

_EMPTY_QUERY_MESSAGE = '''Query returned zero rows of data
\nCould be because:
* There's no matching data
* It's a bad query
* The request was blocked by bot
* The request returned too much data and needs to be further filtered
'''

_SERVER_ERROR_MESSAGE = '''PowerSearch couldn't create this download (HTTP {status})

This usually means the query matches too much data. Narrow it, for example
with --from-date and --to-date, or with --candidate, --office or --committee.
'''

# Most committee suggestions to show when a --committee query returns nothing
_MAX_SUGGESTIONS = 10


class PowerSearchError(Exception):
    """PowerSearch responded with an HTTP error instead of a CSV."""
    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status = status


def validate_office(ctx, param, value):
    """Check --office is an office PowerSearch knows, ignoring case.

    Returns PowerSearch's spelling, e.g. "State Assembly" for "state assembly".
    """
    if value is None:
        return None
    for office in OFFICES:
        if office.lower() == value.strip().lower():
            return office
    valid = '\n'.join(f'  {office}' for office in OFFICES)
    raise click.BadParameter(f'"{value}" isn\'t an office PowerSearch can filter by. Use one of these:\n{valid}')


def common_options(f):
    """Options shared by every data type."""
    options = [
        click.option('--candidate', default=None, help="Candidate name (LAST, FIRST)"),
        click.option('--office', default=None, callback=validate_office, metavar='OFFICE', help="Limit data to one office: " + ', '.join(OFFICES)),
        click.option('-e', '--election-cycle', default=None, multiple=True, help="Election cycle in YYYY-YYYY format. Repeat for multiple cycles"),
        click.option('-m', '--measure', default=None, help="Limit data to a specific ballot measure, using its full title exactly as it appears in PowerSearch"),
        click.option('-o', '--output', default=None, help="Output file path  [default: <data type>.csv]; overwrites an existing file"),
        click.option('-s', '--silent', is_flag=True, default=False, help="Don't stop on errors: write whatever PowerSearch returns, even an empty file, and skip suggestions"),
        click.option('--user-agent', default=_DEFAULT_USER_AGENT, show_default=True, help="User-Agent HTTP header for request to PowerSearch"),
        click.option('-v', '--verbose', is_flag=True, default=False, help="Show extra information"),
    ]
    # Apply in reverse so options appear in --help in the order listed above
    for option in reversed(options):
        f = option(f)
    return f


def _is_interactive():
    """True when a person is at the terminal and can answer a prompt."""
    return sys.stdin.isatty()


def fetch_lines(url, user_agent, verbose):
    """Fetch a PowerSearch CSV and return it as a list of lines."""
    if verbose:
        click.echo('📂 Downloading data from %s' % url)

    r = requests.get(url, allow_redirects=True, headers={
         "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
         "Referer": "https://powersearch.sos.ca.gov/advanced.php",
         "User-Agent": user_agent,
    })
    if r.status_code != 200:
        raise PowerSearchError(r.status_code)
    return r.text.split('\n')


def find_committees(text, user_agent):
    """Find committees matching `text` (part of a name, or an ID) with PowerSearch's typeahead.

    If the full text matches nothing, drop words from the end and search again,
    so a slightly wrong name like "Alex Lee for Assembly 2024" still finds
    "Alex Lee for State Assembly 2024". Returns {"name": ..., "id": ...} dicts.
    Raises requests.RequestException or ValueError if the lookup fails.
    """
    words = text.split()
    for end in range(len(words), 0, -1):
        results = search_committees(' '.join(words[:end]), user_agent)
        if results:
            return results
    return []


def suggest_committees(committee, user_agent):
    """Committee names similar to `committee`, for "Did you mean" suggestions."""
    try:
        results = find_committees(committee, user_agent)
    except (requests.RequestException, ValueError):
        return []  # The suggestions are a convenience; don't fail because of them
    return [c['name'] for c in results if c['name'] != committee][:_MAX_SUGGESTIONS]


def choose_suggestion(problem, suggestions, option, labels=None, rerun_hint=None):
    """Offer `suggestions` after `problem` (e.g. 'No data found for committee "X".').

    In a terminal, ask the user to pick one and return it, or None if they
    cancel. Outside a terminal (scripts, pipelines), raise an error that lists
    the suggestions instead, since there's nobody to answer a prompt.
    `labels`, if given, is how each suggestion is shown in the list.
    `rerun_hint` replaces the default "Re-run with ..." line in that error.
    """
    labels = labels or suggestions
    numbered = '\n'.join(f'  {i}. {label}' for i, label in enumerate(labels, start=1))

    if not _is_interactive():
        raise click.ClickException(
            f'{problem}\n\nDid you mean one of these?\n{numbered}\n\n'
            + (rerun_hint or f'Re-run with {option} set to one of the values above.')
        )

    click.echo(f'{problem}\n\nDid you mean one of these?\n{numbered}\n  0. None of these (cancel)\n')
    choice = click.prompt('Choose one', type=click.IntRange(0, len(suggestions)), default=0)
    return suggestions[choice - 1] if choice else None


def choose_other_committee(committee, user_agent):
    """Offer committees similar to `committee` after a query returned nothing."""
    suggestions = suggest_committees(committee, user_agent)
    if not suggestions:
        return None
    return choose_suggestion(f'No data found for committee "{committee}".', suggestions, '--committee')


def check_measure(measure, user_agent, silent):
    """Make sure `measure` is a ballot measure title PowerSearch knows.

    Returns the title to use: `measure` itself if it matches exactly, or the
    one the user picks from suggestions. Raises an error if the user cancels
    or nothing similar exists. If the measure list can't be loaded, returns
    `measure` unchecked so the download can still go ahead.
    """
    try:
        measures = load_measures(user_agent)
    except (requests.RequestException, ValueError):
        return measure
    if not measures or any(m['title'] == measure for m in measures):
        return measure

    # PowerSearch titles are uppercase; accept a title that only differs in case
    for m in measures:
        if m['title'].upper() == measure.upper():
            return m['title']

    problem = f'No ballot measure is titled exactly "{measure}".'
    if silent:
        return measure
    suggestions = search_measures(measure, measures)[:_MAX_SUGGESTIONS]
    if not suggestions:
        raise click.ClickException(f'{problem}\n\nRun `powersearch-download search --measures "WORDS"` to look up ballot measure titles.')
    chosen = choose_suggestion(
        problem,
        [m['title'] for m in suggestions],
        '--measure',
        labels=[f"{m['election']}  {m['title']}" for m in suggestions],
        rerun_hint='Re-run with --measure set to one of the titles above, without the election date in front of it.',
    )
    if not chosen:
        raise click.ClickException('Cancelled. Run `powersearch-download search --measures "WORDS"` to look up ballot measure titles.')
    click.echo(f'Using ballot measure "{chosen}"')
    return chosen


def download(build_url, output, is_empty, silent, user_agent, verbose, committee=None):
    """Fetch a PowerSearch CSV, remove its footer and write it to `output`.

    `build_url` is a function that takes a committee name (or None) and returns
    the download URL, so the query can be rerun with a different committee.

    `is_empty` is a function that takes the response's lines and returns True
    when the query returned no data (each data type signals this differently).
    """
    def fetch(url):
        try:
            return fetch_lines(url, user_agent, verbose)
        except PowerSearchError as e:
            if silent:
                return ['']
            raise click.ClickException(_SERVER_ERROR_MESSAGE.format(status=e.status))

    lines = fetch(build_url(committee))

    if is_empty(lines) and committee and not silent:
        chosen = choose_other_committee(committee, user_agent)
        if chosen:
            click.echo(f'Retrying with committee "{chosen}"')
            lines = fetch(build_url(chosen))

    if is_empty(lines) and not silent:  # bad query and no data returned
        raise click.ClickException(_EMPTY_QUERY_MESSAGE)

    data_lines = strip_footer(lines)
    record_count = count_records(data_lines)

    # UTF-8 so names like "LIMÓN" save correctly on every OS (Windows would
    # otherwise use cp1252), and newline='' so line endings are written as
    # PowerSearch sent them instead of being converted on Windows
    with open(output, 'w', encoding='utf-8', newline='') as f:
        f.write('\n'.join(data_lines) + '\n' if data_lines else '')

    if not silent:
        click.echo(f"✅ Saved {record_count:,} rows to {output}")


@click.group()
@click.version_option(package_name='powersearch-download', message='%(prog)s %(version)s')
def cli():
    """Download campaign contribution or independent expenditure data from California secretary of state's PowerSearch tool

    Run `powersearch-download COMMAND --help` to see the options for each data type.
    """


@cli.command()
@common_options
@click.option('--committee', default=None, help="Limit data to contributions received BY this committee. Takes a committee name or a committee ID; an ID also matches the committee's earlier names. Cannot be combined with --candidate, --office or --measure. If nothing matches, suggests similar committee names")
@click.option('--from-date', default=None, help="Contributions since this date (YYYY-MM-DD). Use with --to-date")
@click.option('--to-date', default=None, help="Contributions up until this date (YYYY-MM-DD). Use with --from-date. Must be a different day than --from-date")
@click.option('--position', default=None, type=click.Choice(['support', 'oppose'], case_sensitive=False), help="With --measure, limit data to contributions supporting or opposing the measure. Without it, both sides are included")
def contributions(candidate, office, election_cycle, measure, output, silent, user_agent, verbose, committee, from_date, to_date, position):
    """Download contributions to candidates, committees or ballot measures

    Without --candidate, --office, --measure or --committee, downloads contributions to all recipients (candidates, committees, PACs, parties and ballot measures). With --candidate or --office, downloads only contributions to candidates.
    """
    if committee and (candidate or office or measure):
        raise click.UsageError("--committee cannot be combined with --candidate, --office or --measure")
    if measure and (candidate or office):
        raise click.UsageError("--measure cannot be combined with --candidate or --office")
    if position and not measure:
        raise click.UsageError("--position only works with --measure for contributions")
    if measure:
        measure = check_measure(measure, user_agent, silent)
    if not (candidate or office or measure or committee or election_cycle or (from_date and to_date)):
        raise click.UsageError("Add at least one filter, such as --election-cycle or --from-date and --to-date. PowerSearch can't return every contribution at once")
    if from_date and to_date and from_date == to_date:
        raise click.UsageError("--from-date and --to-date can't be the same day; PowerSearch errors on single-day ranges. Use a range of at least two days")

    def build_url(c):
        if c and c.isdigit():  # A committee ID, e.g. 1380675
            return create_contribution_download_url(candidate, office, election_cycle, ballot_measure=measure, from_date=from_date, to_date=to_date, committee_id=c)
        return create_contribution_download_url(candidate, office, election_cycle, ballot_measure=measure, from_date=from_date, to_date=to_date, committee=c, position=position)

    download(
        build_url,
        output or 'contributions.csv',
        is_empty=lambda lines: lines[0] == "",
        silent=silent,
        user_agent=user_agent,
        verbose=verbose,
        committee=committee,
    )


@cli.command()
@common_options
@click.option('--committee', default=None, help="Limit data to expenditures made BY this committee name. If nothing matches, suggests similar committee names (giving a committee ID lists that committee's names to choose from)")
@click.option('--position', default=None, type=click.Choice(['support', 'oppose'], case_sensitive=False), help="Limit data to expenditures supporting or opposing")
def ie(candidate, office, election_cycle, measure, output, silent, user_agent, verbose, committee, position):
    """Download independent expenditures"""
    stance = position[0].upper() if position else None  # PowerSearch expects S or O
    download(
        lambda c: create_ie_download_url(election_cycle, c, stance, candidate, office, measure=measure),
        output or 'ie.csv',
        is_empty=lambda lines: len(lines) < 2 or lines[1] == "",
        silent=silent,
        user_agent=user_agent,
        verbose=verbose,
        committee=committee,
    )


def measures_for_search(user_agent, cache_only):
    """The list of ballot measures for `search`: freshly downloaded, unless `cache_only`.

    If the download fails, falls back to the saved list with a warning.
    """
    cached = read_cached_measures() if cache_only else None
    if cache_only:
        if cached is None:
            raise click.ClickException("There's no saved list of ballot measures yet. Run the search without --cache-only to download one.")
        return cached
    try:
        return refresh_measures(user_agent)
    except (requests.RequestException, ValueError) as e:
        cached = read_cached_measures()
        if cached is None:
            raise click.ClickException(f"Couldn't download the list of ballot measures from PowerSearch: {e}")
        click.echo(f"⚠️  Couldn't download the latest ballot measures from PowerSearch ({e}). Searching the saved list instead.", err=True)
        return cached


@cli.command()
@click.argument('query', required=False)
@click.option('--committees', 'only_committees', is_flag=True, default=False, help="Only search committees")
@click.option('--measures', 'only_measures', is_flag=True, default=False, help="Only search ballot measures")
@click.option('--cache-only', is_flag=True, default=False, help="Search the saved list of ballot measures instead of downloading the latest one from PowerSearch")
@click.option('--user-agent', default=_DEFAULT_USER_AGENT, help="User-Agent HTTP header for request to PowerSearch")
def search(query, only_committees, only_measures, cache_only, user_agent):
    """Look up committee names and ballot measure titles

    Use this to find the exact values --committee and --measure need.

    \b
    Examples:
      powersearch-download search "alex lee"
      powersearch-download search "prop 39 2026" --measures
      powersearch-download search 1380675 --committees
      powersearch-download search "prop 39" --measures --cache-only

    Committees are searched by part of their name or by committee ID, and are
    shown with their IDs. Ballot measures are searched by number, year or words
    in the title. With --measures and no QUERY, lists every ballot measure.

    Ballot measure titles are the ones used for contributions. Independent
    expenditures use different titles for the same measures. Each search
    downloads the latest list of ballot measures and saves it, so `contributions
    --measure` can check titles against it. Use --cache-only to skip the download
    and search the saved list.
    """
    if only_committees and only_measures:
        only_committees = only_measures = False  # Both flags means search both
    show_committees = not only_measures
    show_measures = not only_committees

    if not query and not (only_measures and not only_committees):
        raise click.UsageError('Give something to search for, e.g. powersearch-download search "alex lee"')

    sections = []  # (heading, lines)
    all_measures = None

    if show_committees:
        try:
            committees = find_committees(query, user_agent)
        except (requests.RequestException, ValueError) as e:
            raise click.ClickException(f"Couldn't search committees on PowerSearch: {e}")
        sections.append(('Committees (ID  name)', [f"{c['id']}  {c['name']}" for c in committees]))

    if show_measures:
        all_measures = measures_for_search(user_agent, cache_only)
        found = search_measures(query, all_measures) if query else all_measures
        sections.append(('Ballot measures (election  title)', [f"{m['election']}  {m['title']}" for m in found]))

    if not any(lines for _, lines in sections):
        message = f'Nothing matches "{query}"'
        if all_measures is not None:
            message += (
                f'\n\nSearched {describe_measures(all_measures)}. If the measure you want isn\'t in that range, '
                f'the problem may be on PowerSearch\'s end: this list comes from the ballot measure dropdown at '
                f'{ADVANCED_SEARCH_URL}, which sometimes leaves measures out. Check whether it\'s listed there.'
            )
        raise click.ClickException(message)

    if len(sections) == 1:
        click.echo('\n'.join(sections[0][1]))
        return
    for i, (heading, lines) in enumerate(sections):
        if i:
            click.echo()
        click.echo(heading)
        click.echo('\n'.join(f'  {line}' for line in lines) if lines else '  (none)')
