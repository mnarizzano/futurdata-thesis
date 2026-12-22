"""Artifact/Process domain API. No Tkinter, repository, or exporter dependencies.

The legacy src.main.models API remains intact until editor and migration phases.
"""

from .tree import (
    Artifact,
    EdgePresentation,
    Instruction,
    NodePresentation,
    PathwaySelection,
    PhysicalDescription,
    Presentation,
    Process,
    SeparationTree,
    TreeConnection,
)
from .values import (
    CalculationResult,
    CatalogReference,
    CorrectiveAction,
    CostEntry,
    EnvironmentalData,
    MassLoss,
    MaterialEntry,
    Origin,
    Quantity,
    Resource,
    Safety,
    Status,
    Timing,
    VisualReference,
    Waste,
    convert,
)

__all__ = [
    "Artifact",
    "Process",
    "Instruction",
    "SeparationTree",
    "TreeConnection",
    "PathwaySelection",
    "NodePresentation",
    "EdgePresentation",
    "Presentation",
    "PhysicalDescription",
    "Quantity",
    "Status",
    "Origin",
    "MaterialEntry",
    "CatalogReference",
    "VisualReference",
    "Resource",
    "Timing",
    "Safety",
    "CostEntry",
    "CorrectiveAction",
    "EnvironmentalData",
    "MassLoss",
    "Waste",
    "convert",
    "CalculationResult",
]

from .values import AnalysisParameters, EmissionFactor, EnergyRange

__all__ += ["AnalysisParameters", "EnergyRange", "EmissionFactor"]
