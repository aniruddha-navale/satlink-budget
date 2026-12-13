from pathlib import Path

import pytest

from linkbudget.budget import compute
from linkbudget.cli import load
from linkbudget.rf import BOLTZMANN_DBW, db

EXAMPLE = Path(__file__).parents[1] / "examples" / "ku_band_dth_luxembourg.yaml"


@pytest.fixture
def link():
    return load(EXAMPLE)


def test_clear_sky_budget_adds_up(link):
    r = compute(link, include_atmosphere=False)
    expected_cn0 = (
        r.value("Satellite EIRP")
        - r.value("Free-space path loss")
        - r.value("Pointing and other losses")
        + r.value("G/T")
        - BOLTZMANN_DBW
    )
    assert r.value("C/N0") == pytest.approx(expected_cn0, abs=1e-9)
    assert r.esn0_db == pytest.approx(expected_cn0 - db(link.symbol_rate_msps * 1e6), abs=1e-9)
    assert r.margin_db == pytest.approx(
        r.esn0_db - link.required_esn0_db - link.implementation_margin_db, abs=1e-9
    )


def test_clear_sky_noise_temperature(link):
    r = compute(link, include_atmosphere=False)
    assert r.value("System noise temperature") == pytest.approx(
        link.antenna_noise_temp_k + link.lna_noise_temp_k
    )


def test_atmosphere_reduces_margin(link):
    clear = compute(link, include_atmosphere=False)
    rainy = compute(link, percent_time=0.1)
    assert rainy.value("Total atmospheric loss") > 0
    assert rainy.margin_db < clear.margin_db
    # Rain also raises the noise temperature, so the margin drops by more than the loss.
    drop = clear.margin_db - rainy.margin_db
    assert drop > rainy.value("Total atmospheric loss")


def test_higher_availability_needs_more_margin(link):
    margins = [compute(link, p).margin_db for p in (1.0, 0.1, 0.01)]
    assert margins[0] > margins[1] > margins[2]


def test_satellite_below_horizon_is_rejected(link):
    link.satellite_lon = -170.0
    with pytest.raises(ValueError):
        compute(link)
