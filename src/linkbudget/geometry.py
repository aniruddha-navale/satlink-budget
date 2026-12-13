"""Look angles and slant range from a ground station to a geostationary satellite."""

from __future__ import annotations

import math

R_GEO = 42164.17  # geostationary orbit radius, km
WGS84_A = 6378.137
WGS84_F = 1 / 298.257223563
WGS84_E2 = WGS84_F * (2 - WGS84_F)


def _station_ecef(lat_deg: float, lon_deg: float, alt_km: float):
    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    n = WGS84_A / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
    return (
        (n + alt_km) * math.cos(lat) * math.cos(lon),
        (n + alt_km) * math.cos(lat) * math.sin(lon),
        (n * (1 - WGS84_E2) + alt_km) * math.sin(lat),
    )


def geo_look_angles(lat_deg: float, lon_deg: float, sat_lon_deg: float, alt_km: float = 0.0):
    """Azimuth (deg from north), elevation (deg) and slant range (km) to a GEO satellite."""
    sx, sy, sz = _station_ecef(lat_deg, lon_deg, alt_km)
    lon_s = math.radians(sat_lon_deg)
    dx, dy, dz = R_GEO * math.cos(lon_s) - sx, R_GEO * math.sin(lon_s) - sy, -sz

    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    east = -math.sin(lon) * dx + math.cos(lon) * dy
    north = -math.sin(lat) * math.cos(lon) * dx - math.sin(lat) * math.sin(lon) * dy + math.cos(lat) * dz
    up = math.cos(lat) * math.cos(lon) * dx + math.cos(lat) * math.sin(lon) * dy + math.sin(lat) * dz

    rng = math.sqrt(dx * dx + dy * dy + dz * dz)
    az = math.degrees(math.atan2(east, north)) % 360
    el = math.degrees(math.asin(up / rng))
    return az, el, rng
