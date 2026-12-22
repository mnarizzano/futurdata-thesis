"""Small static overview prepared once, not separately traversed by exporters."""

from collections import deque
from html import escape

from ..domain import Artifact


def topology_svg(graph, included, edges):
    if len(included) > 150:
        return "<p>Large tree: use the branch-specific Process sections and relationship table below.</p>"
    roots = sorted(
        key
        for key in included
        if not any(e.source in included for e in graph.incoming[key])
    )
    levels = {}
    pending = deque((key, 0) for key in roots)
    while pending:
        key, level = pending.popleft()
        if key in levels:
            continue
        levels[key] = level
        pending.extend(
            (e.target, level + 1) for e in graph.outgoing[key] if e.target in included
        )
    for key in sorted(included):
        if key not in levels:
            levels[key] = max(levels.values(), default=0) + 1
    grouped = {}
    for key, level in levels.items():
        grouped.setdefault(level, []).append(key)
    width = max((len(keys) for keys in grouped.values()), default=1) * 220 + 40
    height = (max(grouped, default=0) + 1) * 115 + 30
    positions = {}
    for level, keys in grouped.items():
        for index, key in enumerate(sorted(keys)):
            positions[key] = (
                25 + (index + 0.5) * width / (len(keys) + 0.25),
                35 + level * 115,
            )
    parts = [
        f"<svg role='img' aria-label='AND-OR tree overview' viewBox='0 0 {width + 120} {height + 50}' xmlns='http://www.w3.org/2000/svg'>"
    ]
    parts.append(
        "<defs><marker id='arrow' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='6' markerHeight='6' orient='auto'><path d='M 0 0 L 10 5 L 0 10 z' fill='#526573'/></marker></defs>"
    )
    for edge in edges:
        x, y = positions[edge.source]
        tx, ty = positions[edge.target]
        parts.append(
            f"<path d='M{x} {y + 32} L{tx} {ty - 25}' stroke='#526573' fill='none' marker-end='url(#arrow)'/>"
        )
        parts.append(
            f"<text x='{(x + tx) / 2 + 4}' y='{(y + ty) / 2}'>{graph.relationship(edge)}</text>"
        )
    for key, (x, y) in positions.items():
        node = graph.nodes[key]
        if isinstance(node, Artifact):
            parts.append(
                f"<rect x='{x - 90}' y='{y - 25}' width='180' height='55' rx='4' fill='#ffe6c5' stroke='#334a5a'/>"
            )
        else:
            parts.append(
                f"<polygon points='{x},{y - 30} {x + 95},{y} {x},{y + 35} {x - 95},{y}' fill='#dcebfa' stroke='#334a5a'/>"
            )
        title = escape(node.name)
        parts.append(
            f"<text text-anchor='middle' x='{x}' y='{y}'><title>{title}</title>{escape(node.name[:23])}</text>"
        )
        parts.append(
            f"<text text-anchor='middle' x='{x}' y='{y + 18}'>{escape(key[:22])}</text>"
        )
    return "".join(parts) + "</svg>"
