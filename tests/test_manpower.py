"""Tests for rural school and clinic manpower estimation."""

import pytest

from ez_atlass_access.manpower import estimate_site_manpower


def test_estimate_site_manpower_for_rural_school_and_clinic() -> None:
    # Small mountain hamlet cluster (~200 people): min 1 multi-grade teacher, 1 nurse, 0 resident doctors
    assert estimate_site_manpower(200, "school") == {
        "estimated_students": 24,
        "teachers_needed": 1,
        "classrooms_needed": 1,
        "satellite_classrooms_needed": 0,
    }
    assert estimate_site_manpower(200, "clinic") == {
        "nurses_needed": 1,
        "doctors_needed": 0,
    }

    # Larger rural hub (~8,500 people): ~1,020 students -> 37 teachers; 12 core + 25 satellite classrooms
    school_hub = estimate_site_manpower(8500, "school")
    assert school_hub["estimated_students"] == 1020
    assert school_hub["teachers_needed"] == 37
    assert school_hub["classrooms_needed"] == 12
    assert school_hub["satellite_classrooms_needed"] == 25

    clinic_hub = estimate_site_manpower(8500, "clinic")
    assert clinic_hub == {"nurses_needed": 4, "doctors_needed": 1}


def test_estimate_site_manpower_zero_and_invalid_inputs() -> None:
    assert estimate_site_manpower(0, "school") == {
        "estimated_students": 0,
        "teachers_needed": 0,
        "classrooms_needed": 0,
        "satellite_classrooms_needed": 0,
    }
    assert estimate_site_manpower(0, "clinic") == {"nurses_needed": 0, "doctors_needed": 0}

    with pytest.raises(ValueError, match="covered_population"):
        estimate_site_manpower(-10, "school")
    with pytest.raises(ValueError, match="covered_population"):
        estimate_site_manpower(True, "school")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="category"):
        estimate_site_manpower(500, "university")
