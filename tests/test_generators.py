# month of a change in the record of the power plants, with three made-up generators

import pandas as pd

from experiments.generators import count_moments


def make_row(generator, report, valid_until, status, capacity, name):
    return {"report_date": pd.Timestamp(report).date(), "valid_until_date": pd.Timestamp(valid_until).date(),
            "plant_id_eia": "1", "generator_id": generator, "operational_status": status, "capacity_mw": capacity,
            "plant_name_eia": name, "data_maturity": "monthly_update"}


def test_moments():
    changes = pd.DataFrame([
        # capacity changes in the report that calls the generator existing, the name one month later
        make_row("A", "2023-01-01", "2024-03-01", "proposed", "100", "Sun One"),
        make_row("A", "2024-03-01", "2024-04-01", "existing", "96", "Sun One"),
        make_row("A", "2024-04-01", "2027-01-01", "existing", "96", "Sun One Solar"),
        # capacity changes while the generator is still planned
        make_row("B", "2023-01-01", "2023-09-01", "proposed", "50", "Wind Two"),
        make_row("B", "2023-09-01", "2024-06-01", "proposed", "60", "Wind Two"),
        make_row("B", "2024-06-01", "2027-01-01", "existing", "60", "Wind Two"),
        # still planned in the new copy, not counted
        make_row("C", "2023-01-01", "2027-01-01", "proposed", "10", "Gas Three"),
    ])
    result = count_moments(changes, "2023-06-01", "2026-06-01")
    assert result["n_built"] == 2
    assert result["moments"]["capacity_mw"] == {"changed": 2, "before": 0.5, "same_report": 0.5, "after": 0.0}
    assert result["moments"]["plant_name_eia"] == {"changed": 1, "before": 0.0, "same_report": 0.0, "after": 1.0}
