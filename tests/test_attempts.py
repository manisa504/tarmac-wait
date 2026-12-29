"""Small invented rows with the shapes that the source uses for returns to the gate."""
import numpy as np
import pandas as pd

from tarmac_wait.attempts import attempts, landings
from tarmac_wait.model import minutes_until


def row(**x):
    base = {"FlightDate": "2021-07-02", "Reporting_Airline": "X1", "Flight_Number_Reporting_Airline": 1, "Origin": "AAA", "Dest": "BBB", "CRSDepTime": 1000, "DepTime": 1010.0, "DepDelay": 10.0,
            "TaxiOut": 20.0, "Cancelled": 0, "Distance": 500, "CRSArrTime": 1100, "CRSElapsedTime": 120.0, "ArrDelay": 5.0, "TaxiIn": 6.0, "FirstDepTime": np.nan, "TotalAddGTime": np.nan, "LongestAddGTime": np.nan}
    return base | x


def test_a_normal_flight_has_one_attempt():
    a = attempts(pd.DataFrame([row()]))
    assert a[["out", "end", "how"]].values.tolist() == [[1440 + 610, 1440 + 630, "off"]]


def test_a_flight_that_came_back_has_two_attempts():
    a = attempts(pd.DataFrame([row(DepTime=1400.0, DepDelay=240.0, FirstDepTime=955.0, TotalAddGTime=75.0, LongestAddGTime=75.0)])).sort_values("out")
    assert a[["out", "end", "how"]].values.tolist() == [[1440 + 595, 1440 + 670, "back"], [1440 + 840, 1440 + 860, "off"]]


def test_a_cancelled_flight_that_left_the_gate_is_a_return():
    a = attempts(pd.DataFrame([row(TaxiOut=np.nan, Cancelled=1, FirstDepTime=1010.0, TotalAddGTime=130.0, LongestAddGTime=130.0)]))
    assert a[["out", "end", "how"]].values.tolist() == [[1440 + 610, 1440 + 740, "back"]]


def test_two_returns_have_no_known_end():
    a = attempts(pd.DataFrame([row(DepTime=1400.0, DepDelay=240.0, FirstDepTime=955.0, TotalAddGTime=90.0, LongestAddGTime=60.0)]))
    assert sorted(a.how) == ["off", "unknown"]


def test_a_landing_uses_the_clock_of_the_arrival_airport():
    # 10:00 plus two hours is shown as 11:00, so the arrival airport is one hour behind
    assert landings(pd.DataFrame([row()])).on.tolist() == [1440 + 660 + 5 - 6]


def test_minutes_until():
    p = np.array([[0.2, 0.6, 0.9], [0.1, 0.2, 0.3]])
    assert np.allclose(minutes_until(p, 0.5, (10, 20, 30)), [17.5, np.nan], equal_nan=True)
