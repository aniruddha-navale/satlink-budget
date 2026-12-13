import math

import pytest

from linkbudget.geometry import R_GEO, WGS84_A, geo_look_angles
from linkbudget.rf import (
    BOLTZMANN_DBW,
    antenna_gain,
    free_space_path_loss,
    half_power_beamwidth,
    noise_figure_to_temperature,
    sky_noise_increase,
)


def test_boltzmann_constant_in_db():
    assert BOLTZMANN_DBW == pytest.approx(-228.6, abs=0.01)


def test_free_space_path_loss_matches_textbook_formula():
    # 92.45 + 20 log10(d_km) + 20 log10(f_GHz) is the usual engineering form.
    d, f = 35786.0, 12.0
    assert free_space_path_loss(d, f) == pytest.approx(92.45 + 20 * math.log10(d) + 20 * math.log10(f), abs=0.01)


def test_path_loss_grows_6db_per_doubling():
    assert free_space_path_loss(2000, 10) - free_space_path_loss(1000, 10) == pytest.approx(6.02, abs=0.01)
    assert free_space_path_loss(1000, 20) - free_space_path_loss(1000, 10) == pytest.approx(6.02, abs=0.01)


def test_antenna_gain_and_beamwidth():
    # 1.2 m dish at 12 GHz with 60 % efficiency: about 41.4 dBi and 1.46 deg beamwidth.
    assert antenna_gain(1.2, 12.0, 0.6) == pytest.approx(41.4, abs=0.1)
    assert half_power_beamwidth(1.2, 12.0) == pytest.approx(1.46, abs=0.01)


def test_noise_figure_conversion():
    assert noise_figure_to_temperature(0.0) == pytest.approx(0.0)
    assert noise_figure_to_temperature(3.0103) == pytest.approx(290.0, rel=1e-4)


def test_sky_noise_increase_limits():
    assert sky_noise_increase(0.0) == pytest.approx(0.0)
    assert sky_noise_increase(100.0) == pytest.approx(275.0, rel=1e-6)
    assert sky_noise_increase(3.0) == pytest.approx(275.0 * (1 - 10 ** -0.3))


def test_subsatellite_point_is_straight_up():
    az, el, rng = geo_look_angles(0.0, 19.2, 19.2)
    assert el == pytest.approx(90.0, abs=1e-6)
    assert rng == pytest.approx(R_GEO - WGS84_A, abs=1e-6)


def test_luxembourg_to_19_2_east():
    # Dishes in Luxembourg pointing at 19.2 E look south-south-east at about 32 deg.
    az, el, rng = geo_look_angles(49.6116, 6.1319, 19.2, 0.3)
    assert 160 < az < 166
    assert 31 < el < 33
    assert 38000 < rng < 39000


def test_satellite_below_horizon_has_negative_elevation():
    assert geo_look_angles(49.6, 6.1, -170.0)[1] < 0
