"""Iterative selected-path traversal and configuration validation, without UI/storage.

Choices select ONE outgoing Process per encountered Artifact. Every AND output
is included; a sole Process is followed automatically. No route enumeration.
"""

from dataclasses import dataclass

from ..domain import Artifact, Process
from ..domain.graph import Topology
from .tree_validation import validate_tree


@dataclass(frozen=True)
class PathwayEvaluation:
    root_id: str | None = None
    artifact_ids: tuple[str, ...] = ()
    process_ids: tuple[str, ...] = ()
    connection_ids: tuple[str, ...] = ()
    terminal_ids: tuple[str, ...] = ()
    unresolved_ids: tuple[str, ...] = ()
    issues: tuple[str, ...] = ()

    @property
    def complete(self):
        return not self.issues and not self.unresolved_ids and self.root_id is not None

    @property
    def node_ids(self):
        return frozenset((*self.artifact_ids, *self.process_ids))


def validate_configuration_ids(pathways):
    identifiers, names = set(), set()
    for pathway in pathways:
        if not pathway.id or pathway.id in identifiers:
            raise ValueError("Pathway identifiers must be unique")
        if not pathway.name.strip() or pathway.name.strip().casefold() in names:
            raise ValueError("Pathway names must be nonempty and unique")
        identifiers.add(pathway.id)
        names.add(pathway.name.strip().casefold())


def choice_problems(tree, pathway):
    nodes = {node.id: node for node in (*tree.artifacts, *tree.processes)}
    pairs = {(edge.source, edge.target) for edge in tree.connections}
    result = {}
    for artifact, process in pathway.choices.items():
        if (
            not isinstance(nodes.get(artifact), Artifact)
            or not isinstance(nodes.get(process), Process)
            or (artifact, process) not in pairs
        ):
            result[artifact] = (
                f"Choice {artifact} -> {process} is no longer an available alternative"
            )
    return result


def reconcile_pathways(tree, old_names=None):
    """Call only inside an undoable graph command (not during rendering)."""
    names = {node.id: node.name for node in (*tree.artifacts, *tree.processes)}
    names.update(old_names or {})
    messages = []
    for pathway in tree.pathways:
        for artifact, problem in choice_problems(tree, pathway).items():
            process = pathway.choices.pop(artifact)
            message = (
                f"Choice at {names.get(artifact, artifact)} was invalidated: "
                f"{names.get(process, process)} was removed or disconnected."
            )
            pathway.invalidations[artifact] = message
            messages.append(f"{pathway.name}: {message}")
    return tuple(messages)


def evaluate_pathway(tree, pathway=None):
    validation = validate_tree(tree, completed=True)
    if validation.errors:
        return PathwayEvaluation(
            issues=tuple(issue.message for issue in validation.errors)
        )
    graph = Topology(tree)
    roots = graph.roots()
    if len(roots) != 1:
        return PathwayEvaluation(issues=("The tree needs one starting Artifact.",))
    root = roots[0]
    choices = pathway.choices if pathway is not None else {}
    issues = [issue.message for issue in validation.incompleteness]
    if pathway is not None:
        issues.extend(choice_problems(tree, pathway).values())
        issues.extend(pathway.invalidations.values())
    artifacts, processes, connections, terminals, unresolved = [], [], [], [], []
    pending, visited, cursor = [root], set(), 0
    while cursor < len(pending):
        artifact = pending[cursor]
        cursor += 1
        if artifact in visited:
            continue
        visited.add(artifact)
        artifacts.append(artifact)
        alternatives = graph.outgoing[artifact]
        if not alternatives:
            terminals.append(artifact)
            continue
        chosen = choices.get(artifact)
        if chosen is None and len(alternatives) == 1:
            edge = alternatives[0]
        elif chosen is None:
            unresolved.append(artifact)
            continue
        else:
            edge = next((edge for edge in alternatives if edge.target == chosen), None)
            if edge is None:
                unresolved.append(artifact)
                continue
        processes.append(edge.target)
        connections.append(edge.id)
        for output in graph.outgoing[edge.target]:
            connections.append(output.id)
            pending.append(output.target)
    return PathwayEvaluation(
        root,
        tuple(artifacts),
        tuple(processes),
        tuple(connections),
        tuple(terminals),
        tuple(unresolved),
        tuple(dict.fromkeys(issues)),
    )


def order_separation_processes(tree, included=None):
    """Kahn dependency levels, stable IDs for ties; no coordinate ordering."""
    from ..domain import Process
    from ..domain.graph import Topology

    graph = Topology(tree)
    allowed = set(graph.nodes) if included is None else set(included)
    degree = {
        key: sum(e.source in allowed for e in graph.incoming[key]) for key in allowed
    }

    def priority(key):
        order = getattr(graph.nodes[key], "execution_order", None)
        return (order is None, order if order is not None else 0, key)

    ready = sorted((key for key, n in degree.items() if n == 0), key=priority)
    ordered = []
    while ready:
        following = []
        for key in ready:
            if isinstance(graph.nodes[key], Process):
                ordered.append(key)
            for edge in graph.outgoing[key]:
                if edge.target in degree:
                    degree[edge.target] -= 1
                    if degree[edge.target] == 0:
                        following.append(edge.target)
        ready = sorted(following, key=priority)
    # Documentation mode retains cyclic/unreachable records, labelled by validation.
    return tuple(
        ordered
        + sorted(
            key
            for key in allowed
            if isinstance(graph.nodes[key], Process) and key not in ordered
        )
    )
