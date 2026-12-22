"""Undoable named pathway edits, deliberately separate from graph relationships."""

from copy import deepcopy

from ..services.pathways import validate_configuration_ids
from .nodes import TreeCommand


class SetPathwaysCommand(TreeCommand):
    def __init__(self, session, pathways, description="Edit named pathways"):
        super().__init__(session)
        self.pathways = deepcopy(pathways)
        self.description = description

    def execute(self):
        validate_configuration_ids(self.pathways)
        self.old = deepcopy(self.session.tree.pathways)
        self.changed()
        self.session.tree.pathways[:] = deepcopy(self.pathways)

    def undo(self):
        self.session.tree.pathways[:] = deepcopy(self.old)
        self.restored()

    def get_description(self):
        return self.description
