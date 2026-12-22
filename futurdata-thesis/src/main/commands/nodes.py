"""Reversible node/name/presentation edits for the canonical separation tree."""

from copy import deepcopy
from math import isfinite

from ..domain import Artifact, Process
from .history import Command


def checked_geometry(value):
    for number in (value.x, value.y):
        if (
            isinstance(number, bool)
            or not isinstance(number, (int, float))
            or not isfinite(number)
        ):
            raise ValueError("Position must be finite")
    for number in (value.width, value.height):
        if number is not None and (
            isinstance(number, bool)
            or not isinstance(number, (int, float))
            or not isfinite(number)
            or number <= 0
        ):
            raise ValueError("Node size must be positive and finite")


class TreeCommand(Command):
    """Shared dirty-state bookkeeping for validated reversible tree edits. Subclasses validate all proposed values before calling changed."""

    def __init__(self, session):
        self.session = session
        self.was_modified = False

    def changed(self):
        self.was_modified = self.session.modified
        self.session.modified = True

    def restored(self):
        self.session.modified = self.was_modified


class AddTreeNodeCommand(TreeCommand):
    def __init__(self, session, node, presentation):
        super().__init__(session)
        self.node = node
        self.presentation = deepcopy(presentation)

    def execute(self):
        if not isinstance(self.node, (Artifact, Process)):
            raise ValueError("Only Artifacts and Processes can be created")
        if any(
            node.id == self.node.id
            for node in (*self.session.tree.artifacts, *self.session.tree.processes)
        ):
            raise ValueError("Occurrence identifier already exists")
        checked_geometry(self.presentation)
        self.changed()
        collection = (
            self.session.tree.artifacts
            if isinstance(self.node, Artifact)
            else self.session.tree.processes
        )
        collection.append(self.node)
        self.session.tree.presentation.nodes[self.node.id] = deepcopy(self.presentation)

    def undo(self):
        tree = self.session.tree
        if any(
            edge.source == self.node.id or edge.target == self.node.id
            for edge in tree.connections
        ):
            raise ValueError("Undo attached connections first")
        collection = (
            tree.artifacts if isinstance(self.node, Artifact) else tree.processes
        )
        collection.remove(self.node)
        tree.presentation.nodes.pop(self.node.id, None)
        self.restored()

    def get_description(self):
        return "Add Artifact" if isinstance(self.node, Artifact) else "Add Process"


class DeleteTreeSelectionCommand(TreeCommand):
    def __init__(self, session, node_ids=(), connection_ids=()):
        super().__init__(session)
        self.node_ids, self.connection_ids = set(node_ids), set(connection_ids)

    def execute(self):
        tree = self.session.tree
        self.before = (
            list(tree.artifacts),
            list(tree.processes),
            list(tree.connections),
            deepcopy(tree.presentation),
            deepcopy(tree.pathways),
        )
        removed_edges = {
            edge.id
            for edge in tree.connections
            if edge.id in self.connection_ids
            or edge.source in self.node_ids
            or edge.target in self.node_ids
        }
        self.changed()
        tree.artifacts[:] = [
            node for node in tree.artifacts if node.id not in self.node_ids
        ]
        tree.processes[:] = [
            node for node in tree.processes if node.id not in self.node_ids
        ]
        tree.connections[:] = [
            edge for edge in tree.connections if edge.id not in removed_edges
        ]
        for key in self.node_ids:
            tree.presentation.nodes.pop(key, None)
        for key in removed_edges:
            tree.presentation.edges.pop(key, None)
        tree.presentation.sibling_order = {
            key: [child for child in children if child not in self.node_ids]
            for key, children in tree.presentation.sibling_order.items()
            if key not in self.node_ids
        }
        from ..services.pathways import reconcile_pathways

        old_names = {node.id: node.name for node in (*self.before[0], *self.before[1])}
        reconcile_pathways(tree, old_names)

    def undo(self):
        tree = self.session.tree
        artifacts, processes, connections, presentation, pathways = self.before
        tree.artifacts[:], tree.processes[:], tree.connections[:] = (
            artifacts,
            processes,
            connections,
        )
        tree.presentation = deepcopy(presentation)
        tree.pathways = deepcopy(pathways)
        self.restored()

    def get_description(self):
        return "Delete selected nodes/connections"


class RenameTreeNodeCommand(TreeCommand):
    def __init__(self, session, node_id, name):
        super().__init__(session)
        self.node_id, self.name = node_id, name

    def execute(self):
        node = self.session.tree.node(self.node_id)
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Enter a node name")
        self.old = node.name
        self.changed()
        node.name = self.name.strip()

    def undo(self):
        self.session.tree.node(self.node_id).name = self.old
        self.restored()

    def get_description(self):
        return "Edit node name"


class SetTreePresentationCommand(TreeCommand):
    def __init__(self, session, changes, description="Move/resize nodes"):
        super().__init__(session)
        self.changes = deepcopy(changes)
        self.description = description

    def execute(self):
        tree = self.session.tree
        for key, value in self.changes.items():
            tree.node(key)
            checked_geometry(value)

        self.old = {
            key: deepcopy(tree.presentation.nodes.get(key)) for key in self.changes
        }
        self.changed()
        tree.presentation.nodes.update(deepcopy(self.changes))

    def undo(self):
        for key, value in self.old.items():
            if value is None:
                self.session.tree.presentation.nodes.pop(key, None)
            else:
                self.session.tree.presentation.nodes[key] = deepcopy(value)
        self.restored()

    def get_description(self):
        return self.description
