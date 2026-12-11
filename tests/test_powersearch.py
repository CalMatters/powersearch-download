from powersearchdownload.powersearch import count_records, create_contribution_download_url, create_ie_download_url, strip_footer, _serialize_list, _serialize_dict

def test__serialize_list():
  _EXPECTED = 'a:2:{i:0;s:4:"key1";i:1;s:4:"key2";}'
  values = {"key1": "value1", "key2": "value2"}
  actual = _serialize_list(values)
  assert actual == _EXPECTED
  
def test__serialize_dict():
  _EXPECTED = 'a:2:{s:4:"key1";s:6:"value1";s:4:"key2";s:6:"value2";}'
  values = {"key1": "value1", "key2": "value2"}
  actual = _serialize_dict(values)
  assert actual == _EXPECTED

def test_create_download_url_for_contributions_beccerra():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+smry_candidates.RecipientCandidateNameNormalized+%3D+%3F+AND+contributions_search.CandidateContribution+%3D+%27Y%27&d=a%3A1%3A%7Bi%3A0%3Bs%3A15%3A%22BECERRA%2C+XAVIER%22%3B%7D&c=a%3A4%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A26%3A%22Candidate%3A+BECERRA%2C+XAVIER%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A3%3A%22All%22%3B%7D'''
  actual = create_contribution_download_url(candidate="Becerra, Xavier")
  assert actual == _EXPECTED

def test_create_download_url_for_contributions_beccerra_gov():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+smry_candidates.RecipientCandidateNameNormalized+%3D+%3F+AND+smry_offices.RecipientCandidateOffice+%3D+%3F+AND+contributions_search.CandidateContribution+%3D+%27Y%27&d=a%3A2%3A%7Bi%3A0%3Bs%3A15%3A%22BECERRA%2C+XAVIER%22%3Bi%3A1%3Bs%3A8%3A%22Governor%22%3B%7D&c=a%3A5%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A26%3A%22Candidate%3A+BECERRA%2C+XAVIER%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A3%3A%22All%22%3Bs%3A18%3A%2203Recipient_Office%22%3Bs%3A8%3A%22Governor%22%3B%7D'''
  actual = create_contribution_download_url(candidate="Becerra, Xavier", office="Governor")
  assert actual == _EXPECTED
  
def test_create_download_url_for_contributions_state_assembly_2025_2026():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+smry_offices.RecipientCandidateOffice+%3D+%3F+AND+contributions_search.CandidateContribution+%3D+%27Y%27+AND+%28contributions_search.ElectionCycle+%3D+%3F%29&d=a%3A2%3A%7Bi%3A0%3Bs%3A14%3A%22State+Assembly%22%3Bi%3A1%3Bs%3A4%3A%222025%22%3B%7D&c=a%3A6%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A14%3A%22All+candidates%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A0%3A%22%22%3Bs%3A18%3A%2203Recipient_Office%22%3Bs%3A14%3A%22State+Assembly%22%3Bs%3A21%3A%2209Contribution_Cycles%22%3Bs%3A4%3A%222025%22%3B%7D'''
  actual = create_contribution_download_url(office="State Assembly", election_cycles=["2025-2026"])
  assert actual == _EXPECTED
  
def test_create_download_url_for_contributions_sos():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+smry_offices.RecipientCandidateOffice+%3D+%3F+AND+contributions_search.CandidateContribution+%3D+%27Y%27&d=a%3A1%3A%7Bi%3A0%3Bs%3A18%3A%22Secretary+of+State%22%3B%7D&c=a%3A5%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A14%3A%22All+candidates%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A3%3A%22All%22%3Bs%3A18%3A%2203Recipient_Office%22%3Bs%3A18%3A%22Secretary+of+State%22%3B%7D'''
  actual = create_contribution_download_url(office='Secretary of State')
  assert actual == _EXPECTED
  
_PROP_39 = "PROPOSITION 039 - ESTABLISHES ADDITIONAL VOTER IDENTIFICATION AND CITIZENSHIP VERIFICATION REQUIREMENTS. INITIATIVE CONSTITUTIONAL AMENDMENT."

def test_create_download_url_for_contributions_ballot_measure_both_positions():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+smry_propositions.Target+%3D+%3F+AND+contributions_search.BallotMeasureContribution+%3D+%27Y%27&d=a%3A1%3A%7Bi%3A0%3Bs%3A141%3A%22PROPOSITION+039+-+ESTABLISHES+ADDITIONAL+VOTER+IDENTIFICATION+AND+CITIZENSHIP+VERIFICATION+REQUIREMENTS.+INITIATIVE+CONSTITUTIONAL+AMENDMENT.%22%3B%7D&c=a%3A5%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A157%3A%22Ballot+measure%3A+PROPOSITION+039+-+ESTABLISHES+ADDITIONAL+VOTER+IDENTIFICATION+AND+CITIZENSHIP+VERIFICATION+REQUIREMENTS.+INITIATIVE+CONSTITUTIONAL+AMENDMENT.%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A3%3A%22All%22%3Bs%3A27%3A%2206Exclude_Allied_Committees%22%3Bs%3A2%3A%22No%22%3B%7D'''
  actual = create_contribution_download_url(ballot_measure=_PROP_39)
  assert actual == _EXPECTED

def test_create_download_url_for_contributions_ballot_measure_oppose():
  # Same filters as a PowerSearch "oppose" download, minus the optional election date
  actual = create_contribution_download_url(ballot_measure=_PROP_39, position="oppose")
  assert 'w=WHERE+smry_propositions.Target+%3D+%3F+AND+contributions_search.PositionID+%3D+2+AND+contributions_search.BallotMeasureContribution+%3D+%27Y%27&' in actual
  assert 's%3A17%3A%2204Ballot_Position%22%3Bs%3A6%3A%22OPPOSE%22' in actual

def test_create_download_url_for_contributions_ballot_measure_support_2025_2026():
  actual = create_contribution_download_url(ballot_measure=_PROP_39, position="support", election_cycles=["2025-2026"])
  assert 'w=WHERE+smry_propositions.Target+%3D+%3F+AND+contributions_search.PositionID+%3D+1+AND+contributions_search.BallotMeasureContribution+%3D+%27Y%27+AND+%28contributions_search.ElectionCycle+%3D+%3F%29&' in actual

def test_create_download_url_for_contributions_insurance_commissioner_2015_2016_2019_2020():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+smry_offices.RecipientCandidateOffice+%3D+%3F+AND+contributions_search.CandidateContribution+%3D+%27Y%27+AND+%28contributions_search.ElectionCycle+%3D+%3F+OR+contributions_search.ElectionCycle+%3D+%3F%29&d=a%3A3%3A%7Bi%3A0%3Bs%3A22%3A%22Insurance+Commissioner%22%3Bi%3A1%3Bs%3A4%3A%222019%22%3Bi%3A2%3Bs%3A4%3A%222015%22%3B%7D&c=a%3A6%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A14%3A%22All+candidates%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A0%3A%22%22%3Bs%3A18%3A%2203Recipient_Office%22%3Bs%3A22%3A%22Insurance+Commissioner%22%3Bs%3A21%3A%2209Contribution_Cycles%22%3Bs%3A10%3A%222019%2C+2015%22%3B%7D'''
  actual = create_contribution_download_url(office="Insurance Commissioner", election_cycles=['2015-2016', '2019-2020'])
  assert actual == _EXPECTED
  
def test_create_download_url_for_contributions_january_2026():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+%28contributions_search.TransactionDateEnd+%3E%3D+%3F+AND+contributions_search.TransactionDateEnd+%3C%3D+%3F%29&d=a%3A2%3A%7Bi%3A0%3Bs%3A10%3A%222026-01-01%22%3Bi%3A1%3Bs%3A10%3A%222026-01-31%22%3B%7D&c=a%3A5%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A0%3A%22%22%3Bs%3A20%3A%2208Contribution_Dates%22%3Bs%3A23%3A%222026-01-01+-+2026-01-31%22%3B%7D'''
  actual = create_contribution_download_url(from_date="2026-01-01", to_date="2026-01-31")
  assert actual == _EXPECTED

def test_create_download_url_for_contributions_to_committee():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+%28smry_committees.RecipientCommitteeNameNormalized+%3D+%3F%29&d=a%3A1%3A%7Bi%3A0%3Bs%3A32%3A%22Alex+Lee+for+State+Assembly+2024%22%3B%7D&c=a%3A4%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A43%3A%22Committee%3A+Alex+Lee+for+State+Assembly+2024%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A3%3A%22All%22%3B%7D'''
  actual = create_contribution_download_url(committee="Alex Lee for State Assembly 2024")
  assert actual == _EXPECTED

def test_create_download_url_for_contributions_to_committee_id():
  _EXPECTED = '''https://powersearch.sos.ca.gov/download_csv.php?w=WHERE+%28smry_committees.RecipientCommitteeID+%3D+%3F%29&d=a%3A1%3A%7Bi%3A0%3Bs%3A7%3A%221380675%22%3B%7D&c=a%3A4%3A%7Bs%3A16%3A%2200Contributor%28s%29%22%3Bs%3A3%3A%22All%22%3Bs%3A19%3A%2201Contributor_State%22%3Bs%3A3%3A%22All%22%3Bs%3A14%3A%2202Recipient%28s%29%22%3Bs%3A21%3A%22Committee+ID%3A+1380675%22%3Bs%3A31%3A%2207Contribution_Dates_and_Cycles%22%3Bs%3A3%3A%22All%22%3B%7D'''
  actual = create_contribution_download_url(committee_id="1380675")
  assert actual == _EXPECTED

def test_create_download_url_for_contributions_all_recipients_2025_2026():
  # No candidate, office, measure or committee: all recipients, not just candidates
  actual = create_contribution_download_url(election_cycles=["2025-2026"])
  assert 'w=WHERE+%28contributions_search.ElectionCycle+%3D+%3F%29&' in actual
  assert 'CandidateContribution' not in actual
  assert 's%3A14%3A%2202Recipient%28s%29%22%3Bs%3A3%3A%22All%22' in actual  # "02Recipient(s)" => "All"

def test_create_download_url_for_contributions_requires_a_filter():
  import pytest
  with pytest.raises(ValueError):
    create_contribution_download_url()

# IE
def test_create_download_url_for_ie_all():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?'''
  actual = create_ie_download_url()
  assert actual == _EXPECTED

def test_create_download_url_for_ie_specific_committee():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?expendername=Mobilizing%20Economic%20Transformation%20Across%20(Meta)%20California&'''
  actual = create_ie_download_url(committee="Mobilizing Economic Transformation Across (Meta) California")
  assert actual == _EXPECTED

def test_create_download_url_for_ie_specific_stance():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?stance=S&'''
  actual = create_ie_download_url(position="S")
  assert actual == _EXPECTED

def test_create_download_url_for_ie_specific_candidate():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?candidatename=Becerra,%20Xavier&'''
  actual = create_ie_download_url(candidate="Becerra, Xavier")
  assert actual == _EXPECTED

def test_create_download_url_for_ie_specific_office():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?candidateoffice=Attorney%20General&'''
  actual = create_ie_download_url(office="Attorney General")
  assert actual == _EXPECTED
  
def test_create_download_url_for_ie_specific_ballot_measure():
  _EXPECTED = 'https://powersearch.sos.ca.gov:3000/ie/csvDownload?propositionname=Prop%2050%20-%20ACA%208%20(RIVAS)%20CONGRESSIONAL%20REDISTRICTING.%20(RES.%20CH.%20156,%202025)&'
  actual = create_ie_download_url(measure="Prop 50 - ACA 8 (RIVAS) CONGRESSIONAL REDISTRICTING. (RES. CH. 156, 2025)")
  assert actual == _EXPECTED
  
def test_create_download_url_for_ie_ballot_measures_2025_2026():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?electioncycle=2025&'''
  actual = create_ie_download_url(election_cycles=['2025-2026'])
  assert actual == _EXPECTED
  
def test_create_download_url_for_ie_ballot_measures_2021_2022_2025_2026():
  _EXPECTED = '''https://powersearch.sos.ca.gov:3000/ie/csvDownload?electioncycle=2025,2021&'''
  actual = create_ie_download_url(election_cycles=['2021-2022', '2025-2026'])
  assert actual == _EXPECTED

# Footer removal. These are shaped like real PowerSearch responses.
_HEADER = '"Transaction Type","Cycle","Amount"'
_ROWS = ['"Monetary Contribution","2025","100"', '"Monetary Contribution","2025","200"']

def _footer(*settings):
  return ['', '', '"Search criteria used to create this report:"', *settings, '']

def test_strip_footer_committee_search():
  lines = [_HEADER, *_ROWS, *_footer('"Contributor(s): All"', '"Contributor State: All"', '"Recipient(s): Committee ID: 1380675"', '"Contribution Dates and Cycles: All"')]
  assert strip_footer(lines) == [_HEADER, *_ROWS]

def test_strip_footer_longer_measure_search():
  lines = [_HEADER, *_ROWS, *_footer('"Contributor(s): All"', '"Contributor State: All"', '"Recipient(s): Ballot measure: PROPOSITION 039"', '"Ballot Position: OPPOSE"', '"Exclude Allied Committees: No"', '"Contribution Cycles: 2025"')]
  assert strip_footer(lines) == [_HEADER, *_ROWS]

def test_strip_footer_ie_without_footer_keeps_every_row():
  ie_rows = [f'"Steyer, Tom",Governor,,O,"Committee {i}"' for i in range(25)]
  lines = ['"Candidate","Office","District","Position","Expender"', *ie_rows, '']
  assert strip_footer(lines) == ['"Candidate","Office","District","Position","Expender"', *ie_rows]

def test_strip_footer_windows_line_endings():
  lines = [_HEADER + '\r', *(r + '\r' for r in _ROWS), '\r', '"Search criteria used to create this report:"\r', '"Contributor(s): All"\r', '']
  assert strip_footer(lines) == [_HEADER + '\r', *(r + '\r' for r in _ROWS)]

def test_strip_footer_empty_response():
  assert strip_footer(['']) == []

def test_count_records():
  assert count_records([_HEADER, *_ROWS]) == 2
  assert count_records([_HEADER]) == 0
  assert count_records([]) == 0

def test_count_records_with_line_break_inside_a_field():
  assert count_records([_HEADER, '"Monetary Contribution","2025","100', '200"', _ROWS[1]]) == 2
