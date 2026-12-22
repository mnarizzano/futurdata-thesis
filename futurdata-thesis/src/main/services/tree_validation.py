"""Shared separation-tree validation; no UI, storage or export dependencies.

Editing validity means no structural errors, NOT a completed executable pathway.
Completeness concerns are returned in either mode, never silently dropped.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..domain import Artifact, Instruction, Process, SeparationTree, TreeConnection
from ..domain.graph import Topology


class IssueKind(str, Enum):
    ERROR = "error"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    node_ids: tuple[str, ...] = ()
    connection_ids: tuple[str, ...] = ()
    kind: IssueKind = IssueKind.ERROR


@dataclass(frozen=True)
class ValidationResult:
    issues: tuple[ValidationIssue, ...] = ()
    require_complete: bool = False
    scope: str = "tree"

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.kind == IssueKind.ERROR)

    @property
    def incompleteness(self) -> tuple[ValidationIssue, ...]:
        return tuple(
            issue for issue in self.issues if issue.kind == IssueKind.INCOMPLETE
        )

    @property
    def structurally_valid(self) -> bool:
        return not self.errors

    @property
    def complete(self) -> bool:
        return self.scope == "tree" and not self.issues

    @property
    def valid(self) -> bool:
        return self.complete if self.require_complete else self.structurally_valid


class ConnectionValidationError(ValueError):
    def __init__(self, result: ValidationResult):
        self.result = result
        super().__init__("; ".join(issue.message for issue in result.issues))


def _identifier(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_tree(tree: SeparationTree, *, completed: bool = False) -> ValidationResult:
    issues = []

    def issue(code, message, nodes=(), edges=(), *, incomplete=False):
        issues.append(
            ValidationIssue(
                code,
                message,
                tuple(nodes),
                tuple(edges),
                IssueKind.INCOMPLETE if incomplete else IssueKind.ERROR,
            )
        )

    # Identity checks precede indexing, preventing collisions from hiding nodes.
    nodes, seen = [], set()
    indexable = True
    instruction_ids = set()
    for collection, expected in ((tree.artifacts, Artifact), (tree.processes, Process)):
        for node in collection:
            if not isinstance(node, expected):
                issue(
                    "invalid_node_type",
                    f"Expected {expected.__name__} in its node collection.",
                )
                indexable = False
                continue
            if not _identifier(node.id):
                issue(
                    "invalid_node_id",
                    "Occurrence identifiers must be nonempty strings.",
                )
                indexable = False
                continue
            if node.id in seen:
                issue(
                    "duplicate_node_id",
                    "Occurrence identifier is not unique.",
                    (node.id,),
                )
                indexable = False
            seen.add(node.id)
            nodes.append(node)
            if isinstance(node, Process):
                for instruction in node.instructions:
                    if not isinstance(instruction, Instruction):
                        issue(
                            "invalid_instruction",
                            "Instructions must be internal Instruction records.",
                            (node.id,),
                        )
                        continue
                    identifier = instruction.id
                    if not _identifier(identifier):
                        issue(
                            "invalid_instruction_id",
                            "Instruction identifier must be nonempty.",
                            (node.id,),
                        )
                    elif identifier in instruction_ids:
                        issue(
                            "duplicate_instruction_id",
                            "Instruction identifier is not unique.",
                            (node.id,),
                        )
                    if _identifier(identifier):
                        instruction_ids.add(identifier)

    edge_ids, pairs = set(), set()
    node_map = {node.id: node for node in nodes}
    for edge in tree.connections:
        if not isinstance(edge, TreeConnection):
            issue(
                "invalid_connection_type",
                "Only canonical TreeConnection records are supported.",
            )
            indexable = False
            continue
        affected = tuple(key for key in (edge.source, edge.target) if _identifier(key))
        if not _identifier(edge.id):
            issue(
                "invalid_connection_id",
                "Connection identifier must be a nonempty string.",
                affected,
            )
        elif edge.id in edge_ids:
            issue(
                "duplicate_connection_id",
                "Connection identifier is not unique.",
                affected,
                (edge.id,),
            )
        edge_ids.add(edge.id) if _identifier(edge.id) else None
        if not _identifier(edge.source) or not _identifier(edge.target):
            issue(
                "missing_endpoint",
                "Connection endpoints must identify existing nodes.",
                affected,
            )
            indexable = False
            continue
        pair = (edge.source, edge.target)
        if pair in pairs:
            issue(
                "duplicate_connection",
                "The directed connection already exists.",
                affected,
                (edge.id,),
            )
        pairs.add(pair)
        if edge.source == edge.target:
            issue(
                "self_connection",
                "A node cannot connect to itself.",
                affected,
                (edge.id,),
            )
        if edge.source not in node_map or edge.target not in node_map:
            issue(
                "missing_endpoint",
                "A connection endpoint does not exist.",
                affected,
                (edge.id,),
            )
            indexable = False
            continue
        source, target = node_map[edge.source], node_map[edge.target]
        if isinstance(source, Artifact) == isinstance(target, Artifact):
            issue(
                "same_type_connection",
                "Connections must alternate Artifact and Process.",
                affected,
                (edge.id,),
            )

    if not indexable:
        return ValidationResult(tuple(issues), completed)

    graph = Topology(tree)
    for node in nodes:
        incoming = graph.incoming[node.id]
        if len(incoming) > 1:
            code = (
                "multiple_process_inputs"
                if isinstance(node, Process)
                else "multiple_artifact_producers"
            )
            issue(
                code,
                "Each occurrence may have at most one parent.",
                (node.id, *(edge.source for edge in incoming)),
                (edge.id for edge in incoming),
            )
        if isinstance(node, Process):
            if not incoming:
                issue(
                    "process_input_required",
                    "Process needs one input Artifact.",
                    (node.id,),
                    incomplete=True,
                )
            if not graph.outgoing[node.id]:
                issue(
                    "process_output_required",
                    "Process needs at least one output Artifact.",
                    (node.id,),
                    incomplete=True,
                )

    cycles = graph.cycle_nodes()
    if cycles:
        issue("cycle", "The separation tree contains a directed cycle.", cycles)
    roots = graph.roots()
    if len(roots) != 1:
        issue(
            "root_count",
            f"Completed tree needs one root Artifact; found {len(roots)}.",
            roots,
            incomplete=True,
        )
    if len(roots) == 1:
        reachable = {roots[0], *graph.walk(roots[0])}
    else:
        # Without a unique root do not silently select a provisional one.
        reachable = set()
        for root in roots:
            reachable.add(root)
            reachable.update(graph.walk(root))
    disconnected = tuple(key for key in graph.nodes if key not in reachable)
    if disconnected:
        issue(
            "disconnected_nodes",
            "Nodes are not reachable from the root candidate(s).",
            disconnected,
            incomplete=True,
        )
    return ValidationResult(tuple(issues), completed)


def validate_connection(tree: SeparationTree, edge: TreeConnection) -> ValidationResult:
    """Check a proposed edge against the CURRENT tree without changing anything."""
    if not isinstance(edge, TreeConnection):
        return ValidationResult(
            (
                ValidationIssue(
                    "invalid_connection_type",
                    "Only canonical TreeConnection records are supported.",
                ),
            ),
            scope="connection",
        )
    existing = validate_tree(tree)
    if existing.errors:
        return ValidationResult(existing.errors, scope="connection")
    issues = []

    def issue(code, message):
        issues.append(
            ValidationIssue(
                code,
                message,
                tuple(key for key in (edge.source, edge.target) if _identifier(key)),
                (edge.id,) if _identifier(edge.id) else (),
            )
        )

    if not _identifier(edge.id):
        issue("invalid_connection_id", "Connection identifier must be nonempty.")
    elif any(item.id == edge.id for item in tree.connections):
        issue("duplicate_connection_id", "Connection identifier already exists.")
    if not _identifier(edge.source) or not _identifier(edge.target):
        issue("missing_endpoint", "Connection endpoints must identify existing nodes.")
        return ValidationResult(tuple(issues), scope="connection")
    graph = Topology(tree)
    if edge.source not in graph.nodes or edge.target not in graph.nodes:
        issue("missing_endpoint", "Connection endpoint does not exist.")
        return ValidationResult(tuple(issues), scope="connection")
    source, target = graph.nodes[edge.source], graph.nodes[edge.target]
    if edge.source == edge.target:
        issue("self_connection", "A node cannot connect to itself.")
    if isinstance(source, Artifact) == isinstance(target, Artifact):
        issue(
            "same_type_connection",
            "Only Artifact to Process or Process to Artifact is allowed.",
        )
    if any(item.target == edge.target for item in graph.outgoing[edge.source]):
        issue("duplicate_connection", "The directed connection already exists.")
    if graph.incoming[edge.target]:
        if isinstance(target, Process):
            issue(
                "multiple_process_inputs", "A Process may have only one input Artifact."
            )
        else:
            issue(
                "multiple_artifact_producers",
                "An Artifact occurrence may have only one producing Process.",
            )
    if edge.source == edge.target or edge.source in graph.walk(edge.target):
        issue("cycle", "This connection would create a directed cycle.")
    return ValidationResult(tuple(issues), scope="connection")
