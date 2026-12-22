"""Validated new-domain connection boundary using the existing CommandHistory.

This is the canonical editor session; the legacy controller retains its own model.
There is no repository handle or persistence callback. Session dirty state is
runtime editor state, never serialized into the domain JSON.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

from ..domain import SeparationTree, TreeConnection
from ..domain.values import new_id
from ..services.tree_validation import (
    ConnectionValidationError,
    ValidationIssue,
    ValidationResult,
    validate_connection,
)
from .history import Command, CommandHistory


@dataclass
class TreeEditSession:
    tree: SeparationTree
    modified: bool = False
    history: CommandHistory = field(default_factory=CommandHistory)

    def connect(
        self, source: str, target: str, *, connection_id: str | None = None
    ) -> ValidationResult:
        edge = TreeConnection(
            source, target, new_id() if connection_id is None else connection_id
        )
        result = validate_connection(self.tree, edge)
        if result.valid:
            self.history.execute(AddTreeConnectionCommand(self, edge))
        return result

    def disconnect(self, connection_id: str) -> ValidationResult:
        matches = [edge for edge in self.tree.connections if edge.id == connection_id]
        if len(matches) != 1:
            return ValidationResult(
                (
                    ValidationIssue(
                        "connection_not_unique",
                        "Expected one existing connection to delete.",
                        connection_ids=(connection_id,),
                    ),
                ),
                scope="connection",
            )
        self.history.execute(RemoveTreeConnectionCommand(self, connection_id))
        return ValidationResult(scope="connection")


class AddTreeConnectionCommand(Command):
    def __init__(self, session: TreeEditSession, edge: TreeConnection):
        self.session = session
        self.edge = edge
        self.previous_modified = False

    def execute(self):
        # Revalidate on execute/redo, not just during UI preflight.
        result = validate_connection(self.session.tree, self.edge)
        if not result.valid:
            raise ConnectionValidationError(result)
        self.previous_modified = self.session.modified
        self.session.tree.connections.append(self.edge)
        self.session.modified = True

    def undo(self):
        connections = self.session.tree.connections
        matches = [
            index for index, edge in enumerate(connections) if edge.id == self.edge.id
        ]
        if len(matches) != 1 or connections[matches[0]] != self.edge:
            raise ConnectionValidationError(
                ValidationResult(
                    (
                        ValidationIssue(
                            "connection_changed",
                            "Cannot undo a connection changed outside command history.",
                            (self.edge.source, self.edge.target),
                            (self.edge.id,),
                        ),
                    ),
                    scope="connection",
                )
            )
        connections.pop(matches[0])
        self.session.modified = self.previous_modified

    def get_description(self):
        return "Connect separation-tree nodes"


class RemoveTreeConnectionCommand(Command):
    def __init__(self, session: TreeEditSession, connection_id: str):
        self.session = session
        self.connection_id = connection_id
        self.edge = None
        self.index = None
        self.previous_modified = False

    def execute(self):
        matches = [
            (index, edge)
            for index, edge in enumerate(self.session.tree.connections)
            if edge.id == self.connection_id
        ]
        if len(matches) != 1:
            raise ConnectionValidationError(
                ValidationResult(
                    (
                        ValidationIssue(
                            "connection_not_unique",
                            "Expected one existing connection to delete.",
                            connection_ids=(self.connection_id,),
                        ),
                    ),
                    scope="connection",
                )
            )
        index, edge = matches[0]
        if self.edge is not None and edge != self.edge:
            raise ConnectionValidationError(
                ValidationResult(
                    (
                        ValidationIssue(
                            "connection_changed",
                            "Cannot delete a connection changed outside command history.",
                            (edge.source, edge.target),
                            (edge.id,),
                        ),
                    ),
                    scope="connection",
                )
            )
        self.index, self.edge = index, edge
        self.previous_modified = self.session.modified
        self.old_pathways = deepcopy(self.session.tree.pathways)
        self.session.tree.connections.pop(index)
        from ..services.pathways import reconcile_pathways

        reconcile_pathways(self.session.tree)
        self.session.modified = True

    def undo(self):
        if self.edge is None:
            raise ValueError("Command has not executed")
        result = validate_connection(self.session.tree, self.edge)
        if not result.valid:
            raise ConnectionValidationError(result)
        self.session.tree.connections.insert(self.index, self.edge)
        self.session.tree.pathways = deepcopy(self.old_pathways)
        self.session.modified = self.previous_modified

    def get_description(self):
        return "Disconnect separation-tree nodes"
