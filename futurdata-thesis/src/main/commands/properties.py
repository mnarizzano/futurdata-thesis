"""Atomic, reversible structured node edits. No UI or repository dependency."""

from copy import copy, deepcopy
from math import isfinite

from ..domain import Artifact
from ..domain.codec import decode, encode
from ..services.tree_validation import validate_tree
from .nodes import TreeCommand


class EditTreeNodeCommand(TreeCommand):
    def __init__(self, session, node_id, candidate):
        super().__init__(session)
        self.node_id = node_id
        self.candidate = deepcopy(candidate)

    def execute(self):
        tree = self.session.tree
        node = tree.node(self.node_id)
        if type(node) is not type(self.candidate) or self.candidate.id != node.id:
            raise ValueError("Node type and occurrence identifier cannot be changed")
        candidate = decode(type(node), encode(self.candidate))
        if not candidate.name.strip():
            raise ValueError("Enter a node name")
        if (
            isinstance(candidate, Artifact)
            and candidate.quantity is not None
            and (not isfinite(candidate.quantity) or candidate.quantity < 0)
        ):
            raise ValueError("Quantity must be finite and nonnegative")
        proposed = copy(tree)
        proposed.artifacts = [
            candidate if item.id == node.id else item for item in tree.artifacts
        ]
        proposed.processes = [
            candidate if item.id == node.id else item for item in tree.processes
        ]
        result = validate_tree(proposed)
        if not result.valid:
            raise ValueError("; ".join(issue.message for issue in result.errors))
        self.old = deepcopy(node.__dict__)
        self.changed()
        node.__dict__.clear()
        node.__dict__.update(deepcopy(candidate.__dict__))

    def undo(self):
        node = self.session.tree.node(self.node_id)
        node.__dict__.clear()
        node.__dict__.update(deepcopy(self.old))
        self.restored()

    def get_description(self):
        return "Edit Artifact/Process properties"
