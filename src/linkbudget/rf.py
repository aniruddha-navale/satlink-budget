"""Basic radio-frequency relations, all in decibel units."""

from __future__ import annotations

import math

C = 299_792_458.0  # speed of light, m/s
BOLTZMANN_DBW = 10 * math.log10(1.380649e-23)  # -228.6 dBW/K/Hz
T0 = 290.0  # reference temperature, K
T_MEDIUM = 275.0  # mean physical temperature of rain and clouds, K (ITU-R P.618)


def db(x: float) -> float:
    return 10 * math.log10(x)


def from_db(x_db: float) -> float:
    return 10 ** (x_db / 10)


def free_space_path_loss(distance_km: float, freq_ghz: float) -> float:
    """Free-space path loss in dB: 20 log10(4 pi d f / c)."""
    return 20 * math.log10(4 * math.pi * distance_km * 1e3 * freq_ghz * 1e9 / C)


def antenna_gain(diameter_m: float, freq_ghz: float, efficiency: float = 0.6) -> float:
    """Boresight gain of a parabolic antenna in dBi."""
    wavelength = C / (freq_ghz * 1e9)
    return db(efficiency * (math.pi * diameter_m / wavelength) ** 2)


def half_power_beamwidth(diameter_m: float, freq_ghz: float) -> float:
    """Approximate 3 dB beamwidth of a parabolic antenna in degrees (70 lambda / D)."""
    return 70 * (C / (freq_ghz * 1e9)) / diameter_m


def noise_figure_to_temperature(nf_db: float) -> float:
    """Equivalent noise temperature (K) of a device with noise figure ``nf_db``."""
    return T0 * (from_db(nf_db) - 1)


def sky_noise_increase(attenuation_db: float, t_medium: float = T_MEDIUM) -> float:
    """Extra antenna noise (K) caused by an absorbing atmosphere: Tm (1 - 10^(-A/10))."""
    return t_medium * (1 - from_db(-attenuation_db))
