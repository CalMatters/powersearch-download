# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0](#1.0.0)

This release turns the single command into three subcommands, adds committee and ballot measure lookups, and fixes several problems that caused downloads to lose rows or be saved incorrectly. Several changes are not backwards compatible; see **Breaking changes** before upgrading.

### Breaking changes

- **Subcommands replace `-t` / `--data-type`.** Use `powersearch-download contributions …` or `powersearch-download ie …` instead of `powersearch-download -t contributions …` / `-t ie …`. Running the tool with no subcommand now shows help instead of downloading contributions.
- **Each subcommand only accepts the options that work for it.** `--from-date` and `--to-date` are only available on `contributions`; passing them to `ie` is now an error instead of being silently ignored.
- **`-m` / `--measures` is now `-m` / `--measure` and takes a single value.** It must be the full ballot measure title exactly as it appears in PowerSearch. Previously, `contributions` ignored the value and returned contributions to *all* ballot measures; it now filters to the one measure given.
- **`--position` takes `support` or `oppose`** (case-insensitive) instead of `S` or `O`.
- **`--office` is validated.** It must be one of PowerSearch's offices (Attorney General, Board of Equalization, Governor, Insurance Commissioner, Lieutenant Governor, Public Employees Retirement System, Secretary of State, State Assembly, State Controller, State Senate, State Treasurer, Superintendent of Public Instruction, Supreme Court Justice). Matching ignores case, and the value is normalized to PowerSearch's spelling.
- **`contributions` requires at least one filter** (`--candidate`, `--office`, `--measure`, `--committee`, `--election-cycle`, or both `--from-date` and `--to-date`), since PowerSearch can't return every contribution at once.
- **`contributions` without a candidate, office, measure or committee filter now covers all recipients** (candidates, committees, PACs, parties and ballot measures). Previously this only happened for date-range queries; an `--election-cycle`-only query returned contributions to candidates only.
- **Python API changes** in `powersearchdownload.powersearch`:
  - `create_contribution_download_url()`: the `ballot_measures` parameter is renamed to `ballot_measure` and now filters on that title. New `committee`, `committee_id` and `position` parameters. Raises `ValueError` when called with no filters.
  - `create_ie_download_url()`: the `measures` list parameter is renamed to `measure` and takes a single string.
- **`platformdirs`** is a new Python runtime dependency.
- **Default output file names changed.** Downloads are now saved to `contributions.csv` or `ie.csv` instead of `powersearch-dl_data.csv`.

### Added

- **`search` subcommand** to look up exact committee names and ballot measure titles:
  - `powersearch-download search "alex lee"` searches both committees and measures.
  - `--committees` searches only committees, by part of the name or by committee ID, and shows each committee's ID.
  - `--measures` searches only ballot measures, by number, year or words in the title (for example `"prop 39 2026"`). With no query, it lists every measure.
  - `--cache-only` searches the saved measure list without downloading a new one.
- **`contributions --committee`** limits data to contributions *received by* a committee. It accepts a committee name or a numeric committee ID; an ID also matches contributions recorded under the committee's earlier names. It cannot be combined with `--candidate`, `--office` or `--measure`.
- **`contributions --position`** limits a `--measure` download to contributions supporting or opposing the measure. Without it, both sides are included.
- **"Did you mean" suggestions for committees.** When a `--committee` query (for `contributions` or `ie`) returns no data, the tool searches PowerSearch for similar names. In a terminal it asks which one you meant and retries; in scripts it lists the suggestions in the error message. `--silent` skips this.
- **Ballot measure title checking for `contributions --measure`.** Titles that differ only in case are accepted and corrected. Anything else gets suggestions from the measure list, the same way as committees, so `--measure "prop 39 2026"` works interactively. `ie --measure` is not checked, because independent expenditures use different titles for the same measures.
- **Local cache of PowerSearch's ballot measures** (`measures.json`), read from the advanced search page. It's stored in the operating system's cache folder (via `platformdirs`), or in the folder set by the `POWERSEARCH_DOWNLOAD_CACHE_DIR` environment variable. `contributions --measure` refreshes it when it's more than a week old; `search` refreshes it every time unless `--cache-only` is given. If a download fails, or lists fewer than half as many measures as the saved list (a sign PowerSearch is serving a partial list), the saved list is kept and used instead. When a measure search finds nothing, the error says how many measures were searched and which years they cover, and that the list may be incomplete on PowerSearch's end.
- **`--version`** shows the installed version.
- **`-o`** as a short form of `--output`.
- **Clearer error when PowerSearch returns an HTTP error**, explaining that the query probably matches too much data and suggesting filters to narrow it. Previously an HTTP error was reported as an empty query.
- Checks that reject invalid combinations before contacting PowerSearch: `--committee` with candidate/office/measure filters, `--measure` with `--candidate` or `--office`, `--position` on `contributions` without `--measure`, and `--from-date` equal to `--to-date` (PowerSearch errors on single-day ranges).
- Test coverage for the new subcommands, suggestions, measure cache, footer removal and record counting. CLI tests now replace network calls with fakes, so most of them no longer depend on PowerSearch being reachable.

### Fixed

- **Independent expenditure downloads lost their last rows.** The tool always removed the last eight lines of a download to strip PowerSearch's footer, but IE downloads have no footer, so real data was dropped. It now finds the `"Search criteria used to create this report:"` footer and removes only that, along with trailing blank lines. This also fixes contribution downloads whose footer was longer or shorter than eight lines.
- **The "Saved N rows" count was wrong.** It counted lines (including the header and blank lines) instead of records. It now parses the CSV, so quoted fields that contain line breaks are counted correctly.
- **Non-ASCII names were saved incorrectly on Windows.** Files are now always written as UTF-8 (so names like "LIMÓN" save correctly), and line endings are written as PowerSearch sent them.
- **`python -m powersearchdownload` crashed**, because `__main__.py` imported from an unrelated package (`fppc700download`).
- **`--committee` was silently ignored for contributions.** It now filters by the receiving committee.
- An empty IE response with fewer than two lines no longer crashes the empty-query check.

### Changed

- `--user-agent` now shows its default value in `--help`.
- Output uses `click.echo` instead of `print`.
- Version bumped from 0.1.0 to 1.0.0.
- `.gitignore` now ignores `.pytest_cache` and all `*.csv` files instead of only the old default output file.

## [0.1.0](#0.1.0)

The initial release of this tool: a single `powersearch-download` command that builds a PowerSearch query from command-line options, downloads the results as a CSV file and stops with an error if nothing comes back.

### Added

- **`powersearch-download` command** for downloading data from the California Secretary of State's [PowerSearch](https://powersearch.sos.ca.gov) tool, installable with `pip` or `uv` from the GitHub repository.
- **Two kinds of data**, chosen with `-t` / `--data-type`:
  - `contributions` (the default): campaign contributions.
  - `ie`: independent expenditures.
- **Contribution filters:**
  - `--candidate` for a candidate name in `LAST, FIRST` format.
  - `--office` for the office sought, such as `Governor` or `State Assembly`.
  - `-e` / `--election-cycle` for one or more election cycles in `YYYY-YYYY` format (repeat the option for more than one).
  - `--from-date` and `--to-date` for a range of transaction dates. A date range with no candidate, office or measure filter covers contributions to all recipients.
  - `-m` / `--measures` to download contributions to ballot measures instead of candidates.
- **Independent expenditure filters:** `--candidate`, `--office`, `-e` / `--election-cycle`, `--committee` (the committee making the expenditure), `-m` / `--measures` (one or more ballot measures) and `--position` (`S` for support or `O` for oppose).
- **CSV output** saved to `powersearch-dl_data.csv` by default, or to the path given with `--output`. PowerSearch's report footer is removed from contribution downloads, and the tool reports how many rows were saved.
- **Error on empty results.** When PowerSearch returns no data, the tool exits with an error that lists likely causes (no matching data, a bad query, the request being blocked, or a query too large for PowerSearch). `-s` / `--silent` turns this off.
- **`--user-agent`** to set the User-Agent header sent to PowerSearch, which defaults to a desktop Chrome browser.
- **`-v` / `--verbose`** to print the PowerSearch download URL.
- **Python API** in `powersearchdownload.powersearch`: `create_contribution_download_url()` and `create_ie_download_url()` build PowerSearch download URLs without running the command.
- A README with usage, examples, installation steps and a data dictionary for the contribution fields.
- Tests for the URL builders and the command, run by GitHub Actions on every push and pull request.
- Requires Python 3.14 or newer, with `click` and `requests` as dependencies.
- Licensed under the Apache License 2.0.