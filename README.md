# powersearch-download

A CLI tool to download campaign contribution or independent expenditure data from [PowerSearch](https://powersearch.sos.ca.gov), which is operated by the California Secretary of State.

**Note:** This tool is currently a prototype and may not be further developed.

Please note that this tool is designed to match PowerSearch as closely as possible, including idiosyncrasies such as requiring exact committee or ballot measure names and that any text fields such as candidate names, committee names, offices, or ballot measure titles come directly from PowerSearch. Additionally, there are subtle differences between PowerSearch's interface for contributions and for independent expenditures that, likewise, show up in this tool.

The tool has three subcommands and each one only accepts the options that work for that data type:

- `powersearch-download contributions` downloads contributions to candidates or committees
- `powersearch-download ie` downloads independent expenditures
- `powersearch-download search` looks up committee names and ballot measure titles, to find the exact values `--committee` and `--measure` need

Run a subcommand with `--help` to see every options, for example `powersearch-download contributions --help`. Run `powersearch-download --version` to see which version is installed.

## Quick start

Install (see [Installation](#installation) for other ways):

```sh
uv tool install "git+https://github.com/CalMatters/powersearch-download.git@v1.0.0"
```

Look up a committee's exact name, then download its contributions:

```sh
powersearch-download search "alex lee" --committees
powersearch-download contributions --committee "Alex Lee for State Assembly 2024" --output alex-lee.csv
```

You should see (the row number will likely be different):

```
✅ Saved 1,234 rows to alex-lee.csv
```

Run any subcommand with `--help` to see its options.

### Options for both contribution and independent expenditure commands

| Option                      | Description                                                                                                                                                                                                                                                                                                                                                             |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--candidate TEXT`          | Candidate name (LAST, FIRST)                                                                                                                                                                                                                                                                                                                                            |
| `--committee TEXT`          | Committee name, exactly as it appears in PowerSearch. For `contributions` it limits data to contributions **received by** the committee, and also accepts a committee ID. For `ie` it limits data to expenditures **made by** the committee and must be a committee name and not an ID                                                                                  |
| `--office OFFICE`           | Limit data to one office. Must be one of PowerSearch's offices (case insensitive): Attorney General, Board of Equalization, Governor, Insurance Commissioner, Lieutenant Governor, Public Employees Retirement System, Secretary of State, State Assembly, State Controller, State Senate, State Treasurer, Superintendent of Public Instruction, Supreme Court Justice |
| `-e, --election-cycle TEXT` | Election cycle in YYYY-YYYY format, odd year followed by even year. Repeat for multiple cycles                                                                                                                                                                                                                                                                          |
| `-m, --measure TEXT`        | Limit data to a specific ballot measure, using its full title exactly as it appears in PowerSearch. Contributions and independent expenditures use different titles for the same measure                                                                                                                                                                                |
| `-o, --output TEXT`         | Output file path. Defaults to `contributions.csv` or `ie.csv` depending on the subcommand. An existing file is overwritten                                                                                                                                                                                                                                              |
| `-s, --silent`              | Ignore errors and write whatever PowerSearch returns, even an empty file. Also skips "Did you mean" suggestions                                                                                                                                                                                                                                                         |
| `--user-agent TEXT`         | User-Agent HTTP header for the request to PowerSearch                                                                                                                                                                                                                                                                                                                   |
| `-v, --verbose`             | Show extra information                                                                                                                                                                                                                                                                                                                                                  |

### Options for `contributions` only

Without `--candidate`, `--office`, `--measure` or `--committee`, `contributions` downloads contributions to **all** recipients: candidates, committees, PACs, parties and ballot measures. With `--candidate` or `--office`, it downloads only contributions to candidates.

PowerSearch can't create very large downloads. For example, all contributions in a whole election cycle is too much. Narrow those queries with `--from-date` and `--to-date`.

`--committee` cannot be combined with `--candidate`, `--office` or `--measure`, and `--measure` cannot be combined with `--candidate` or `--office`.

| Option                         | Description                                                                                                                                                        |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `--from-date TEXT`             | Contributions since this date (YYYY-MM-DD). Use with `--to-date`                                                                                                   |
| `--position [support\|oppose]` | With `--measure`, limit data to contributions supporting or opposing the measure. Without it, both sides are included                                              |
| `--to-date TEXT`               | Contributions up until this date (YYYY-MM-DD). Use with `--from-date`. Must be a different day than `--from-date`, because PowerSearch errors on single-day ranges |

### Options for `ie` only

| Option                         | Description                                       |
| ------------------------------ | ------------------------------------------------- |
| `--position [support\|oppose]` | Limit data to expenditures supporting or opposing |

### Options for `search`

`powersearch-download search [OPTIONS] [QUERY]`

`QUERY` is what to look up. Committees are searched by part of their name or by committee ID. Ballot measures are searched by number, year or words in the title, for example `"prop 39 2026"`. Without `--committees` or `--measures`, `search` looks up both.

| Option         | Description                                                                                                                     |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `--committees` | Only search committees. Results show each committee's ID and name                                                               |
| `--measures`   | Only search ballot measures. Results show each measure's election date and title. Without a `QUERY`, lists every ballot measure |
| `--cache-only` | Search the saved list of ballot measures instead of downloading the latest one from PowerSearch                                 |

## Finding the exact names

`--committee`, `--measure` and `--candidate` only match PowerSearch's exact values:

| You need                                 | How to find it                                                                                                                                                                |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Committee name or ID                     | `powersearch-download search "alex lee" --committees`                                                                                                                         |
| Ballot measure title for `contributions` | `powersearch-download search "prop 39 2026" --measures`                                                                                                                       |
| Ballot measure title for `ie`            | The [PowerSearch website](https://powersearch.sos.ca.gov) — independent expenditures use different titles than contributions, and `search` only lists the contribution titles |
| Candidate name                           | No lookup — it must be exactly right, in `LAST, FIRST` format (e.g. `"Becerra, Xavier"`); a wrong name just returns no data                                                   |

## Examples

### Contributions

Download all contributions to Xavier Becerra in his gubernatorial campaign

`powersearch-download contributions --candidate "Becerra, Xavier" --office Governor`

Download all contributions to every recipient in January 2025

`powersearch-download contributions --from-date 2025-01-01 --to-date 2025-01-31`

Download all contributions to State Assembly candidates in the 2025-2026 cycle

`powersearch-download contributions --office "State Assembly" --election-cycle 2025-2026`

Download all contributions for and against Proposition 39 in 2026

`powersearch-download contributions --measure "PROPOSITION 039 - ESTABLISHES ADDITIONAL VOTER IDENTIFICATION AND CITIZENSHIP VERIFICATION REQUIREMENTS. INITIATIVE CONSTITUTIONAL AMENDMENT."`

Add `--position oppose` (or `--position support`) for just one side.

Ballot measure titles have to match PowerSearch exactly. To find one, search by number, year or words in the title:

```
$ powersearch-download search "prop 39" --measures
2026-11-03  PROPOSITION 039 - ESTABLISHES ADDITIONAL VOTER IDENTIFICATION AND CITIZENSHIP VERIFICATION REQUIREMENTS. INITIATIVE CONSTITUTIONAL AMENDMENT.
2012-11-06  PROPOSITION 039 - TAX TREATMENT FOR MULTISTATE BUSINESSES. CLEAN ENERGY AND ENERGY EFFICIENCY FUNDING. INITIATIVE STATUTE.
```

If `contributions --measure` isn't an exact title, the tool suggests matching measures before downloading, the same way it does for committees. So `--measure "prop 39 2026"` also works when running in a terminal.

The list comes from PowerSearch's advanced search page and is saved in your operating system's cache folder:

| OS      | Location                                                                   |
| ------- | -------------------------------------------------------------------------- |
| macOS   | `~/Library/Caches/powersearch-download/measures.json`                      |
| Linux   | `~/.cache/powersearch-download/measures.json` (or under `$XDG_CACHE_HOME`) |
| Windows | `%LOCALAPPDATA%\powersearch-download\Cache\measures.json`                  |

Set the `POWERSEARCH_DOWNLOAD_CACHE_DIR` environment variable to save it somewhere else. It's safe to delete; the tool downloads it again when needed.

`search` downloads the latest list each time unless you pass `--cache-only`, and `contributions --measure` refreshes it when it's more than a week old. PowerSearch's list is sometimes incomplete: if a download lists fewer than half as many measures as the saved list, the tool keeps the saved list and warns you — delete the saved file to accept the new list anyway. `ie --measure` isn't checked against this list.

Download all contributions received by Alex Lee's 2024 Assembly committee

`powersearch-download contributions --committee "Alex Lee for State Assembly 2024"`

To find a committee's exact name or ID, search by part of its name:

```
$ powersearch-download search "alex lee" --committees
1456422  Alex Lee for State Assembly 2024
1476921  Alex Lee for State Assembly 2026
1490982  Build the Future: Alex Lee Ballot Measure Committee
1448340  Coalition to Re-elect Alex Lee for Assembly 2022
1435518  Re-Elect Alex Lee for State Assembly 2022
```

Without `--committees` or `--measures`, `search` looks up both.

Download all contributions received by committee ID 1380675, under every name the committee has used

`powersearch-download contributions --committee 1380675`

Committees get renamed, and a name only matches contributions recorded under that name. For `contributions`, a committee ID is more complete.

Committee names have to match PowerSearch exactly. If a `--committee` query returns no data, the tool looks up similar names with PowerSearch's committee search and asks which one you meant:

```
$ powersearch-download contributions --committee "Alex Lee for Asembly 2024"
No data found for committee "Alex Lee for Asembly 2024".

Did you mean one of these?
  1. Alex Lee for State Assembly 2024
  2. Alex Lee for State Assembly 2026
  3. Coalition to Re-elect Alex Lee for Assembly 2022
  4. Re-Elect Alex Lee for State Assembly 2022
  0. None of these (cancel)

Choose a committee [0]: 1
Retrying with committee "Alex Lee for State Assembly 2024"
```

When the tool isn't running in a terminal (for example, in a script), it can't ask, so it lists the suggestions in the error message instead. `--silent` skips the suggestions.

### Independent expenditures

Download all independent expenditures spent against Tom Steyer in 2025-2026

`powersearch-download ie --candidate "Steyer, Tom" --position oppose --election-cycle 2025-2026`

Download all independent expenditures made by a specific committee

`powersearch-download ie --committee "Mobilizing Economic Transformation Across (Meta) California"`

Download all independent expenditures in the last three cycles

`powersearch-download ie --election-cycle 2025-2026 --election-cycle 2023-2024 --election-cycle 2021-2022`

## Common errors

**`Query returned zero rows of data`** — PowerSearch returned nothing. Usually a name in `--candidate`, `--committee` or `--measure` isn't exactly right, or the election cycle doesn't exist (cycles are named for their first year, e.g. `2025-2026`, so `--election-cycle 2026` matches nothing). Use `search` to check committee and measure names. It can also mean the query is too large for PowerSearch — narrow it with `--from-date` and `--to-date`.

**`PowerSearch couldn't create this download (HTTP …)`** — the query matches too much data. Narrow it with `--from-date`/`--to-date`, `--candidate`, `--office` or `--committee`.

**`Did you mean one of these?`** — a committee or measure name wasn't exact. Pick a suggestion, or run `search` first. In scripts the suggestions appear in the error message instead; `--silent` skips them.

**`Add at least one filter…`** or **`… cannot be combined …`** — `contributions` needs at least one filter, and some options can't be used together (see the option tables above).

## Installation

The tool needs Python 3.14 or newer. Install the latest release from this GitHub repository with `uv` or `pip`. The latest release is `v1.0.0`; see the [releases page](https://github.com/CalMatters/powersearch-download/releases) for newer versions and the [changelog](CHANGELOG.md) for what changed.

With [uv](https://docs.astral.sh/uv/), which installs the `powersearch-download` command in its own environment and downloads Python 3.14 if you need it:

```sh
uv tool install "git+https://github.com/CalMatters/powersearch-download.git@v1.0.0"
```

With `pip`:

```sh
pip install "git+https://github.com/CalMatters/powersearch-download.git@v1.0.0"
```

To upgrade to a newer release, run the same command with the new version number in place of `v1.0.0` (with `uv tool install`, also add `--force`). Run `powersearch-download --version` to check which version is installed.

To try the latest unreleased changes instead, leave off the `@v1.0.0`. That installs whatever is on the `main` branch, which may not be stable.

## Development

This project uses [uv](https://docs.astral.sh/uv/) to manage Python and dependencies. It needs Python 3.14 or newer (the version is pinned in `.python-version`); uv downloads it automatically if you don't have it.

### Install dependencies

Clone the repository and install the tool's dependencies, plus the development tools (`pytest` and `pytest-watch`):

```sh
git clone https://github.com/CalMatters/powersearch-download.git
cd powersearch-download
uv sync
```

`uv sync` creates a virtual environment in `.venv` and installs the package from this directory in editable mode, so changes to the code take effect without reinstalling.

### Run the tool from your local code

Use `uv run` from the repository folder to run the `powersearch-download` command from the code in this directory:

```sh
uv run powersearch-download --help
uv run powersearch-download search "prop 39" --measures
uv run powersearch-download contributions --committee "Alex Lee for State Assembly 2024" --output alex-lee.csv
```

`uv run python -m powersearchdownload …` works too.

These commands make real requests to PowerSearch and use the same saved ballot measure list as an installed copy of the tool. To keep a separate list while you work, point `POWERSEARCH_DOWNLOAD_CACHE_DIR` at another folder:

```sh
POWERSEARCH_DOWNLOAD_CACHE_DIR=./.cache uv run powersearch-download search --measures
```

### Run the tests

```sh
uv run pytest
```

Run one file or one test by passing its path or name:

```sh
uv run pytest tests/test_measures.py
uv run pytest -k "nothing_matches or no_match"
```

To rerun the tests automatically whenever a file changes:

```sh
uv run ptw
```

Most tests replace PowerSearch with fakes and work offline. `test_cli_contributions_success` in `tests/test_cli.py` downloads real data from PowerSearch, so it fails when you're offline or PowerSearch is down. The tests also run on GitHub Actions for every push and pull request (see `.github/workflows/test.yml`).

## Data Dictionary

The output data of this tool is downloaded, unmodified data from California's [Powersearch tool](https://powersearch.sos.ca.gov).

### Contributions

<table>
  <thead>
    <tr>
      <th>Field</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
   <tr>
<td>Recipient Name</td>
<td>
Name of the candidate associated with the committee (applies only to candidate committees)</td>
</tr>
<tr>
<td>Recipient Committee</td>
<td>
Name of the committee receiving the contribution</td>
</tr>
<tr>
<td>Recipient Committee ID</td>
<td>
The committee ID# of the recipient committee</td>
</tr>
<tr>
<td>Office Sought</td>
<td>
The office sought by a particular candidate (applies only to candidate committees). Note that this field may contain the office held by a particular candidate if he/she filled out the form as such</td>
</tr>
<tr>
<td>Ballot Measure(s)</td>
<td>
Name(s) of the ballot measure(s) and the position taken on them (supported or opposed) by a particular recipient committee. Note that one contribution to a multi-measure committee will show each measure supported or opposed by that committee</td>
</tr>
<tr>
<td>Contributor Name</td>
<td>
The name of the contributor as provided by the recipient committee in their filings</td>
</tr>
<tr>
<td>Contributor ID</td>
<td>
The official committee ID# of the contributor (if it exists and is reported), as provided by the recipient committee</td>
</tr>
<tr>
<td>Amount</td>
<td>
The amount of the contribution</td>
</tr>
<tr>
<td>Date</td>
<td>
The date on which the contribution was received</td>
</tr>
<tr>
<td>Contributor Employer</td>
<td>
the employer of the contributor usually applies only to individuals/employees</td>
</tr>
<tr>
<td>Contributor Occupation</td>
<td>
The occupation of the contributor, usually applies only to individuals/employees</td>
</tr>
<tr>
<td>Contributor State</td>
<td>
The state in which the contributor is situated</td>
</tr>
<tr>
<td>District</td>
<td>
The district in which a candidate is running (applies only to candidates for State Senate and Assembly)</td>
</tr>
<tr>
<td>Contributor Zip Code</td>
<td>
The zip code in which the contributor is situated</td>
</tr>
<tr>
<td>Contributor City</td>
<td>
The city in which the contributor is situated</td>
</tr>
<tr>
<td>Transaction Type</td>
<td>
The type of contribution; can be a monetary contribution, non-monetary contribution, or a loan</td>
</tr>
<tr>
<td>Election</td>
<td>
The specific election date for which the candidate or measure will be on the ballot</td>
</tr>
<tr>
<td>Cycle</td>
<td>
The First Year (odd) of the two-year period in which the contribution is made . For example, the 2013 cycle is 2013-2014 period</td>
</tr>
  </tbody>
</table>

### Independent expenditures

<table>
  <thead>
    <tr>
      <th>Field</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
    <tr>
        <td>TargetCandidateName</td>
        <td>
        </td>
    </tr>
        <tr>
        <td>TargetCandidateOffice</td>
        <td>
        </td>
    </tr>
        <tr>
        <td>TargetPropositionName</td>
        <td>
        </td>
    </tr>
        <tr>
        <td>ExpenderPosition</td>
        <td>
        </td>
    </tr>
        <tr>
        <td>ExpenderName</td>
        <td>
        </td>
    </tr>
    <tr>
        <td>ExpenderID</td>
        <td>
        </td>
    </tr>
        <tr>
        <td>Amount</td>
        <td>The amount of the expenditure
        </td>
    </tr>
    <tr>
        <td>ExpenditureDscr</td>
        <td>
        </td>
    </tr>
    <tr>
        <td>PayeeName</td>
        <td>
        </td>
    </tr>
    <tr>
        <td>DateStart</td>
        <td>
        The start date of the independent expenditure
        </td>
    </tr>
    <tr>
        <td>DateEnd</td>
        <td>The end date of the independent expenditure
        </td>
    </tr>
    <tr>
        <td>DateRange</td>
        <td>
        </td>
    </tr>
  </tbody>
</table>

## Motivation

We made this tool because we needed it to regularly download contribution data from PowerSearch in our workflows and this tool does two main things:
1. Makes it easier to construct queries
2. Errors out if there is a problem with the downloaded data

We used this tool to build our [2026 California voter guide](https://calmatters.org/california-voter-guide-2026/) and we're sharing it publicly in case other folks need it or have ideas for improvement.

## Data use
While the contents of this repo are shared under an Apache 2.0 license, CalMatters/The Markup would appreciate any credit or attribution you're willing to give. We're also interested to learn how you used it, so feel free to send us a message or open an issue if you do. If you have any questions, feel free to contact us as well.

CalMatters is a nonpartisan, nonprofit journalism venture committed to explaining how California’s state Capitol works and why it matters.

## License
Licensed under the Apache License, Version 2.0 (the "License"); you may not use this file except in compliance with the License. There is a full copy of [the License](https://github.com/CalMatters/powersearch-download/blob/main/LICENSE) in this repository.

