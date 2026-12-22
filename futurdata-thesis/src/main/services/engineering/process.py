"""Time, costs, energy and explicit environmental factors."""

from dataclasses import dataclass

from ...domain.values import UNITS, Quantity, Status
from .core import (
    Result,
    batch_count,
    measured,
    merged,
    noted,
    product,
    replace,
    scale,
    total,
    unknown,
)


@dataclass(frozen=True)
class TimeAnalysis:
    duration: Result
    processing: Result
    reported_total: Result
    instructions: Result
    setup: Result
    waiting: Result
    productivity: Result


def processing_time(process, mass):
    """Use a reported total when available; otherwise combine working, setup and waiting contributions. Throughput uses this Process input mass, not the project root."""
    reported = measured(
        process.timing.total, "s", process.name + ": reported total duration"
    )
    effective = measured(
        process.timing.effective, "s", process.name + ": effective duration"
    )
    setup = measured(process.analysis.setup, "s", process.name + ": setup time")
    waiting = measured(process.timing.waiting, "s", process.name + ": waiting time")
    instructions = total(
        [
            noted(
                scale(
                    measured(i.duration, "s", "Instruction " + i.id + " duration"),
                    i.repetitions or 1,
                ),
                "Instruction duration treated as one execution when repetitions are unrecorded"
                if i.repetitions is None
                else "Instruction repetitions explicitly applied",
            )
            for i in process.instructions
        ],
        "s",
        "No instruction durations",
    )
    known = [q for q in process.productivity if q.value is not None]
    productivity = (
        measured(known[0], "g/s", "Productivity")
        if len(known) == 1
        else unknown("g/s", "One unambiguous productivity required")
    )
    processing = product(mass, productivity, "s", divisor=True)
    if effective.value is not None:
        working = effective
    elif processing.value is not None:
        working = processing
    else:
        working = instructions
    if reported.value is not None:
        duration = noted(
            reported,
            "Reported total is authoritative; setup, waiting and instructions are not added again",
        )
    else:
        batch = process.analysis.batch_constrained
        setup_total = setup
        if batch is True:
            batches = batch_count(
                mass, measured(process.analysis.batch_mass, "g", "Batch mass")
            )
            setup_total = product(setup, batches, "s")
        elif batch is None and setup.value not in (None, 0):
            setup_total = replace(
                setup,
                complete=False,
                missing=(*setup.missing, "Setup batch applicability unknown"),
            )
        duration = total((working, setup_total, waiting), "s")
    if not known and effective.value is not None:
        productivity = product(mass, effective, "g/s", divisor=True)
    return TimeAnalysis(
        duration, processing, reported, instructions, setup, waiting, productivity
    )


@dataclass(frozen=True)
class CostAnalysis:
    total: Result
    reported: Result
    breakdown: Result
    discrepancy: Result
    entries: tuple[tuple[str, Result], ...]


def cost_amount(entry, mass, time, process):
    q = entry.amount
    dimension = UNITS[q.unit][0]
    if entry.basis not in (None, "fixed", "mass", "hourly", "batch"):
        return unknown("EUR", "Unsupported cost basis " + str(entry.basis))
    expected = {
        "fixed": ("cost", "execution_cost"),
        "mass": ("specific_cost",),
        "hourly": ("labor_rate",),
        "batch": ("batch_cost", "cost"),
    }
    if entry.basis and dimension not in expected[entry.basis]:
        return unknown("EUR", "Cost basis incompatible with unit")
    if dimension == "specific_cost":
        return product(
            scale(mass, 0.001, "kg"), measured(q, "EUR/kg", "Specific cost"), "EUR"
        )
    if dimension == "labor_rate":
        return noted(
            product(
                scale(time, 1 / 3600, "h"), measured(q, "EUR/h", "Hourly cost"), "EUR"
            ),
            "Hourly rate applied to total Process duration; verify whether setup/waiting are billable",
        )
    if dimension == "batch_cost" or entry.basis == "batch":
        amount = measured(q, q.unit, "Batch cost")
        return product(
            batch_count(
                mass, measured(process.analysis.batch_mass, "g", "Cost batch mass")
            ),
            amount,
            "EUR",
        )
    return replace(
        measured(q, "EUR" if dimension == "cost" else "EUR/execution", "Fixed cost"),
        unit="EUR",
    )


def process_cost(process, mass, time):
    """Normalize each cost basis and keep the reported total separate from its breakdown. Adding both would count the same expense twice."""
    rows = tuple(
        (entry.category, cost_amount(entry, mass, time, process))
        for entry in process.costs
    )
    reports = [
        r
        for category, r in rows
        if category.strip().lower() in ("total", "reported total", "reported_total")
    ]
    parts = [
        r
        for category, r in rows
        if category.strip().lower() not in ("total", "reported total", "reported_total")
    ]
    reported = (
        reports[0]
        if len(reports) == 1
        else unknown("EUR", "One reported total required")
    )
    breakdown = total(parts, "EUR", "Cost breakdown missing")
    if not process.analysis.cost_breakdown_complete:
        breakdown = replace(
            breakdown,
            complete=False,
            missing=(*breakdown.missing, "Cost breakdown not documented as complete"),
        )
    if len(reports) > 1:
        chosen = unknown("EUR", "Ambiguous multiple reported totals")
    elif reports:
        chosen = noted(
            reported, "Reported total used separately from constituent breakdown"
        )
    else:
        chosen = breakdown
    discrepancy = Result(
        reported.value - breakdown.value
        if reported.value is not None and breakdown.value is not None
        else None,
        "EUR",
        reported.complete and breakdown.complete,
        **merged((reported, breakdown)),
    )
    return CostAnalysis(chosen, reported, breakdown, discrepancy, rows)


def process_energy(process, mass, working):
    """Select one explicit energy method. Recorded energy, a source range and power-times-duration are competing representations, not additive defaults."""
    methods = {}
    if (
        process.energy
        and all(q.status == Status.NOT_APPLICABLE for q in process.energy)
        and process.analysis.energy_range is None
        and not process.extensions.get("reported_energy_range")
        and process.analysis.power.value is None
    ):
        return Result(
            unit="kWh",
            complete=True,
            status="not_applicable",
            assumptions=("All recorded energy entries explicitly not applicable",),
        )
    candidates = []
    for q in process.energy:
        if q.value is None:
            continue
        if UNITS[q.unit][0] == "specific_energy":
            candidates.append(
                product(
                    scale(mass, 0.001, "kg"),
                    measured(q, "kWh/kg", "Specific energy"),
                    "kWh",
                )
            )
        else:
            candidates.append(measured(q, "kWh", "Fixed energy"))
    if len(candidates) == 1:
        methods["recorded"] = candidates[0]
    elif len(candidates) > 1:
        methods["recorded"] = unknown(
            "kWh",
            "Multiple energy records; select or consolidate distinct carriers explicitly",
        )
    bounds = process.analysis.energy_range
    legacy = process.extensions.get("reported_energy_range")
    if bounds is not None:
        lo, hi = bounds.lower, bounds.upper
    elif legacy:
        lo = Quantity(
            legacy["lower"],
            legacy["unit"],
            Status.ESTIMATED,
            source="Legacy reported range",
        )
        hi = Quantity(
            legacy["upper"],
            legacy["unit"],
            Status.ESTIMATED,
            source="Legacy reported range",
        )
    else:
        lo = hi = None
    if lo is not None and lo.value is not None and hi.value is not None:
        unit = "kWh/kg" if UNITS[lo.unit][0] == "specific_energy" else "kWh"
        low, high = (
            measured(lo, unit, "Energy lower"),
            measured(hi, unit, "Energy upper"),
        )
        if high.value is not None and low.value is not None and high.value >= low.value:
            interval = Result(
                unit=unit,
                complete=low.complete and high.complete,
                lower=low.value,
                upper=high.value,
                **merged((low, high)),
            )
            methods["range"] = (
                product(scale(mass, 0.001, "kg"), interval, "kWh")
                if unit == "kWh/kg"
                else interval
            )
        else:
            methods["range"] = unknown("kWh", "Invalid energy bounds")
    if process.analysis.power.value is not None:
        methods["power"] = product(
            measured(process.analysis.power, "kW", "Operating power"),
            scale(working, 1 / 3600, "h"),
            "kWh",
        )
    selected = process.analysis.energy_method
    if selected:
        return noted(
            methods.get(selected, unknown("kWh", "Selected energy method unavailable")),
            "Energy method: " + selected,
        )
    if len(methods) == 1:
        return next(iter(methods.values()))
    return unknown(
        "kWh",
        "Energy data missing"
        if not methods
        else "Multiple energy methods; select recorded, range or power to avoid double counting",
    )


@dataclass(frozen=True)
class EnvironmentalAnalysis:
    direct: Result
    electricity_related: Result
    warnings: tuple[str, ...]


def environmental_analysis(process, mass, energy):
    direct = []
    for q in process.environment.emissions:
        dim = UNITS[q.unit][0]
        if dim == "emissions":
            direct.append(measured(q, "kg CO2e", "Direct emissions"))
        elif dim == "specific_emissions":
            direct.append(
                product(
                    scale(mass, 0.001, "kg"),
                    measured(q, "kg CO2e/kg", "Specific direct emissions"),
                    "kg CO2e",
                )
            )
        else:
            direct.append(
                unknown(
                    "kg CO2e",
                    "Unqualified mass emission requires explicit CO2e characterization",
                )
            )
    direct = total(direct, "kg CO2e", "Direct emissions not recorded")
    factor = process.analysis.electricity_factor
    if factor is None or not factor.amount.source or not factor.applicability:
        electricity = unknown(
            "kg CO2e",
            "Explicit sourced and applicable electricity emission factor required",
        )
    elif process.analysis.energy_carrier != "electricity":
        electricity = unknown(
            "kg CO2e", "Energy carrier must be explicitly electricity"
        )
    else:
        electricity = product(
            energy,
            measured(factor.amount, "kg CO2e/kWh", "Electricity emission factor"),
            "kg CO2e",
        )
        electricity = noted(
            electricity,
            "Factor applicability: "
            + factor.applicability
            + (
                f"; year {factor.reference_year}"
                if factor.reference_year is not None
                else "; reference year unknown"
            ),
        )
    return EnvironmentalAnalysis(
        direct,
        electricity,
        (
            "Electricity-related emissions are not total environmental impact or a complete LCA.",
        ),
    )
