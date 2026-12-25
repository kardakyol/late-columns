# counts of the official SBA files that another project has published, with a made-up record

import json

import pandas as pd

from experiments.sba_official_files import compare_counts, count_terms, load_published_counts


def test_published_counts(tmp_path):
    record = {"publication": {
        "earlier": {"file": "FOIA_7a_FY2020_Present_asof_260630.csv"},
        "tier_2": {"earlier": {"term_shares": {"LoanStatus": {
            "CHGOFF": {"rows": 3, "not a multiple of 12": {"count": 2}},
            "PIF": {"rows": 2, "not a multiple of 12": {"count": "suppressed"}},
        }}}},
    }}
    path = str(tmp_path / "record.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f)
    file, official = load_published_counts(path)
    assert file == "FOIA_7a_FY2020_Present_asof_260630.csv"
    assert official["PIF"] == {"n_loans": 2, "n_unusual": None}   # a count that was not published

    loans = pd.DataFrame({
        "ApprovalFY": [2019, 2020, 2020, 2021, 2021, 2022],
        "LoanStatus": ["CHGOFF", "CHGOFF", "CHGOFF", "CHGOFF", "P I F", "PIF"],
        "TermInMonths": [37, 37, 120, 51, 84, 85],
    })
    here = count_terms(loans, 2020)   # the loan of 2019 is in the other official file
    assert here == {"CHGOFF": {"n_loans": 3, "n_unusual": 2}, "PIF": {"n_loans": 2, "n_unusual": 1}}
    assert compare_counts(official, here) == (3, 3)
