"""Tests for app/services/units.py."""

import pytest
from pydantic import ValidationError

from app.schemas.account import BodyMeasurements, BodyMeasurementsInput, UnitSystem
from app.services.units import (
    cm_to_feet_inches,
    feet_inches_to_cm,
    for_display,
    kg_to_pounds,
    length_to_metres,
    pounds_to_kg,
    to_metric,
)


def test_feet_inches_to_cm() -> None:
    assert feet_inches_to_cm(5, 9) == pytest.approx(175.26)


def test_cm_to_feet_inches_rounds_to_half_inch() -> None:
    assert cm_to_feet_inches(175.26) == (5, 9.0)


def test_pounds_round_trip() -> None:
    assert kg_to_pounds(pounds_to_kg(150)) == 150.0


def test_metric_input_is_kept() -> None:
    entered = BodyMeasurementsInput(units=UnitSystem.METRIC, height_cm=170, weight_kg=60)
    assert to_metric(entered) == BodyMeasurements(height_cm=170, weight_kg=60)


def test_imperial_input_is_converted() -> None:
    entered = BodyMeasurementsInput(
        units=UnitSystem.IMPERIAL, height_ft=5, height_in=6, arm_span_ft=5, arm_span_in=8
    )
    result = to_metric(entered)
    assert (round(result.height_cm, 1), round(result.arm_span_cm or 0, 1)) == (167.6, 172.7)


def test_imperial_height_without_inches() -> None:
    result = to_metric(BodyMeasurementsInput(units=UnitSystem.IMPERIAL, height_ft=6))
    assert round(result.height_cm, 1) == 182.9


def test_missing_height_is_rejected() -> None:
    with pytest.raises(ValidationError):
        BodyMeasurementsInput(units=UnitSystem.IMPERIAL, weight_lb=150)


def test_out_of_range_conversion_is_rejected() -> None:
    with pytest.raises(ValidationError):
        to_metric(BodyMeasurementsInput(units=UnitSystem.IMPERIAL, height_ft=12))


def test_metric_display_rounds_to_one_decimal() -> None:
    shown = for_display(BodyMeasurements(height_cm=175.26, weight_kg=68.039), UnitSystem.METRIC)
    assert (shown.height, shown.weight, shown.arm_span) == ("175.3 cm", "68 kg", None)


def test_imperial_display() -> None:
    measurements = BodyMeasurements(height_cm=175.26, weight_kg=68.039, arm_span_cm=180)
    shown = for_display(measurements, UnitSystem.IMPERIAL)
    assert (shown.height, shown.weight, shown.arm_span) == ("5 ft 9 in", "150 lb", "5 ft 11 in")


def test_imperial_display_without_optional_values() -> None:
    shown = for_display(BodyMeasurements(height_cm=160), UnitSystem.IMPERIAL)
    assert (shown.weight, shown.arm_span) == (None, None)


@pytest.mark.parametrize(
    ("value", "units", "metres"),
    [(150, UnitSystem.METRIC, 1.5), (39.37, UnitSystem.IMPERIAL, 1.0)],
)
def test_length_to_metres(value: float, units: UnitSystem, metres: float) -> None:
    assert length_to_metres(value, units) == pytest.approx(metres, rel=1e-4)
