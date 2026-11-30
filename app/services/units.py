"""Converts body measurements between the user's chosen units and the metric values stored."""

from dataclasses import dataclass

from app.schemas.account import BodyMeasurements, BodyMeasurementsInput, UnitSystem

CM_PER_INCH = 2.54
INCHES_PER_FOOT = 12
KG_PER_POUND = 0.45359237


def feet_inches_to_cm(feet: float, inches: float = 0.0) -> float:
    """Convert feet and inches to centimetres.

    Args:
        feet: Whole or fractional feet.
        inches: Additional inches.

    Returns:
        The length in centimetres (kept precise; round only for display).
    """
    return round((feet * INCHES_PER_FOOT + inches) * CM_PER_INCH, 3)


def cm_to_feet_inches(cm: float) -> tuple[int, float]:
    """Convert centimetres to feet and inches.

    Args:
        cm: Length in centimetres.

    Returns:
        Whole feet and remaining inches (rounded to 0.5 in).
    """
    total_inches = round(cm / CM_PER_INCH * 2) / 2
    feet = int(total_inches // INCHES_PER_FOOT)
    return feet, total_inches - feet * INCHES_PER_FOOT


def pounds_to_kg(pounds: float) -> float:
    """Convert pounds to kilograms (kept precise; round only for display).

    Args:
        pounds: Weight in pounds.

    Returns:
        Weight in kilograms.
    """
    return round(pounds * KG_PER_POUND, 3)


def kg_to_pounds(kg: float) -> float:
    """Convert kilograms to pounds, rounded to 0.1 lb.

    Args:
        kg: Weight in kilograms.

    Returns:
        Weight in pounds.
    """
    return round(kg / KG_PER_POUND, 1)


def length_to_metres(value: float, units: UnitSystem) -> float:
    """Convert a short length entered in the user's units to metres.

    Args:
        value: Centimetres (metric) or inches (imperial).
        units: The user's unit system.

    Returns:
        The length in metres.
    """
    cm = value if units is UnitSystem.METRIC else value * CM_PER_INCH
    return cm / 100


def to_metric(entered: BodyMeasurementsInput) -> BodyMeasurements:
    """Turn measurements entered in either unit system into stored metric values.

    Args:
        entered: Measurements as entered by the user.

    Returns:
        Validated metric measurements.

    Raises:
        pydantic.ValidationError: If a value is outside the allowed range.
    """
    if entered.units is UnitSystem.METRIC:
        return BodyMeasurements(
            height_cm=entered.height_cm,
            weight_kg=entered.weight_kg,
            arm_span_cm=entered.arm_span_cm,
        )
    height = feet_inches_to_cm(entered.height_ft or 0.0, entered.height_in or 0.0)
    span = None
    if entered.arm_span_ft is not None:
        span = feet_inches_to_cm(entered.arm_span_ft, entered.arm_span_in or 0.0)
    weight = pounds_to_kg(entered.weight_lb) if entered.weight_lb is not None else None
    return BodyMeasurements(height_cm=height, weight_kg=weight, arm_span_cm=span)


@dataclass(frozen=True)
class DisplayMeasurements:
    """Measurements formatted for display in the user's units."""

    height: str
    weight: str | None
    arm_span: str | None


def for_display(measurements: BodyMeasurements, units: UnitSystem) -> DisplayMeasurements:
    """Format stored metric measurements in the user's chosen units.

    Args:
        measurements: Stored metric measurements.
        units: The user's unit preference.

    Returns:
        Human-readable values.
    """
    if units is UnitSystem.METRIC:
        weight = f"{round(measurements.weight_kg, 1):g} kg" if measurements.weight_kg else None
        span = f"{round(measurements.arm_span_cm, 1):g} cm" if measurements.arm_span_cm else None
        return DisplayMeasurements(f"{round(measurements.height_cm, 1):g} cm", weight, span)
    feet, inches = cm_to_feet_inches(measurements.height_cm)
    weight = f"{kg_to_pounds(measurements.weight_kg):g} lb" if measurements.weight_kg else None
    span = None
    if measurements.arm_span_cm:
        span_ft, span_in = cm_to_feet_inches(measurements.arm_span_cm)
        span = f"{span_ft} ft {span_in:g} in"
    return DisplayMeasurements(f"{feet} ft {inches:g} in", weight, span)


def format_size(width_m: float, height_m: float, units: UnitSystem) -> str:
    """Show a width and height in the user's units, as they'd enter them.

    Args:
        width_m: Width in metres.
        height_m: Height in metres.
        units: The user's unit system.

    Returns:
        E.g. "420 × 250 cm" or "165.4 × 98.4 in".
    """
    if units is UnitSystem.METRIC:
        return f"{width_m * 100:g} × {height_m * 100:g} cm"
    to_in = 100 / CM_PER_INCH
    return f"{width_m * to_in:.1f} × {height_m * to_in:.1f} in"
