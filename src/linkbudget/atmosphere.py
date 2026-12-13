"""Atmospheric attenuation on a slant path, using the ITU-R models from the ``itur`` package."""

from __future__ import annotations

import warnings


def slant_path_losses(
    lat_deg: float,
    lon_deg: float,
    freq_ghz: float,
    elevation_deg: float,
    percent_time: float,
    antenna_diameter_m: float,
    efficiency: float = 0.6,
) -> dict[str, float]:
    """Gas, cloud, rain and scintillation attenuation (dB) exceeded for ``percent_time`` % of an average year.

    ``percent_time`` = 0.1 corresponds to 99.9 % availability. Implements ITU-R P.618
    (rain, scintillation, combination), P.676 (gases) and P.840 (clouds) via ``itur``.
    """
    import itur  # imported lazily: it loads large ITU-R data maps

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        gas, cloud, rain, scint, total = itur.atmospheric_attenuation_slant_path(
            lat_deg,
            lon_deg,
            freq_ghz,
            elevation_deg,
            percent_time,
            antenna_diameter_m,
            eta=efficiency,
            return_contributions=True,
        )
    return {
        "gas": float(gas.value),
        "cloud": float(cloud.value),
        "rain": float(rain.value),
        "scintillation": float(scint.value),
        "total": float(total.value),
    }
