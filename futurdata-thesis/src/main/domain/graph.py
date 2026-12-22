"""Read-only topology queries over canonical connections.

TreeQueries is a live facade: every call takes a fresh O(V+E) index, so retained
query objects reflect edits/undo immediately. Topology is an operation-local
snapshot for validators and future bulk render preparation. Traversals are
iterative and cycle-safe; no coordinates, UI IDs, repositories or caches.
"""

from __future__ import annotations

from dataclasses import dataclass

from .tree import Artifact, Process, SeparationTree, TreeConnection


class GraphQueryError(ValueError):
    """Queries never guess among ambiguous identities, parents, or roots."""


@dataclass(frozen=True)
class Branching:
    source_id: str
    relationship: str
    target_ids: tuple[str, ...]
    connection_ids: tuple[str, ...]

    @property
    def show_marker(self) -> bool:
        return len(self.target_ids) > 1


class Topology:
    """An operation-local adjacency index over canonical connections. Retaining this snapshot across edits is unsafe; live queries rebuild it."""

    def __init__(self, tree: SeparationTree):
        self.nodes = {}
        for node in (*tree.artifacts, *tree.processes):
            if not isinstance(node, (Artifact, Process)):
                raise GraphQueryError("Unsupported domain node")
            if (
                not isinstance(node.id, str)
                or not node.id.strip()
                or node.id in self.nodes
            ):
                raise GraphQueryError(
                    "Node occurrence identifiers must be unique nonempty strings"
                )
            self.nodes[node.id] = node
        self.outgoing = {key: [] for key in self.nodes}
        self.incoming = {key: [] for key in self.nodes}
        self.edges = tuple(tree.connections)
        for edge in self.edges:
            if not isinstance(edge, TreeConnection):
                raise GraphQueryError("Unsupported connection representation")
            if (
                not isinstance(edge.source, str)
                or not isinstance(edge.target, str)
                or edge.source not in self.nodes
                or edge.target not in self.nodes
            ):
                raise GraphQueryError("Connection endpoint does not exist")
            self.outgoing[edge.source].append(edge)
            self.incoming[edge.target].append(edge)

    def require(self, node_id: str, kind=None):
        if node_id not in self.nodes:
            raise GraphQueryError(f"Unknown node: {node_id}")
        node = self.nodes[node_id]
        if kind is not None and not isinstance(node, kind):
            raise GraphQueryError(f"Expected {kind.__name__}: {node_id}")
        return node

    def relationship(self, edge: TreeConnection) -> str:
        source, target = self.require(edge.source), self.require(edge.target)
        if isinstance(source, Artifact) and isinstance(target, Process):
            return "OR"
        if isinstance(source, Process) and isinstance(target, Artifact):
            return "AND"
        raise GraphQueryError("Connections must alternate Artifact and Process")

    def walk(self, node_id: str, *, reverse=False) -> tuple[str, ...]:
        """Breadth-first strict ancestors/descendants, excluding the starting node."""
        self.require(node_id)
        adjacency = self.incoming if reverse else self.outgoing
        seen, pending, result = {node_id}, [node_id], []
        index = 0
        while index < len(pending):
            current = pending[index]
            index += 1
            for edge in adjacency[current]:
                other = edge.source if reverse else edge.target
                if other not in seen:
                    seen.add(other)
                    pending.append(other)
                    result.append(other)
        return tuple(result)

    def roots(self) -> tuple[str, ...]:
        return tuple(
            key
            for key, node in self.nodes.items()
            if isinstance(node, Artifact) and not self.incoming[key]
        )

    def cycle_nodes(self) -> tuple[str, ...]:
        """Iterative DFS, identifying actual cycle members, not downstream leaves."""
        color, cyclic = {}, set()
        for start in self.nodes:
            if color.get(start, 0):
                continue
            path, positions = [start], {start: 0}
            color[start] = 1
            stack = [(start, iter(self.outgoing[start]))]
            while stack:
                node_id, children = stack[-1]
                edge = next(children, None)
                if edge is None:
                    color[node_id] = 2
                    stack.pop()
                    positions.pop(node_id)
                    path.pop()
                    continue
                child = edge.target
                if color.get(child, 0) == 1:
                    cyclic.update(path[positions[child] :])
                elif not color.get(child, 0):
                    color[child] = 1
                    positions[child] = len(path)
                    path.append(child)
                    stack.append((child, iter(self.outgoing[child])))
        return tuple(key for key in self.nodes if key in cyclic)


class TreeQueries:
    """Read-only public topology facade that reflects edits and undo immediately."""

    def __init__(self, tree: SeparationTree):
        self.tree = tree

    def root_candidates(self) -> tuple[Artifact, ...]:
        graph = Topology(self.tree)
        return tuple(graph.nodes[key] for key in graph.roots())

    def input_artifact(self, process_id: str) -> Artifact | None:
        graph = Topology(self.tree)
        graph.require(process_id, Process)
        parents = [
            graph.require(edge.source, Artifact) for edge in graph.incoming[process_id]
        ]
        if len(parents) > 1:
            raise GraphQueryError("Process has multiple inputs")
        return parents[0] if parents else None

    def producing_process(self, artifact_id: str) -> Process | None:
        graph = Topology(self.tree)
        graph.require(artifact_id, Artifact)
        parents = [
            graph.require(edge.source, Process) for edge in graph.incoming[artifact_id]
        ]
        if len(parents) > 1:
            raise GraphQueryError("Artifact has multiple producers")
        return parents[0] if parents else None

    def alternative_processes(self, artifact_id: str) -> tuple[Process, ...]:
        graph = Topology(self.tree)
        graph.require(artifact_id, Artifact)
        return tuple(
            graph.require(edge.target, Process) for edge in graph.outgoing[artifact_id]
        )

    def joint_outputs(self, process_id: str) -> tuple[Artifact, ...]:
        graph = Topology(self.tree)
        graph.require(process_id, Process)
        return tuple(
            graph.require(edge.target, Artifact) for edge in graph.outgoing[process_id]
        )

    def terminal_artifacts(self) -> tuple[Artifact, ...]:
        graph = Topology(self.tree)
        return tuple(
            node
            for key, node in graph.nodes.items()
            if isinstance(node, Artifact) and not graph.outgoing[key]
        )

    def artifact_role(self, artifact_id: str) -> str:
        graph = Topology(self.tree)
        graph.require(artifact_id, Artifact)
        if not graph.incoming[artifact_id]:
            return "root"
        return "intermediate" if graph.outgoing[artifact_id] else "terminal"

    def is_terminal(self, artifact_id: str) -> bool:
        graph = Topology(self.tree)
        graph.require(artifact_id, Artifact)
        return not graph.outgoing[artifact_id]

    def descendants(self, node_id: str) -> tuple[str, ...]:
        return Topology(self.tree).walk(node_id)

    def ancestors(self, node_id: str) -> tuple[str, ...]:
        return Topology(self.tree).walk(node_id, reverse=True)

    def relationship(self, edge: TreeConnection) -> str:
        return Topology(self.tree).relationship(edge)

    def branching(self, node_id: str) -> Branching:
        graph = Topology(self.tree)
        source = graph.require(node_id)
        edges = graph.outgoing[node_id]
        relationship = "OR" if isinstance(source, Artifact) else "AND"
        for edge in edges:
            graph.relationship(edge)
        return Branching(
            node_id,
            relationship,
            tuple(edge.target for edge in edges),
            tuple(edge.id for edge in edges),
        )

    def branching_markers(self) -> tuple[Branching, ...]:
        graph = Topology(self.tree)
        markers = []
        for key, node in graph.nodes.items():
            edges = graph.outgoing[key]
            if len(edges) < 2:
                continue
            for edge in edges:
                graph.relationship(edge)
            markers.append(
                Branching(
                    key,
                    "OR" if isinstance(node, Artifact) else "AND",
                    tuple(edge.target for edge in edges),
                    tuple(edge.id for edge in edges),
                )
            )
        return tuple(markers)

    def reachable_nodes(self, root_id: str | None = None) -> tuple[str, ...]:
        graph = Topology(self.tree)
        if root_id is None:
            roots = graph.roots()
            if len(roots) != 1:
                raise GraphQueryError(
                    "Specify a root when root candidates are ambiguous"
                )
            root_id = roots[0]
        graph.require(root_id, Artifact)
        return (root_id, *graph.walk(root_id))

    def disconnected_nodes(self, root_id: str | None = None) -> tuple[str, ...]:
        reachable = set(self.reachable_nodes(root_id))
        return tuple(key for key in Topology(self.tree).nodes if key not in reachable)
