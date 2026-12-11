from click.testing import CliRunner
from powersearchdownload.cli import cli

def test_cli_contributions_success():
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--candidate', 'Becerra, Xavier', '--office', 'Governor', '--election-cycle', '2025-2026'])
  assert result.exit_code == 0
  assert '✅ Saved' in result.output

def test_cli_contributions_requires_a_filter():
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions']) # every contribution at once is too big for PowerSearch
  assert result.exit_code == 2
  assert 'Add at least one filter' in result.output

def test_cli_requires_subcommand():
  runner = CliRunner()
  result = runner.invoke(cli, [])
  assert result.exit_code != 0
  assert 'contributions' in result.output
  assert 'ie' in result.output

def test_cli_ie_rejects_contribution_options():
  runner = CliRunner()
  for option in (['--from-date', '2025-01-01'], ['--to-date', '2025-12-31']):
    result = runner.invoke(cli, ['ie', *option])
    assert result.exit_code == 2
    assert 'No such option' in result.output

def test_cli_ie_rejects_invalid_position():
  runner = CliRunner()
  result = runner.invoke(cli, ['ie', '--position', 'X'])
  assert result.exit_code == 2

def test_cli_contributions_committee_rejects_candidate_filters():
  runner = CliRunner()
  for option in (['--candidate', 'Lee, Alex'], ['--office', 'State Assembly'], ['--measure', 'Prop 1']):
    result = runner.invoke(cli, ['contributions', '--committee', 'Alex Lee for State Assembly 2024', *option])
    assert result.exit_code == 2
    assert '--committee cannot be combined' in result.output

# ---------------------------------------------------------------------------
# "Did you mean" committee suggestions. These replace the network calls with
# fakes so they don't depend on PowerSearch being reachable.
# ---------------------------------------------------------------------------
import pytest
from powersearchdownload import cli as cli_module

_GOOD_NAME = 'Alex Lee for State Assembly 2024'
_PROP_39 = 'PROPOSITION 039 - ESTABLISHES ADDITIONAL VOTER IDENTIFICATION AND CITIZENSHIP VERIFICATION REQUIREMENTS. INITIATIVE CONSTITUTIONAL AMENDMENT.'
_MEASURES = [
  {'election': '2026-11-03', 'title': _PROP_39},
  {'election': '2012-11-06', 'title': 'PROPOSITION 039 - TAX TREATMENT FOR MULTISTATE BUSINESSES. CLEAN ENERGY AND ENERGY EFFICIENCY FUNDING. INITIATIVE STATUTE.'},
]
_CONTRIBUTIONS_CSV = ['Recipient Name,Recipient Committee', f'LEE,{_GOOD_NAME}'] + [''] * 8
_EMPTY_CONTRIBUTIONS_CSV = [''] * 9

@pytest.fixture
def fake_powersearch(monkeypatch):
  """Fake PowerSearch: only _GOOD_NAME returns data; the typeahead knows two committees."""
  calls = {'urls': [], 'searches': []}

  def fake_fetch_lines(url, user_agent, verbose):
    calls['urls'].append(url)
    return _CONTRIBUTIONS_CSV if 'Alex+Lee+for+State+Assembly+2024' in url else _EMPTY_CONTRIBUTIONS_CSV

  def fake_search_committees(search_text, user_agent):
    calls['searches'].append(search_text)
    if search_text in ('Alex Lee', 'Alex Lee for'):
      return [{'name': _GOOD_NAME, 'id': '1'}, {'name': 'Alex Lee for Assembly 2022', 'id': '2'}]
    return []

  monkeypatch.setattr(cli_module, 'fetch_lines', fake_fetch_lines)
  monkeypatch.setattr(cli_module, 'search_committees', fake_search_committees)
  calls['measure_downloads'] = 0
  def fake_refresh_measures(user_agent):
    calls['measure_downloads'] += 1
    return _MEASURES
  monkeypatch.setattr(cli_module, 'load_measures', lambda user_agent: _MEASURES)
  monkeypatch.setattr(cli_module, 'refresh_measures', fake_refresh_measures)
  monkeypatch.setattr(cli_module, 'read_cached_measures', lambda: _MEASURES)
  return calls

def test_committee_typo_prompts_and_retries_with_chosen_committee(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--committee', 'Alex Lee for Asembly'], input='1\n')
    saved = open('contributions.csv').read()
  assert result.exit_code == 0, result.output
  assert 'Did you mean one of these?' in result.output
  assert f'1. {_GOOD_NAME}' in result.output
  assert f'Retrying with committee "{_GOOD_NAME}"' in result.output
  assert _GOOD_NAME in saved
  assert len(fake_powersearch['urls']) == 2

def test_committee_typo_searches_shorter_prefixes(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['contributions', '--committee', 'Alex Lee for Asembly'], input='0\n')
  assert fake_powersearch['searches'] == ['Alex Lee for Asembly', 'Alex Lee for']

def test_committee_typo_cancel(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--committee', 'Alex Lee for Asembly'], input='0\n')
  assert result.exit_code == 1
  assert 'Query returned zero rows' in result.output
  assert len(fake_powersearch['urls']) == 1

def test_committee_typo_not_interactive_lists_suggestions(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: False)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--committee', 'Alex Lee for Asembly'])
  assert result.exit_code == 1
  assert 'Did you mean one of these?' in result.output
  assert _GOOD_NAME in result.output
  assert len(fake_powersearch['urls']) == 1

def test_committee_no_suggestions(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--committee', 'Nonexistent Committee'])
  assert result.exit_code == 1
  assert 'Did you mean' not in result.output
  assert 'Query returned zero rows' in result.output

def test_committee_silent_skips_suggestions(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--committee', 'Alex Lee for Asembly', '--silent'])
  assert result.exit_code == 0
  assert fake_powersearch['searches'] == []

def test_ie_committee_typo_prompts(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  monkeypatch.setattr(cli_module, 'fetch_lines', lambda url, ua, v: ['', ''])
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['ie', '--committee', 'Alex Lee for Asembly'], input='0\n')
  assert 'Did you mean one of these?' in result.output

def test_contributions_committee_id_filters_by_id(fake_powersearch):
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['contributions', '--committee', '1380675', '--silent'])
  assert 'RecipientCommitteeID' in fake_powersearch['urls'][0]
  assert 'RecipientCommitteeNameNormalized' not in fake_powersearch['urls'][0]

def test_measure_can_only_be_given_once(fake_powersearch):
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['ie', '-m', 'Prop 1', '-m', 'Prop 2', '--silent'])
  # click keeps the last value of a non-repeatable option, so only Prop 2 is sent
  assert 'propositionname=Prop%202&' in fake_powersearch['urls'][0]
  assert 'Prop%201' not in fake_powersearch['urls'][0]

def test_contributions_rejects_single_day_range():
  runner = CliRunner()
  result = runner.invoke(cli, ['contributions', '--from-date', '2025-01-15', '--to-date', '2025-01-15'])
  assert result.exit_code == 2
  assert "can't be the same day" in result.output

class _FakeResponse:
  def __init__(self, status_code, text=''):
    self.status_code = status_code
    self.text = text

def test_server_error_suggests_narrowing_query(monkeypatch):
  monkeypatch.setattr(cli_module.requests, 'get', lambda *a, **k: _FakeResponse(500))
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '-e', '2025-2026'])
  assert result.exit_code == 1
  assert 'HTTP 500' in result.output
  assert 'Query returned zero rows' not in result.output

def test_server_error_with_silent_does_not_fail(monkeypatch):
  monkeypatch.setattr(cli_module.requests, 'get', lambda *a, **k: _FakeResponse(500))
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '-e', '2025-2026', '--silent'])
  assert result.exit_code == 0

def test_contributions_measure_rejects_candidate_and_office():
  runner = CliRunner()
  for option in (['--candidate', 'Lee, Alex'], ['--office', 'Governor']):
    result = runner.invoke(cli, ['contributions', '--measure', 'PROPOSITION 039', *option])
    assert result.exit_code == 2
    assert '--measure cannot be combined' in result.output

def test_contributions_position_requires_measure():
  runner = CliRunner()
  result = runner.invoke(cli, ['contributions', '-e', '2025-2026', '--position', 'support'])
  assert result.exit_code == 2
  assert '--position only works with --measure' in result.output

def test_contributions_measure_with_position(fake_powersearch):
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['contributions', '--measure', _PROP_39, '--position', 'oppose', '--silent'])
  assert 'smry_propositions.Target' in fake_powersearch['urls'][0]
  assert 'PositionID+%3D+2' in fake_powersearch['urls'][0]

def test_measure_exact_title_is_used_without_prompt(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--measure', _PROP_39.lower(), '--silent'])
  assert 'Did you mean' not in result.output
  assert 'PROPOSITION+039+-+ESTABLISHES' in fake_powersearch['urls'][0]  # case fixed to match PowerSearch

def test_measure_suggestions_prompt(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '--measure', 'prop 39'], input='1\n')
  assert 'Did you mean one of these?' in result.output
  assert f'1. 2026-11-03  {_PROP_39}' in result.output
  assert f'Using ballot measure "{_PROP_39}"' in result.output
  assert 'PROPOSITION+039+-+ESTABLISHES' in fake_powersearch['urls'][0]

def test_measure_suggestions_cancel_skips_download(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: True)
  runner = CliRunner()
  result = runner.invoke(cli, ['contributions', '--measure', 'prop 39'], input='0\n')
  assert result.exit_code == 1
  assert 'Cancelled' in result.output
  assert fake_powersearch['urls'] == []

def test_measure_suggestions_not_interactive(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, '_is_interactive', lambda: False)
  runner = CliRunner()
  result = runner.invoke(cli, ['contributions', '--measure', 'prop 39'])
  assert result.exit_code == 1
  assert 'without the election date' in result.output
  assert fake_powersearch['urls'] == []

def test_measure_with_no_suggestions(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['contributions', '--measure', 'nothing like this'])
  assert result.exit_code == 1
  assert 'powersearch-download search --measures' in result.output

def test_measure_list_unavailable_downloads_anyway(fake_powersearch, monkeypatch):
  def failing_load(user_agent):
    raise cli_module.requests.ConnectionError('down')
  monkeypatch.setattr(cli_module, 'load_measures', failing_load)
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['contributions', '--measure', 'prop 39', '--silent'])
  assert len(fake_powersearch['urls']) == 1

def test_ie_measure_is_not_checked(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, 'load_measures', lambda *a, **k: pytest.fail('IE measures should not be checked'))
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['ie', '--measure', 'Prop 50 - ACA 8', '--silent'])

def test_search_both(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'Alex Lee'])
  assert result.exit_code == 0
  assert 'Committees (ID  name)\n  1  Alex Lee for State Assembly 2024' in result.output
  assert 'Ballot measures (election  title)\n  (none)' in result.output

def test_search_measures_only(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'prop 39 2026', '--measures'])
  assert result.exit_code == 0
  assert result.output.strip() == f'2026-11-03  {_PROP_39}'
  assert fake_powersearch['searches'] == []  # committees weren't searched

def test_search_measures_without_query_lists_all(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', '--measures'])
  assert result.exit_code == 0
  assert len(result.output.strip().splitlines()) == len(_MEASURES)

def test_search_committees_only(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'Alex Lee', '--committees'])
  assert result.exit_code == 0
  assert result.output.splitlines()[0] == f'1  {_GOOD_NAME}'
  assert 'Ballot measures' not in result.output

def test_search_requires_query(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search'])
  assert result.exit_code == 2

def test_search_no_match(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'nothing like this'])
  assert result.exit_code == 1
  assert 'Nothing matches' in result.output
  assert f'Searched {len(_MEASURES)} ballot measures from 2012-2026' in result.output
  assert "PowerSearch's end" in result.output

def test_search_no_match_committees_only_skips_measure_note(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'nothing like this', '--committees'])
  assert result.exit_code == 1
  assert 'Nothing matches' in result.output
  assert 'ballot measures from' not in result.output

def test_search_measures_downloads_latest_list(fake_powersearch):
  runner = CliRunner()
  runner.invoke(cli, ['search', 'prop 39', '--measures'])
  runner.invoke(cli, ['search', 'prop 39'])
  assert fake_powersearch['measure_downloads'] == 2

def test_search_committees_only_skips_measure_download(fake_powersearch):
  runner = CliRunner()
  runner.invoke(cli, ['search', 'Alex Lee', '--committees'])
  assert fake_powersearch['measure_downloads'] == 0

def test_search_cache_only_skips_download(fake_powersearch):
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'prop 39 2026', '--measures', '--cache-only'])
  assert result.exit_code == 0
  assert result.output.strip() == f'2026-11-03  {_PROP_39}'
  assert fake_powersearch['measure_downloads'] == 0

def test_search_cache_only_without_saved_list(fake_powersearch, monkeypatch):
  monkeypatch.setattr(cli_module, 'read_cached_measures', lambda: None)
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'prop 39', '--measures', '--cache-only'])
  assert result.exit_code == 1
  assert "There's no saved list" in result.output

def test_search_falls_back_to_saved_list_when_download_fails(fake_powersearch, monkeypatch):
  def failing_refresh(user_agent):
    raise cli_module.requests.ConnectionError('down')
  monkeypatch.setattr(cli_module, 'refresh_measures', failing_refresh)
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'prop 39 2026', '--measures'])
  assert result.exit_code == 0
  assert "Couldn't download the latest ballot measures" in result.output
  assert _PROP_39 in result.output

def test_search_fails_when_download_fails_and_no_saved_list(fake_powersearch, monkeypatch):
  def failing_refresh(user_agent):
    raise cli_module.requests.ConnectionError('down')
  monkeypatch.setattr(cli_module, 'refresh_measures', failing_refresh)
  monkeypatch.setattr(cli_module, 'read_cached_measures', lambda: None)
  runner = CliRunner()
  result = runner.invoke(cli, ['search', 'prop 39', '--measures'])
  assert result.exit_code == 1
  assert "Couldn't download the list of ballot measures" in result.output

def test_csv_is_saved_as_utf8(fake_powersearch, monkeypatch):
  csv_lines = ['Recipient Name,Recipient Committee', 'LIMÓN,Committee for Ñandú', 'x'] + [''] * 8
  monkeypatch.setattr(cli_module, 'fetch_lines', lambda url, user_agent, verbose: csv_lines)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '-e', '2025-2026'])
    saved = open('contributions.csv', 'rb').read()
  assert result.exit_code == 0, result.output
  assert 'LIMÓN,Committee for Ñandú'.encode('utf-8') in saved
  assert b'\r' not in saved  # no line ending conversion

def test_saved_count_matches_file(fake_powersearch, monkeypatch):
  response = ['Recipient Name,Amount', 'A,1', 'B,2', 'C,3', '', '', '"Search criteria used to create this report:"', '"Contributor(s): All"', '"Recipient(s): Ballot measure: X"', '"Ballot Position: OPPOSE"', '"Exclude Allied Committees: No"', '']
  monkeypatch.setattr(cli_module, 'fetch_lines', lambda url, user_agent, verbose: response)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['contributions', '-e', '2025-2026'])
    saved = open('contributions.csv', encoding='utf-8').read()
  assert 'Saved 3 rows' in result.output
  assert saved == 'Recipient Name,Amount\nA,1\nB,2\nC,3\n'

def test_ie_download_keeps_last_rows(fake_powersearch, monkeypatch):
  response = ['Candidate,Amount'] + [f'Steyer,{i}' for i in range(25)] + ['']
  monkeypatch.setattr(cli_module, 'fetch_lines', lambda url, user_agent, verbose: response)
  runner = CliRunner()
  with runner.isolated_filesystem():
    result = runner.invoke(cli, ['ie', '--candidate', 'Steyer, Tom'])
    saved = open('ie.csv', encoding='utf-8').read().splitlines()
  assert 'Saved 25 rows' in result.output
  assert len(saved) == 26 and saved[-1] == 'Steyer,24'

def test_version():
  from importlib.metadata import version
  runner = CliRunner()
  result = runner.invoke(cli, ['--version'])
  assert result.exit_code == 0
  assert result.output.strip().endswith(version('powersearch-download'))

def test_office_must_be_a_powersearch_office():
  runner = CliRunner()
  for subcommand in ('contributions', 'ie'):
    result = runner.invoke(cli, [subcommand, '--office', 'Assembly'])
    assert result.exit_code == 2
    assert '"Assembly" isn\'t an office PowerSearch can filter by' in result.output
    assert '  State Assembly\n' in result.output
    assert '  Supreme Court Justice' in result.output

def test_office_ignores_case_and_uses_powersearch_spelling(fake_powersearch):
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['contributions', '--office', 'state ASSEMBLY', '-e', '2025-2026', '--silent'])
  assert 'State+Assembly' in fake_powersearch['urls'][0]

def test_ie_office_uses_powersearch_spelling(fake_powersearch):
  runner = CliRunner()
  with runner.isolated_filesystem():
    runner.invoke(cli, ['ie', '--office', 'attorney general', '--silent'])
  assert 'candidateoffice=Attorney%20General&' in fake_powersearch['urls'][0]
