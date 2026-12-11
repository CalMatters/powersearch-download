import pytest
import requests

from powersearchdownload import measures as measures_module
from powersearchdownload.measures import describe_measures, load_measures, read_cached_measures, refresh_measures, search_measures
from powersearchdownload.powersearch import parse_ballot_measures

# The start of the real dropdown on PowerSearch's advanced search page
_PAGE = '''<select id="propositions_list" name="proposition_list" class="caps_select3"><OPTION VALUE="ALL">All ballot measures</OPTION><OPTION VALUE="ALL#2026-11-03">Nov 3, 2026 ballot measures</OPTION><OPTION VALUE="2026-11-03#PROPOSITION 001 - SB 417 (LIM&Oacute;N) THE VETERANS AND AFFORDABLE HOUSING BOND ACT OF 2026 (CH. 16, 2026)">&nbsp;PROPOSITION 001</OPTION><OPTION VALUE="2026-11-03#PROPOSITION 039 - ESTABLISHES ADDITIONAL VOTER IDENTIFICATION AND CITIZENSHIP VERIFICATION REQUIREMENTS. INITIATIVE CONSTITUTIONAL AMENDMENT.">&nbsp;PROPOSITION 039</OPTION><OPTION VALUE="2012-11-06#PROPOSITION 039 - TAX TREATMENT FOR MULTISTATE BUSINESSES. CLEAN ENERGY AND ENERGY EFFICIENCY FUNDING. INITIATIVE STATUTE.">&nbsp;PROPOSITION 039</OPTION><OPTION VALUE="2002-03-05#PROP 43 - RIGHT TO HAVE VOTE COUNTED. ACA 9. (2001).">&nbsp;PROP 43</OPTION></select>
<select id="position" name="position"><option value="B">Both support &amp; oppose</option></select>'''

MEASURES = parse_ballot_measures(_PAGE)

def test_parse_ballot_measures():
  assert len(MEASURES) == 4  # The two "ALL" options are skipped
  assert MEASURES[0] == {"election": "2026-11-03", "title": "PROPOSITION 001 - SB 417 (LIMÓN) THE VETERANS AND AFFORDABLE HOUSING BOND ACT OF 2026 (CH. 16, 2026)"}
  assert MEASURES[3]["title"].startswith("PROP 43 - ")

def test_parse_ballot_measures_without_dropdown():
  assert parse_ballot_measures('<html></html>') == []

@pytest.mark.parametrize('query, expected_elections', [
  ('prop 39', ['2026-11-03', '2012-11-06']),
  ('Proposition 39 2026', ['2026-11-03']),
  ('39', ['2026-11-03', '2012-11-06']),
  ('43', ['2002-03-05']),
  ('voter identification', ['2026-11-03']),
  ('prop 39 nonsense', ['2026-11-03', '2012-11-06']),  # drops unmatched words from the end
  ('nothing like this', []),
])
def test_search_measures(query, expected_elections):
  assert [m['election'] for m in search_measures(query, MEASURES)] == expected_elections

@pytest.fixture
def temp_cache(monkeypatch, tmp_path):
  monkeypatch.setattr(measures_module, 'cache_path', lambda: str(tmp_path / 'measures.json'))
  fetches = []
  def fake_fetch(user_agent):
    fetches.append(1)
    return MEASURES
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', fake_fetch)
  return fetches

def test_load_measures_uses_cache(temp_cache):
  assert load_measures('ua') == MEASURES
  assert load_measures('ua') == MEASURES
  assert len(temp_cache) == 1  # second call read the cache

def test_refresh_measures_always_downloads_and_saves(temp_cache):
  load_measures('ua')
  assert refresh_measures('ua') == MEASURES
  assert len(temp_cache) == 2
  assert read_cached_measures() == MEASURES

def test_refresh_measures_keeps_saved_list_when_page_is_empty(temp_cache, monkeypatch):
  refresh_measures('ua')
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', lambda user_agent: [])
  with pytest.raises(ValueError):
    refresh_measures('ua')
  assert read_cached_measures() == MEASURES

def test_refresh_measures_keeps_saved_list_when_page_lists_far_fewer(temp_cache, monkeypatch):
  refresh_measures('ua')
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', lambda user_agent: MEASURES[:1])
  with pytest.raises(ValueError, match='only 1 ballot measures, far fewer than the 4'):
    refresh_measures('ua')
  assert read_cached_measures() == MEASURES

def test_refresh_measures_accepts_slightly_smaller_list(temp_cache, monkeypatch):
  refresh_measures('ua')
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', lambda user_agent: MEASURES[:2])
  assert refresh_measures('ua') == MEASURES[:2]
  assert read_cached_measures() == MEASURES[:2]

def test_load_measures_falls_back_when_page_lists_far_fewer(temp_cache, monkeypatch):
  load_measures('ua')
  monkeypatch.setattr(measures_module.time, 'time', lambda: 10**12)
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', lambda user_agent: MEASURES[:1])
  assert load_measures('ua') == MEASURES

@pytest.mark.parametrize('measures, expected', [
  (MEASURES, '4 ballot measures from 2002-2026'),
  (MEASURES[:1], '1 ballot measure from 2026'),
  ([], '0 ballot measures'),
])
def test_describe_measures(measures, expected):
  assert describe_measures(measures) == expected

def test_read_cached_measures_without_cache(temp_cache):
  assert read_cached_measures() is None

def test_load_measures_refetches_stale_cache(temp_cache, monkeypatch):
  load_measures('ua')
  monkeypatch.setattr(measures_module.time, 'time', lambda: 10**12)
  load_measures('ua')
  assert len(temp_cache) == 2

def test_load_measures_falls_back_to_stale_cache(temp_cache, monkeypatch):
  load_measures('ua')
  monkeypatch.setattr(measures_module.time, 'time', lambda: 10**12)
  def failing_fetch(user_agent):
    raise requests.ConnectionError('down')
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', failing_fetch)
  assert load_measures('ua') == MEASURES

def test_load_measures_without_cache_raises(temp_cache, monkeypatch):
  def failing_fetch(user_agent):
    raise requests.ConnectionError('down')
  monkeypatch.setattr(measures_module, 'fetch_ballot_measures', failing_fetch)
  with pytest.raises(requests.ConnectionError):
    load_measures('ua')

def test_cache_path_uses_os_cache_folder(monkeypatch):
  monkeypatch.delenv(measures_module.CACHE_DIR_ENV_VAR, raising=False)
  monkeypatch.setattr(measures_module.platformdirs, 'user_cache_dir', lambda appname, appauthor: f'/os-cache/{appname}')
  assert measures_module.cache_path() == '/os-cache/powersearch-download/measures.json'

def test_cache_path_env_var_override(monkeypatch, tmp_path):
  monkeypatch.setenv(measures_module.CACHE_DIR_ENV_VAR, str(tmp_path))
  assert measures_module.cache_path() == str(tmp_path / 'measures.json')
