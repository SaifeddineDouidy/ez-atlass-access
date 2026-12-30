import math

import pytest

from ez_atlass_access.access import (
    is_site_buildable,
    score_settlement_access,
    select_optimal_sites,
)


def test_score_settlement_access_flags_underserved_douars() -> None:
    # Two douars in Al Haouz: one near a school (~0.5 km), one far (~11 km)
    settlements = [
        {"id": "d1", "name": "Douar Close", "lat": 31.230, "lon": -7.910, "population": 120},
        {"id": "d2", "name": "Douar Remote", "lat": 31.330, "lon": -7.910, "population": 250},
    ]
    facilities = [
        {"id": "s1", "name": "Ecole Imlil", "lat": 31.234, "lon": -7.910},
    ]

    scored = score_settlement_access(
        settlements,
        facilities,
        max_minutes=45.0,
        walk_kmh=4.0,
        terrain_factor=1.35,
    )

    by_id = {s["id"]: s for s in scored}
    assert by_id["d1"]["underserved"] is False
    assert by_id["d1"]["nearest_facility_id"] == "s1"
    assert by_id["d1"]["distance_km"] < 1.0
    assert by_id["d1"]["travel_minutes"] < 20.0

    assert by_id["d2"]["underserved"] is True
    assert by_id["d2"]["nearest_facility_id"] == "s1"
    assert by_id["d2"]["distance_km"] > 10.0
    assert by_id["d2"]["travel_minutes"] > 45.0


def test_score_settlement_access_handles_no_facilities() -> None:
    settlements = [{"id": "d1", "name": "Douar Isolated", "lat": 31.2, "lon": -7.9, "population": 80}]

    scored = score_settlement_access(settlements, facilities=[])

    assert len(scored) == 1
    assert scored[0]["underserved"] is True
    assert scored[0]["nearest_facility_id"] is None
    assert math.isinf(scored[0]["distance_km"])
    assert math.isinf(scored[0]["travel_minutes"])


def test_select_optimal_sites_maximizes_new_population_without_double_counting() -> None:
    # Cluster A (around 31.10, -7.90): 300 + 200 = 500 people within 5 km
    # Cluster B (around 31.30, -7.70): 400 people isolated
    underserved = [
        {"id": "a1", "lat": 31.100, "lon": -7.900, "population": 300},
        {"id": "a2", "lat": 31.110, "lon": -7.905, "population": 200},
        {"id": "b1", "lat": 31.300, "lon": -7.700, "population": 400},
    ]

    sites = select_optimal_sites(underserved, k=2, coverage_radius_km=5.0)

    assert len(sites) == 2
    assert sites[0]["covered_population"] == 500
    assert set(sites[0]["covered_ids"]) == {"a1", "a2"}
    assert sites[1]["covered_population"] == 400
    assert sites[1]["covered_ids"] == ["b1"]


def test_select_optimal_sites_handles_empty_or_zero_k() -> None:
    assert select_optimal_sites([], k=3) == []
    assert select_optimal_sites([{"id": "a1", "lat": 31.1, "lon": -7.9, "population": 100}], k=0) == []


def test_invalid_parameters_raise_value_error() -> None:
    sample = [{"id": "a1", "lat": 31.1, "lon": -7.9, "population": 100}]
    with pytest.raises(ValueError, match="walk_kmh"):
        score_settlement_access(sample, [], walk_kmh=0)
    with pytest.raises(ValueError, match="terrain_factor"):
        score_settlement_access(sample, [], terrain_factor=-1.0)
    with pytest.raises(ValueError, match="coverage_radius_km"):
        select_optimal_sites(sample, k=1, coverage_radius_km=0)


def test_is_site_buildable_rejects_steep_peaks_and_flood_oueds() -> None:
    assert is_site_buildable({"slope_deg": 4.0, "oued_distance_m": 120.0}) is True
    assert is_site_buildable({"slope_deg": 22.0, "oued_distance_m": 200.0}) is False
    assert is_site_buildable({"slope_deg": 3.0, "oued_distance_m": 25.0}) is False


def test_select_optimal_sites_skips_unbuildable_candidates_and_prefers_gentler_closer_sites() -> None:
    underserved = [
        # Mountain peak: huge population, but 28 deg slope -> must NOT be chosen as a build site
        {"id": "peak", "lat": 31.100, "lon": -7.900, "population": 900, "slope_deg": 28.0, "oued_distance_m": 300.0},
        # Flash-flood oued bottom: flat, but 15m from oued -> must NOT be chosen
        {"id": "oued", "lat": 31.200, "lon": -7.800, "population": 800, "slope_deg": 2.0, "oued_distance_m": 15.0},
        # Two equally populated buildable sites: flat_near should beat steep_far
        {
            "id": "steep_far",
            "lat": 31.300,
            "lon": -7.700,
            "population": 300,
            "slope_deg": 12.0,
            "oued_distance_m": 100.0,
            "road_distance_km": 4.0,
        },
        {
            "id": "flat_near",
            "lat": 31.400,
            "lon": -7.600,
            "population": 300,
            "slope_deg": 3.0,
            "oued_distance_m": 150.0,
            "road_distance_km": 0.5,
        },
    ]

    sites = select_optimal_sites(underserved, k=2, coverage_radius_km=2.0)

    assert [s["candidate_id"] for s in sites] == ["flat_near", "steep_far"]
    assert sites[0]["suitability_score"] > sites[1]["suitability_score"]


def test_score_settlement_access_winter_mode_applies_snowline_and_terrain_penalty() -> None:
    # ~1.5 km north of school:
    # Summer (1.35x @ 4 km/h): ~30 min (served)
    # Winter low-altitude (1.85x): ~41.7 min (still served)
    # Winter high-altitude >= 1800m (1.85x * 1.35x snow): ~56.3 min (underserved + winter_snow_risk)
    settlements = [
        {"id": "low", "lat": 31.2135, "lon": -7.910, "population": 120, "elevation_m": 1200.0},
        {"id": "high", "lat": 31.2135, "lon": -7.910, "population": 120, "elevation_m": 2100.0},
    ]
    facilities = [{"id": "s1", "lat": 31.2000, "lon": -7.910}]

    summer = {s["id"]: s for s in score_settlement_access(settlements, facilities, season="summer")}
    winter = {s["id"]: s for s in score_settlement_access(settlements, facilities, season="winter")}

    assert summer["low"]["underserved"] is False
    assert summer["high"]["underserved"] is False
    assert summer["high"]["winter_snow_risk"] is False

    assert winter["low"]["travel_minutes"] > summer["low"]["travel_minutes"]
    assert winter["low"]["winter_snow_risk"] is False
    assert winter["high"]["travel_minutes"] > winter["low"]["travel_minutes"]
    assert winter["high"]["underserved"] is True
    assert winter["high"]["winter_snow_risk"] is True
    assert winter["high"]["season"] == "winter"

    with pytest.raises(ValueError, match="season"):
        score_settlement_access(settlements, facilities, season="monsoon")


def test_score_settlement_access_prioritizes_sentinel2_ndsi_over_elevation_baseline() -> None:
    # Low-altitude douar (1200m) WITH observed Sentinel-2 snow (NDSI 0.62 > 0.4) -> snow risk True
    # High-altitude douar (2200m) WITH clear Sentinel-2 observation (NDSI 0.10 <= 0.4) -> snow risk False
    # High-altitude douar (2200m) WITHOUT Sentinel-2 data -> falls back to elevation baseline (True)
    settlements = [
        {"id": "low_snow", "lat": 31.2135, "lon": -7.910, "elevation_m": 1200.0, "sentinel_ndsi": 0.62},
        {"id": "high_clear", "lat": 31.2135, "lon": -7.910, "elevation_m": 2200.0, "sentinel_ndsi": 0.10},
        {"id": "high_fallback", "lat": 31.2135, "lon": -7.910, "elevation_m": 2200.0},
    ]
    facilities = [{"id": "s1", "lat": 31.2000, "lon": -7.910}]

    winter = {s["id"]: s for s in score_settlement_access(settlements, facilities, season="winter")}

    assert winter["low_snow"]["winter_snow_risk"] is True
    assert winter["low_snow"]["snow_source"] == "sentinel2_ndsi"

    assert winter["high_clear"]["winter_snow_risk"] is False
    assert winter["high_clear"]["snow_source"] == "sentinel2_ndsi"
    assert winter["low_snow"]["travel_minutes"] > winter["high_clear"]["travel_minutes"]

    assert winter["high_fallback"]["winter_snow_risk"] is True
    assert winter["high_fallback"]["snow_source"] == "elevation_baseline"


def test_select_optimal_sites_winter_mode_prioritizes_snow_risk_and_shrinks_radius() -> None:
    # Two equal-pop douars: one snow-bound (winter_snow_risk=True), one clear
    # In winter mode, snow-bound douar gets 1.35x priority and effective_radius_km shrinks (< 2.5km)
    underserved = [
        {"id": "clear", "lat": 31.10, "lon": -7.90, "population": 300, "slope_deg": 4.0, "winter_snow_risk": False},
        {"id": "snowy", "lat": 31.30, "lon": -7.70, "population": 300, "slope_deg": 4.0, "winter_snow_risk": True},
    ]
    sites = select_optimal_sites(underserved, k=1, coverage_radius_km=2.5, season="winter")
    assert [s["candidate_id"] for s in sites] == ["snowy"]
    assert sites[0]["effective_radius_km"] < 2.0
