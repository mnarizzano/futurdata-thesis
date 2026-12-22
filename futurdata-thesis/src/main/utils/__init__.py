"""
Utilities package for Disassembly Flow Diagram
"""

from .commands import (
    AddConnectionCommand,
    AddShapeCommand,
    Command,
    CommandHistory,
    EditShapePropertiesCommand,
    MoveShapeCommand,
    MultiCommand,
    RemoveConnectionCommand,
    RemoveShapeCommand,
)
from .geometry import (
    angle_between_points,
    distance,
    get_arrow_points,
    point_in_rect,
    rect_intersects,
    snap_to_grid,
)
from .geometry import (
    calculate_bezier_point as calculate_bezier_point,
)
from .geometry import (
    calculate_bounding_rect as calculate_bounding_rect,
)
from .geometry import (
    find_alignment_guides as find_alignment_guides,
)
from .geometry import (
    normalize_rect as normalize_rect,
)
from .serializer import DiagramSerializer

__all__ = [
    "distance",
    "angle_between_points",
    "snap_to_grid",
    "point_in_rect",
    "rect_intersects",
    "get_arrow_points",
    "Command",
    "CommandHistory",
    "AddShapeCommand",
    "RemoveShapeCommand",
    "MoveShapeCommand",
    "AddConnectionCommand",
    "RemoveConnectionCommand",
    "EditShapePropertiesCommand",
    "MultiCommand",
    "DiagramSerializer",
]
