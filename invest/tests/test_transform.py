import numpy as np
import pandas as pd
import pytest
from indicators.transform import calculate_series

@pytest.mark.parametrize("frequency,year_window", [
    ("daily", 252), ("weekly", 52), ("monthly", 12), ("quarterly", 4),
])
def test_year_change_uses_native_observation_window(frequency, year_window):
    values = np.arange(year_window + 2, dtype=float) + 100
    frame = pd.DataFrame({"value": values}, index=pd.date_range("2000-01-01", periods=len(values)))
    result = calculate_series(frame, frequency, "absolute")
    assert result["change_1y"].iloc[-1] == year_window

def test_absolute_change_for_rates_and_spreads():
    frame = pd.DataFrame({"value": [3.0, 3.5, 4.0, 4.5, 5.0]})
    frame.index = pd.date_range("2020-01-01", periods=5)
    result = calculate_series(frame, "daily", "absolute")
    assert result["change_short"].isna().all()  # daily short horizon is five observations

def test_invalid_frequency_fails_clearly():
    frame = pd.DataFrame({"value": [1.0, 2.0]})
    with pytest.raises(ValueError, match="Unsupported frequency"):
        calculate_series(frame, "annual", "percent")
