"""Geometry/layout projections of the canonical tree, never a second graph model."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from math import hypot

from ..domain import Artifact, NodePresentation
from ..domain.graph import Topology


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    width: float
    height: float
    diamond: bool = False

    @property
    def bounds(self):
        return (
            self.x - self.width / 2,
            self.y - self.height / 2,
            self.x + self.width / 2,
            self.y + self.height / 2,
        )

    def anchor(self, target):
        dx, dy = target[0] - self.x, target[1] - self.y
        if not dx and not dy:
            return self.x, self.y + self.height / 2
        if self.diamond:
            factor = 1 / (abs(dx) / (self.width / 2) + abs(dy) / (self.height / 2))
        else:
            factor = min(
                self.width / 2 / abs(dx) if dx else float("inf"),
                self.height / 2 / abs(dy) if dy else float("inf"),
            )
        return self.x + dx * factor, self.y + dy * factor


@dataclass(frozen=True)
class EdgeRoute:
    connection_id: str
    start: tuple[float, float]
    end: tuple[float, float]


@dataclass(frozen=True)
class BranchMarker:
    source_id: str
    relationship: str
    center: tuple[float, float]
    trunk_start: tuple[float, float]


@dataclass(frozen=True)
class BranchVisibility:
    """Transient view projection; never stored in the scientific project."""

    visible_ids: frozenset[str]
    hidden_ids: frozenset[str]
    descendant_counts: dict[str, int]
    child_counts: dict[str, int]


def branch_visibility(tree, collapsed=()):
    """Linear, iterative projection of a validated editing forest, including orphans."""
    graph = Topology(tree)
    collapsed = set(collapsed)
    visited, visible, counts = set(), set(), {}
    roots = [key for key in graph.nodes if not graph.incoming[key]]
    for root in [*roots, *graph.nodes]:
        if root in visited:
            continue
        pending = [(root, False, False)]
        while pending:
            key, hidden, exiting = pending.pop()
            if exiting:
                counts[key] = sum(
                    1 + counts.get(e.target, 0) for e in graph.outgoing[key]
                )
                continue
            if key in visited:
                continue
            visited.add(key)
            if not hidden:
                visible.add(key)
            pending.append((key, hidden, True))
            pending.extend(
                (e.target, hidden or key in collapsed, False)
                for e in reversed(graph.outgoing[key])
                if e.target not in visited
            )
    return BranchVisibility(
        frozenset(visible),
        frozenset(graph.nodes.keys() - visible),
        counts,
        {key: len(edges) for key, edges in graph.outgoing.items()},
    )


def connectors(tree, boxes):
    """One route per canonical edge; shared trunks are non-editable decorations."""
    graph = Topology(tree)
    routes, markers = [], []
    for source_id, edges in graph.outgoing.items():
        edges = [
            edge for edge in edges if edge.source in boxes and edge.target in boxes
        ]
        if not edges:
            continue
        box = boxes[source_id]
        center = None
        if len(edges) > 1:
            targets = [boxes[edge.target] for edge in edges]
            cx = sum(target.x for target in targets) / len(targets)
            cy = sum(target.y for target in targets) / len(targets)
            dx, dy = cx - box.x, cy - box.y
            if not dx and not dy:
                dy = 1
            distance = hypot(dx, dy)
            boundary = box.anchor((box.x + dx, box.y + dy))
            center = (
                boundary[0] + dx / distance * 48,
                boundary[1] + dy / distance * 48,
            )
            markers.append(
                BranchMarker(
                    source_id,
                    graph.relationship(edges[0]),
                    center,
                    boundary,
                )
            )
        for edge in edges:
            graph.relationship(edge)
            target = boxes[edge.target]
            start = center if center is not None else box.anchor((target.x, target.y))
            end = target.anchor(start)
            routes.append(EdgeRoute(edge.id, start, end))
    return tuple(routes), tuple(markers)


@dataclass(frozen=True)
class OutlineRow:
    item_id: str
    parent_id: str
    shape_id: str | None
    label: str
    tags: tuple[str, ...] = ()


def outline_rows(tree, *, groups=False, included=None):
    """Alternating hierarchy, including provisional disconnected editing fragments."""
    graph = Topology(tree)
    roots = [key for key in graph.nodes if not graph.incoming[key]]
    roots += [key for key in graph.nodes if key not in roots]
    visited, rows = set(), []
    for root in roots:
        stack = [(root, "", "")]
        while stack:
            key, parent, relationship = stack.pop()
            if key in visited:
                continue
            visited.add(key)
            node = graph.nodes[key]
            if isinstance(node, Artifact):
                role = (
                    "Root"
                    if not graph.incoming[key]
                    else "Intermediate"
                    if graph.outgoing[key]
                    else "Terminal"
                )
                kind = f"Artifact / {role}"
            else:
                kind = "Process"
            prefix = f"{relationship}: " if relationship else ""
            item = f"node:{key}"
            tags = (
                ()
                if included is None
                else ("included" if key in included else "excluded",)
            )
            rows.append(
                OutlineRow(
                    item,
                    parent,
                    key,
                    f"{prefix}{node.name or 'Unnamed'} [{kind}]",
                    tags,
                )
            )
            children = graph.outgoing[key]
            if groups and len(children) > 1:
                relationship_name = graph.relationship(children[0])
                group = f"group:{key}:{relationship_name}"
                rows.append(
                    OutlineRow(
                        group,
                        item,
                        None,
                        "OR - Alternatives"
                        if relationship_name == "OR"
                        else "AND - Joint outputs",
                        tags,
                    )
                )
                stack.extend((edge.target, group, "") for edge in reversed(children))
            else:
                stack.extend(
                    (edge.target, item, graph.relationship(edge))
                    for edge in reversed(children)
                )
    return tuple(rows)


def automatic_layout(tree, boxes, *, orientation="vertical", gap=65, level_gap=130):
    """Iterative subtree-span layout. Returns presentation changes, never mutates."""
    if orientation not in ("vertical", "horizontal"):
        raise ValueError("Unknown layout orientation")
    graph = Topology(tree)
    if graph.cycle_nodes():
        raise ValueError("Repair cycles before automatic layout")
    roots = [key for key in graph.nodes if not graph.incoming[key]]
    order, levels, seen = [], {}, set()
    for root in roots:
        pending = [(root, 0)]
        while pending:
            key, level = pending.pop()
            if key in seen:
                continue
            seen.add(key)
            levels[key] = level
            order.append(key)
            pending.extend(
                (edge.target, level + 1) for edge in reversed(graph.outgoing[key])
            )
    if len(seen) != len(graph.nodes):
        raise ValueError("Tree contains unreachable cyclic fragments")
    horizontal = orientation == "horizontal"
    spans = {}
    for key in reversed(order):
        children = graph.outgoing[key]
        own_size = boxes[key].height if horizontal else boxes[key].width
        spans[key] = max(
            own_size,
            sum(spans[edge.target] for edge in children)
            + gap * max(0, len(children) - 1),
        )
    level_sizes = {}
    for key in order:
        level = levels[key]
        level_sizes[level] = max(
            level_sizes.get(level, 0),
            boxes[key].width if horizontal else boxes[key].height,
        )
    centers, cursor = {}, 100
    for level in sorted(level_sizes):
        centers[level] = cursor + level_sizes[level] / 2
        cursor += level_sizes[level] + level_gap
    result, root_cursor = {}, 100
    for root in roots:
        pending = [(root, root_cursor)]
        root_cursor += spans[root] + gap
        while pending:
            key, left = pending.pop()
            across, down = left + spans[key] / 2, centers[levels[key]]
            existing = deepcopy(tree.presentation.nodes.get(key, NodePresentation()))
            existing.x, existing.y = (down, across) if horizontal else (across, down)
            result[key] = existing
            children = graph.outgoing[key]
            occupied = sum(spans[edge.target] for edge in children) + gap * max(
                0, len(children) - 1
            )
            child_cursor = left + (spans[key] - occupied) / 2
            positions = []
            for edge in children:
                positions.append((edge.target, child_cursor))
                child_cursor += spans[edge.target] + gap
            pending.extend(reversed(positions))
    return result
