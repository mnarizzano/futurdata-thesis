"""Immutable engineering results and dimensional helpers. No Model mutation."""

from dataclasses import dataclass, replace
from math import ceil

from ...domain.values import Status, convert


@dataclass(frozen=True)
class Result:
    value: float | None = None
    unit: str = ""
    complete: bool = False
    missing: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    estimated: bool = False
    assumed: bool = False
    uncertainty: float | None = None
    lower: float | None = None
    upper: float | None = None
    status: str = "calculated"

    @property
    def display(self):
        if self.status == "not_applicable":
            return "Not applicable"
        number = (
            f"{self.lower:.6g}–{self.upper:.6g}"
            if self.lower is not None
            else "Unknown"
            if self.value is None
            else f"{self.value:.6g}"
        )
        qualifiers = ["calculated"]
        if self.estimated:
            qualifiers.append("estimated inputs")
        if self.assumed:
            qualifiers.append("assumed inputs")
        if not self.complete:
            qualifiers.append("partial")
        return f"{number} {self.unit} ({', '.join(qualifiers)})"


def unknown(unit, reason):
    return Result(unit=unit, missing=(reason,))


def measured(q, unit, label):
    if q is None or q.value is None:
        if q is not None and q.status == Status.NOT_APPLICABLE:
            return Result(
                unit=unit,
                complete=True,
                status="not_applicable",
                assumptions=(label + ": explicitly not applicable",),
            )
        return unknown(unit, label)
    value = convert(q.value, q.unit, unit)
    unclassified = q.status == Status.UNKNOWN
    return Result(
        value,
        unit,
        not unclassified,
        missing=(label + ": measurement status unrecorded",) if unclassified else (),
        assumptions=tuple(
            text
            for text in (
                q.calculation_basis,
                "Input method: " + q.method if q.method else None,
            )
            if text
        ),
        sources=(q.source,) if q.source else (),
        estimated=q.status == Status.ESTIMATED,
        assumed=q.status == Status.ASSUMED,
        uncertainty=convert(q.uncertainty, q.unit, unit)
        if q.uncertainty is not None
        else None,
    )


def merged(items):
    return dict(
        missing=tuple(dict.fromkeys(x for r in items for x in r.missing)),
        assumptions=tuple(dict.fromkeys(x for r in items for x in r.assumptions)),
        sources=tuple(dict.fromkeys(x for r in items for x in r.sources)),
        estimated=any(r.estimated for r in items),
        assumed=any(r.assumed for r in items),
    )


def total(items, unit, empty_reason=None):
    """Aggregate available values while retaining missing-data and uncertainty qualifiers. A partial subtotal must not appear to be a complete total."""
    items = tuple(items)
    if not items:
        return (
            unknown(unit, empty_reason)
            if empty_reason
            else Result(0, unit, True, uncertainty=0)
        )
    if all(r.status == "not_applicable" for r in items):
        return Result(
            unit=unit, complete=True, status="not_applicable", **merged(items)
        )
    numeric = [r for r in items if r.value is not None or r.lower is not None]
    value = (
        sum(r.value for r in numeric)
        if numeric and all(r.value is not None for r in numeric)
        else None
    )
    ranged = any(r.lower is not None for r in numeric)
    lower = (
        sum(r.lower if r.lower is not None else r.value for r in numeric)
        if numeric and ranged
        else None
    )
    upper = (
        sum(r.upper if r.upper is not None else r.value for r in numeric)
        if numeric and ranged
        else None
    )
    uncertainty = (
        sum(r.uncertainty for r in numeric)
        if numeric and all(r.uncertainty is not None for r in numeric)
        else None
    )
    return Result(
        value,
        unit,
        all(r.complete for r in items),
        uncertainty=uncertainty,
        lower=lower,
        upper=upper,
        **merged(items),
    )


def product(a, b, unit, divisor=False):
    """Multiply or divide derived results and propagate interval/uncertainty bounds. Missing operands remain unknown rather than being replaced with zero."""
    if a.status == "not_applicable" or b.status == "not_applicable":
        return Result(
            unit=unit,
            complete=True,
            status="not_applicable",
            assumptions=("Explicitly not applicable; no numeric zero inferred",),
            sources=tuple(dict.fromkeys((*a.sources, *b.sources))),
        )
    value = None
    lower = upper = None
    if a.value is not None and b.value is not None and (not divisor or b.value > 0):
        value = a.value / b.value if divisor else a.value * b.value
    elif a.value is not None and b.lower is not None and not divisor:
        lower, upper = a.value * b.lower, a.value * b.upper
    elif a.lower is not None and b.value is not None and not divisor:
        lower, upper = a.lower * b.value, a.upper * b.value
    info = merged((a, b))
    if divisor and b.value == 0:
        info["missing"] += ("Cannot divide by zero productivity or reference mass",)
    uncertainty = None
    if value is not None and a.uncertainty is not None and b.uncertainty is not None:
        if divisor:
            if b.value > b.uncertainty:
                lo = max(0, a.value - a.uncertainty) / (b.value + b.uncertainty)
                hi = (a.value + a.uncertainty) / (b.value - b.uncertainty)
                uncertainty = max(abs(value - lo), abs(hi - value))
        else:
            uncertainty = (
                abs(a.value) * b.uncertainty
                + abs(b.value) * a.uncertainty
                + a.uncertainty * b.uncertainty
            )
    return Result(
        value,
        unit,
        a.complete and b.complete and (value is not None or lower is not None),
        uncertainty=uncertainty,
        lower=lower,
        upper=upper,
        **info,
    )


def scale(result, factor, unit=None):
    return replace(
        result,
        value=result.value * factor if result.value is not None else None,
        lower=result.lower * factor if result.lower is not None else None,
        upper=result.upper * factor if result.upper is not None else None,
        uncertainty=result.uncertainty * abs(factor)
        if result.uncertainty is not None
        else None,
        unit=unit or result.unit,
    )


def noted(result, assumption):
    return replace(
        result, assumptions=tuple(dict.fromkeys((*result.assumptions, assumption)))
    )


def batch_count(mass, batch_mass):
    """Calculate the required whole number of batches from explicit positive capacity."""
    ratio = product(mass, batch_mass, "1", divisor=True)
    return replace(
        ratio,
        value=ceil(ratio.value) if ratio.value is not None else None,
        uncertainty=None,
        assumptions=(*ratio.assumptions, "Whole batches, rounded upward"),
    )


@dataclass(frozen=True)
class Balance:
    input: Result
    accounted: Result
    discrepancy: Result
    status: str
    percentages: tuple[tuple[str, Result], ...] = ()


def balance(input_mass, accounted, percentages=()):
    """Compare input with accounted mass using only documented uncertainty. A numerical discrepancy is incomplete when either side has missing data."""
    info = merged((input_mass, accounted))
    uncertainty = (
        input_mass.uncertainty + accounted.uncertainty
        if input_mass.uncertainty is not None and accounted.uncertainty is not None
        else None
    )
    value = (
        input_mass.value - accounted.value
        if input_mass.value is not None and accounted.value is not None
        else None
    )
    complete = input_mass.complete and accounted.complete and value is not None
    diff = Result(value, "g", complete, uncertainty=uncertainty, **info)
    if not complete:
        status = "Insufficient information"
    elif abs(value) <= 1e-8 * max(1, abs(input_mass.value)):
        status = "Balanced"
    elif uncertainty is not None and abs(value) <= uncertainty:
        status = "Within documented uncertainty"
    else:
        status = "Mass discrepancy"
    return Balance(input_mass, accounted, diff, status, tuple(percentages))
