"""Scientific domain values, units and provenance. Independent of the UI."""

from __future__ import annotations

from dataclasses import dataclass, field

from enum import Enum

from math import isfinite

from uuid import uuid4


def new_id():
    return str(uuid4())


class Status(str, Enum):
    UNKNOWN = "unknown"
    MEASURED = "measured"
    ESTIMATED = "estimated"
    ASSUMED = "assumed"
    CALCULATED = "calculated"
    NOT_APPLICABLE = "not_applicable"


class Origin(str, Enum):
    REPORTED = "reported"
    CALCULATED = "calculated"


UNITS = {
    "mg": ("mass", 0.001),
    "g": ("mass", 1.0),
    "kg": ("mass", 1000.0),
    "t": ("mass", 1000000.0),
    "s": ("time", 1.0),
    "min": ("time", 60.0),
    "h": ("time", 3600.0),
    "g/s": ("productivity", 1.0),
    "kg/h": ("productivity", 0.2777777777777778),
    "t/h": ("productivity", 277.77777777777777),
    "MJ": ("energy", 277.77777777777777),
    "W": ("power", 1.0),
    "kW": ("power", 1000.0),
    "g CO2e": ("emissions", 1.0),
    "kg CO2e": ("emissions", 1000.0),
    "kg CO2e/kg": ("specific_emissions", 1.0),
    "kg CO2e/t": ("specific_emissions", 0.001),
    "kg CO2e/kWh": ("emission_factor", 1.0),
    "EUR/execution": ("execution_cost", 1.0),
    "EUR/batch": ("batch_cost", 1.0),
    "Wh": ("energy", 1.0),
    "kWh": ("energy", 1000.0),
    "kWh/t": ("specific_energy", 0.001),
    "kWh/kg": ("specific_energy", 1.0),
    "EUR": ("cost", 1.0),
    "EUR/h": ("labor_rate", 0.0002777777777777778),
    "EUR/kg": ("specific_cost", 0.001),
    "EUR/t": ("specific_cost", 1e-06),
    "1": ("count", 1.0),
}


def convert(value, source, target):
    if source not in UNITS or target not in UNITS:
        raise ValueError("Unsupported unit")
    dimension, factor = UNITS[source]
    target_dimension, target_factor = UNITS[target]
    if dimension != target_dimension:
        raise ValueError("Incompatible units")
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
    ):
        raise ValueError("A finite numeric value is required")
    return value * factor / target_factor


@dataclass
class Quantity:
    value: float | None = None
    unit: str = "g"
    status: Status = Status.UNKNOWN
    method: str | None = None
    uncertainty: float | None = None
    origin: Origin = Origin.REPORTED
    source: str | None = None
    calculation_basis: str | None = None

    def __post_init__(self):
        self.status = Status(self.status)
        self.origin = Origin(self.origin)
        if self.unit not in UNITS:
            raise ValueError(f"Unsupported unit: {self.unit}")
        for value in (self.value, self.uncertainty):
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value < 0
            ):
                raise ValueError(
                    "Quantities and uncertainty must be finite and nonnegative"
                )
        if self.value is None and self.status not in (
            Status.UNKNOWN,
            Status.NOT_APPLICABLE,
        ):
            raise ValueError("Missing values must have unknown status")
        if self.status == Status.NOT_APPLICABLE and self.value is not None:
            raise ValueError("Not-applicable quantities cannot have a numeric value")
        if self.value is not None and self.status == Status.UNKNOWN and not self.source:
            raise ValueError(
                "Known values require measured/estimated status or an explicit source for unrecorded status"
            )

    def require_dimension(self, dimension: str):
        if UNITS[self.unit][0] != dimension:
            raise ValueError(f"Expected {dimension}, got {self.unit}")


@dataclass
class VisualReference:
    path: str
    kind: str = "photograph"
    caption: str | None = None


@dataclass
class CatalogReference:
    name: str = ""
    catalog_id: str | None = None


@dataclass
class MaterialEntry:
    id: str = field(default_factory=new_id)
    name: str = ""
    catalog_id: str | None = None
    category: str | None = None
    subcategory: str | None = None
    material_type: str | None = None
    identification_method: str | None = None
    classification_level: str | None = None
    mass: Quantity = field(default_factory=Quantity)

    def __post_init__(self):
        self.mass.require_dimension("mass")


@dataclass
class Resource:
    kind: str = "tool"
    reference: CatalogReference = field(default_factory=CatalogReference)
    quantity: Quantity | None = None
    notes: str | None = None


@dataclass
class Timing:
    total: Quantity = field(default_factory=lambda: Quantity(unit="s"))
    effective: Quantity = field(default_factory=lambda: Quantity(unit="s"))
    waiting: Quantity = field(default_factory=lambda: Quantity(unit="s"))

    def __post_init__(self):
        for quantity in (self.total, self.effective, self.waiting):
            quantity.require_dimension("time")


@dataclass
class Safety:
    risks: list[str] = field(default_factory=list)
    precautions: list[str] = field(default_factory=list)
    ppe: list[str] = field(default_factory=list)
    equipment: list[str] = field(default_factory=list)
    preconditions: list[str] = field(default_factory=list)


@dataclass
class CostEntry:
    category: str = "total"
    basis: str | None = None
    amount: Quantity = field(default_factory=lambda: Quantity(unit="EUR"))

    def __post_init__(self):
        if UNITS[self.amount.unit][0] not in (
            "cost",
            "specific_cost",
            "labor_rate",
            "execution_cost",
            "batch_cost",
        ):
            raise ValueError("A cost or cost-rate unit is required")


@dataclass
class CorrectiveAction:
    problem: str = ""
    correction: str = ""
    recovery: str = ""


@dataclass
class Waste:
    name: str = ""
    mass: Quantity = field(default_factory=Quantity)
    output_artifact_id: str | None = None

    def __post_init__(self):
        self.mass.require_dimension("mass")


@dataclass
class EnvironmentalData:
    emissions: list[Quantity] = field(default_factory=list)
    consumables: list[Resource] = field(default_factory=list)
    waste: list[Waste] = field(default_factory=list)
    calculation_method: str | None = None
    notes: str | None = None

    def __post_init__(self):
        for quantity in self.emissions:
            if UNITS[quantity.unit][0] not in (
                "mass",
                "emissions",
                "specific_emissions",
            ):
                raise ValueError("An emission quantity is required")


@dataclass
class MassLoss:
    name: str = ""
    output_artifact_id: str | None = None
    mass: Quantity = field(default_factory=Quantity)

    def __post_init__(self):
        self.mass.require_dimension("mass")


@dataclass
class CalculationResult:
    metric: str
    result: Quantity
    input_mass: Quantity = field(default_factory=Quantity)
    assumptions: str | None = None

    def __post_init__(self):
        self.input_mass.require_dimension("mass")
        if self.result.origin != Origin.CALCULATED:
            raise ValueError("Calculation results must have calculated origin")


@dataclass
class EnergyRange:
    lower: Quantity = field(default_factory=lambda: Quantity(unit="kWh"))
    upper: Quantity = field(default_factory=lambda: Quantity(unit="kWh"))

    def __post_init__(self):
        if UNITS[self.lower.unit][0] not in ("energy", "specific_energy"):
            raise ValueError("Energy bounds require energy units")
        upper = (
            convert(self.upper.value, self.upper.unit, self.lower.unit)
            if self.upper.value is not None
            else None
        )
        if (
            upper is not None
            and self.lower.value is not None
            and upper < self.lower.value
        ):
            raise ValueError("Energy range upper bound is below lower bound")


@dataclass
class EmissionFactor:
    amount: Quantity = field(default_factory=lambda: Quantity(unit="kg CO2e/kWh"))
    applicability: str | None = None
    reference_year: int | None = None

    def __post_init__(self):
        self.amount.require_dimension("emission_factor")


@dataclass
class AnalysisParameters:
    setup: Quantity = field(default_factory=lambda: Quantity(unit="s"))
    batch_mass: Quantity = field(default_factory=Quantity)
    batch_constrained: bool | None = None
    power: Quantity = field(default_factory=lambda: Quantity(unit="W"))
    energy_range: EnergyRange | None = None
    energy_method: str | None = None
    energy_carrier: str | None = None
    electricity_factor: EmissionFactor | None = None
    cost_breakdown_complete: bool = False

    def __post_init__(self):
        self.setup.require_dimension("time")
        self.batch_mass.require_dimension("mass")
        self.power.require_dimension("power")
