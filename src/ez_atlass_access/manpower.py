"""Rural school & clinic manpower estimator for recommended sites (see ADR-0004)."""

import math
from typing import Any

# Conservative Moroccan rural planning baselines (HCP / Ministry norms; see ADR-0004)
PRIMARY_SCHOOL_AGE_SHARE = 0.12
STUDENTS_PER_TEACHER = 28
MAX_CORE_SCHOOL_CLASSROOMS = 12
RESIDENTS_PER_NURSE = 2500
RESIDENTS_PER_DOCTOR = 7500


def estimate_site_manpower(covered_population: int, category: str) -> dict[str, int]:
    """Estimate baseline staffing needed for a new rural school or clinic."""
    if isinstance(covered_population, bool) or not isinstance(covered_population, int) or covered_population < 0:
        raise ValueError("covered_population must be a non-negative integer")
    if category not in {"school", "clinic"}:
        raise ValueError("category must be 'school' or 'clinic'")

    if covered_population == 0:
        if category == "school":
            return {
                "estimated_students": 0,
                "teachers_needed": 0,
                "classrooms_needed": 0,
                "satellite_classrooms_needed": 0,
            }
        return {"nurses_needed": 0, "doctors_needed": 0}

    if category == "school":
        students = max(1, round(covered_population * PRIMARY_SCHOOL_AGE_SHARE))
        teachers = max(1, math.ceil(students / STUDENTS_PER_TEACHER))
        core_classrooms = min(teachers, MAX_CORE_SCHOOL_CLASSROOMS)
        satellite_classrooms = max(0, teachers - MAX_CORE_SCHOOL_CLASSROOMS)
        return {
            "estimated_students": students,
            "teachers_needed": teachers,
            "classrooms_needed": core_classrooms,
            "satellite_classrooms_needed": satellite_classrooms,
        }

    nurses = max(1, math.ceil(covered_population / RESIDENTS_PER_NURSE))
    doctors = covered_population // RESIDENTS_PER_DOCTOR
    return {"nurses_needed": nurses, "doctors_needed": doctors}


def attach_manpower(site: dict[str, Any], category: str) -> dict[str, Any]:
    """Return a copy of a recommended site dict enriched with manpower estimates."""
    raw = site.get("covered_population")
    pop = 0 if raw is None else raw
    return {**site, **estimate_site_manpower(pop, category)}
