"""Artifact/Process domain, coexisting with the legacy editor.

This module stores drafts and exposes topology projections only. Rejection of
invalid connections and completed-tree validation live in shared services.
No inferred root, parent, role, or AND/OR classification is stored twice.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .values import (
    AnalysisParameters,
    CalculationResult,
    CatalogReference,
    CorrectiveAction,
    CostEntry,
    EnvironmentalData,
    MassLoss,
    MaterialEntry,
    Quantity,
    Resource,
    Safety,
    Timing,
    VisualReference,
    new_id,
)


@dataclass
class PhysicalDescription:
    characteristics: str = ""
    constituent_components: str = ""
    assembly: str = ""
    connections: str = ""
    notes: str = ""


@dataclass
class Artifact:
    """One physical occurrence in the separation tree. Equivalent outputs from mutually exclusive alternatives retain different occurrence IDs."""

    id: str = field(default_factory=new_id)
    name: str = ""
    artifact_type_id: str | None = None
    recovery_classification: str | None = None
    mass: Quantity = field(default_factory=Quantity)
    materials: list[MaterialEntry] = field(default_factory=list)
    unidentified_material_mass: Quantity = field(default_factory=Quantity)
    physical: PhysicalDescription = field(default_factory=PhysicalDescription)
    visuals: list[VisualReference] = field(default_factory=list)
    color: CatalogReference | None = None
    quantity: float | None = None
    brand: str | None = None
    model: str | None = None
    # Retain compatible fields not yet modeled explicitly; never infer measurements.
    extensions: dict = field(default_factory=dict)

    def __post_init__(self):
        self.mass.require_dimension("mass")
        self.unidentified_material_mass.require_dimension("mass")


@dataclass
class Instruction:
    """One ordered activity owned by a Process, never an independent graph node."""

    id: str = field(default_factory=new_id)
    target: str | None = None
    text: str = ""
    visuals: list[VisualReference] = field(default_factory=list)
    tools: list[CatalogReference] = field(default_factory=list)
    repetitions: int | None = None
    continue_when: str | None = None
    notes: str | None = None
    duration: Quantity = field(default_factory=lambda: Quantity(unit="s"))
    extensions: dict = field(default_factory=dict)

    def __post_init__(self):
        self.duration.require_dimension("time")
        if self.repetitions is not None and (
            isinstance(self.repetitions, bool)
            or not isinstance(self.repetitions, int)
            or self.repetitions < 1
        ):
            raise ValueError("Repetitions must be a positive integer or unknown")


@dataclass
class Process:
    """A separation operation with one input Artifact and jointly produced outputs. Instruction list order is the execution order."""

    id: str = field(default_factory=new_id)
    code: str | None = None
    execution_order: int | None = None
    name: str = ""
    version: str | None = None
    method: str | None = None
    description: str = ""
    purpose: str = ""
    expected_result: str = ""
    visuals: list[VisualReference] = field(default_factory=list)
    # Array order is the sole instruction execution order.
    instructions: list[Instruction] = field(default_factory=list)
    resources: list[Resource] = field(default_factory=list)
    timing: Timing = field(default_factory=Timing)
    productivity: list[Quantity] = field(default_factory=list)
    energy: list[Quantity] = field(default_factory=list)
    safety: Safety = field(default_factory=Safety)
    costs: list[CostEntry] = field(default_factory=list)
    analysis: AnalysisParameters = field(default_factory=AnalysisParameters)
    calculated_results: list[CalculationResult] = field(default_factory=list)
    corrective_actions: list[CorrectiveAction] = field(default_factory=list)
    environment: EnvironmentalData = field(default_factory=EnvironmentalData)
    # None = not recorded; [] = explicitly recorded no losses.
    mass_losses: list[MassLoss] | None = None
    extensions: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.execution_order is not None and (
            isinstance(self.execution_order, bool)
            or not isinstance(self.execution_order, int)
        ):
            raise ValueError("Execution order must be an integer or unknown")
        for quantity in self.productivity:
            quantity.require_dimension("productivity")
        for quantity in self.energy:
            if quantity.unit not in ("Wh", "kWh", "MJ", "kWh/kg", "kWh/t"):
                raise ValueError("An energy or specific-energy unit is required")


@dataclass(frozen=True)
class TreeConnection:
    """The authoritative directed edge. Endpoint node types determine OR or AND; neither relationship is stored independently."""

    source: str
    target: str
    id: str = field(default_factory=new_id)


@dataclass
class PathwaySelection:
    """Named choices of one outgoing Process at each encountered OR branch. AND outputs are determined by topology, not selected individually."""

    id: str = field(default_factory=new_id)
    name: str = ""
    # Input Artifact occurrence -> selected outgoing Process occurrence.
    choices: dict[str, str] = field(default_factory=dict)
    invalidations: dict[str, str] = field(default_factory=dict)


@dataclass
class NodePresentation:
    x: float = 0.0
    y: float = 0.0
    width: float | None = None
    height: float | None = None
    fill: str | None = None


@dataclass
class EdgePresentation:
    from_anchor: str = "bottom"
    to_anchor: str = "top"


@dataclass
class Presentation:
    nodes: dict[str, NodePresentation] = field(default_factory=dict)
    edges: dict[str, EdgePresentation] = field(default_factory=dict)
    canvas_size: list[float] | None = None
    zoom_level: float = 1.0
    grid_enabled: bool = True
    snap_to_grid: bool = True
    sibling_order: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class SeparationTree:
    """Editable project state, including incomplete drafts. Shared services distinguish structural validity from completed-tree requirements."""

    project_id: str = field(default_factory=new_id)
    metadata: dict = field(default_factory=dict)
    artifacts: list[Artifact] = field(default_factory=list)
    processes: list[Process] = field(default_factory=list)
    connections: list[TreeConnection] = field(default_factory=list)
    pathways: list[PathwaySelection] = field(default_factory=list)
    presentation: Presentation = field(default_factory=Presentation)
    catalogs: dict = field(default_factory=dict)
    provenance: dict = field(default_factory=dict)
    format: str = "ariadne.separation-tree"
    schema_version: str = "3.0"

    def __post_init__(self):
        if self.format != "ariadne.separation-tree" or self.schema_version != "3.0":
            raise ValueError("Unsupported separation-tree format or schema version")

    def node(self, node_id: str) -> Artifact | Process:
        matches = [
            node for node in (*self.artifacts, *self.processes) if node.id == node_id
        ]
        if len(matches) != 1:
            raise ValueError(f"Expected one node for occurrence {node_id}")
        return matches[0]

    def outgoing(self, node_id: str) -> list[str]:
        return [edge.target for edge in self.connections if edge.source == node_id]

    def incoming(self, node_id: str) -> list[str]:
        return [edge.source for edge in self.connections if edge.target == node_id]

    def relationship(self, edge: TreeConnection) -> str:
        from .graph import TreeQueries

        return TreeQueries(self).relationship(edge)

    def artifact_role(self, node_id: str) -> str:
        from .graph import TreeQueries

        return TreeQueries(self).artifact_role(node_id)

    def is_terminal(self, node_id: str) -> bool:
        from .graph import TreeQueries

        return TreeQueries(self).is_terminal(node_id)

    def to_dict(self) -> dict:
        from .codec import encode

        return encode(self)

    @classmethod
    def from_dict(cls, data: dict) -> SeparationTree:
        from .codec import decode

        if (
            data.get("format") != "ariadne.separation-tree"
            or data.get("schema_version") != "3.0"
        ):
            raise ValueError(
                "Explicit supported format and schema_version are required"
            )
        return decode(cls, data)
