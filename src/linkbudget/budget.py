"""Downlink budget from a geostationary satellite to a ground terminal."""

from __future__ import annotations

from dataclasses import dataclass, field

from .atmosphere import slant_path_losses
from .geometry import geo_look_angles
from .rf import BOLTZMANN_DBW, antenna_gain, db, free_space_path_loss, sky_noise_increase


@dataclass
class Downlink:
    """Inputs of a GEO downlink. Powers in dBW, gains in dBi, temperatures in K."""

    name: str
    station_lat: float
    station_lon: float
    satellite_lon: float
    freq_ghz: float
    sat_eirp_dbw: float
    antenna_diameter_m: float
    symbol_rate_msps: float
    required_esn0_db: float
    station_alt_km: float = 0.0
    antenna_efficiency: float = 0.6
    antenna_noise_temp_k: float = 30.0
    lna_noise_temp_k: float = 75.0
    pointing_loss_db: float = 0.3
    other_losses_db: float = 0.5
    implementation_margin_db: float = 1.0


@dataclass
class Result:
    percent_time: float
    rows: list[tuple[str, float, str]] = field(default_factory=list)
    esn0_db: float = 0.0
    margin_db: float = 0.0

    @property
    def availability(self) -> float:
        return 100.0 - self.percent_time

    def value(self, label: str) -> float:
        return next(v for name, v, _ in self.rows if name == label)

    def to_markdown(self) -> str:
        lines = ["| Item | Value | Unit |", "| --- | ---: | --- |"]
        lines += [f"| {name} | {value:.2f} | {unit} |" for name, value, unit in self.rows]
        return "\n".join(lines)


def compute(link: Downlink, percent_time: float = 0.1, include_atmosphere: bool = True) -> Result:
    """Evaluate the budget for atmospheric losses exceeded ``percent_time`` % of the year."""
    az, el, rng = geo_look_angles(link.station_lat, link.station_lon, link.satellite_lon, link.station_alt_km)
    if el <= 0:
        raise ValueError(f"Satellite at {link.satellite_lon} deg is below the horizon (elevation {el:.1f} deg)")

    fspl = free_space_path_loss(rng, link.freq_ghz)
    atm = (
        slant_path_losses(
            link.station_lat, link.station_lon, link.freq_ghz, el, percent_time,
            link.antenna_diameter_m, link.antenna_efficiency,
        )
        if include_atmosphere
        else {"gas": 0.0, "cloud": 0.0, "rain": 0.0, "scintillation": 0.0, "total": 0.0}
    )

    gain = antenna_gain(link.antenna_diameter_m, link.freq_ghz, link.antenna_efficiency)
    absorbing = atm["gas"] + atm["cloud"] + atm["rain"]
    t_sys = link.antenna_noise_temp_k + sky_noise_increase(absorbing) + link.lna_noise_temp_k
    g_over_t = gain - db(t_sys)

    cn0 = (
        link.sat_eirp_dbw
        - fspl
        - atm["total"]
        - link.pointing_loss_db
        - link.other_losses_db
        + g_over_t
        - BOLTZMANN_DBW
    )
    esn0 = cn0 - db(link.symbol_rate_msps * 1e6)
    margin = esn0 - link.required_esn0_db - link.implementation_margin_db

    result = Result(percent_time=percent_time, esn0_db=esn0, margin_db=margin)
    result.rows = [
        ("Elevation", el, "deg"),
        ("Azimuth", az, "deg"),
        ("Slant range", rng, "km"),
        ("Satellite EIRP", link.sat_eirp_dbw, "dBW"),
        ("Free-space path loss", fspl, "dB"),
        ("Gaseous absorption", atm["gas"], "dB"),
        ("Cloud attenuation", atm["cloud"], "dB"),
        ("Rain attenuation", atm["rain"], "dB"),
        ("Scintillation", atm["scintillation"], "dB"),
        ("Total atmospheric loss", atm["total"], "dB"),
        ("Pointing and other losses", link.pointing_loss_db + link.other_losses_db, "dB"),
        ("Receive antenna gain", gain, "dBi"),
        ("System noise temperature", t_sys, "K"),
        ("G/T", g_over_t, "dB/K"),
        ("Boltzmann constant", BOLTZMANN_DBW, "dBW/K/Hz"),
        ("C/N0", cn0, "dBHz"),
        ("Symbol rate", db(link.symbol_rate_msps * 1e6), "dBHz"),
        ("Es/N0", esn0, "dB"),
        ("Required Es/N0", link.required_esn0_db, "dB"),
        ("Implementation margin", link.implementation_margin_db, "dB"),
        ("Link margin", margin, "dB"),
    ]
    return result
