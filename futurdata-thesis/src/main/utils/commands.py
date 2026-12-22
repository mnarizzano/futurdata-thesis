"""Legacy shape commands; shared history lives in commands.history."""

from copy import deepcopy
from typing import List

from ..commands.history import Command as Command
from ..commands.history import CommandHistory as CommandHistory


class AddShapeCommand(Command):
    """Command for adding a shape into a diagram layout."""

    def __init__(self, diagram, shape):
        """
        Initializes references to the target canvas model and shape definition.

        Args:
            diagram (any): The parent diagram model container managing application shapes.
            shape (any): The concrete shape node instance to be introduced.
        """
        self.diagram = diagram
        self.shape = shape

    def execute(self):
        """Inserts the shape into the diagram model container."""
        self.diagram.add_shape(self.shape)

    def undo(self):
        """Removes the shape from the diagram model container."""
        self.diagram.remove_shape(self.shape)

    def get_description(self) -> str:
        """Returns a formatted descriptive string describing the shape creation event."""
        return f"Add {self.shape.shape_type}"


class RemoveShapeCommand(Command):
    """Handles systemic shape removals while tracking orphaned connectors for fallback recovery."""

    def __init__(self, diagram, shape):
        """
        Initializes the removal transaction state and empty connection cache hooks.

        Args:
            diagram (any): The parent diagram model context containing graph assets.
            shape (any): The node component target flagged for complete deletion.
        """
        self.diagram = diagram
        self.shape = shape
        self.removed_connections = []

    def execute(self):
        """Caches linked connections before purging the shape object entirely from canvas arrays."""
        self.removed_connections = self.diagram.get_connections_for_shape(self.shape)
        self.diagram.remove_shape(self.shape)

    def undo(self):
        """Restores the missing node and reconstructs its severed connector lines."""
        self.diagram.add_shape(self.shape)
        for conn in self.removed_connections:
            self.diagram.add_connection(conn)

    def get_description(self) -> str:
        """Returns a formatted descriptive label identifying the shape removal operation."""
        return f"Remove {self.shape.shape_type}"


class MoveShapeCommand(Command):
    """Encapsulates translation operations across single or multiple diagram items."""

    def __init__(self, shapes, dx, dy, diagram=None):
        """
        Standardizes single instances into lists and caches directional coordinate offsets.

        Args:
            shapes (any or List[any]): A single shape or list of shapes to apply displacement offsets onto.
            dx (float or int): Horizontal delta coordinate translation offset.
            dy (float or int): Vertical delta coordinate translation offset.
        """
        self.shapes = shapes if isinstance(shapes, list) else [shapes]
        self.diagram = diagram
        self.dx = dx
        self.dy = dy

    def execute(self):
        """Applies positive coordinate translations to all tracked canvas entities."""
        for shape in self.shapes:
            shape.move(self.dx, self.dy)
        if self.diagram is not None:
            self.diagram.modified = True

    def undo(self):
        """Applies inverse coordinate offsets to snap entities back to their origins."""
        for shape in self.shapes:
            shape.move(-self.dx, -self.dy)
        if self.diagram is not None:
            self.diagram.modified = True

    def get_description(self) -> str:
        """
        Constructs context labels showing whether single or multiple shapes were moved.

        Returns:
            str: Text indicating either the singular shape name or the collective displacement count.
        """
        if len(self.shapes) == 1:
            return f"Move {self.shapes[0].shape_type}"
        return f"Move {len(self.shapes)} shapes"


class AddConnectionCommand(Command):
    """Manages structural graph linking operations between node endpoints."""

    def __init__(self, diagram, connection):
        """
        Initializes targeted data references for diagram scopes and connection objects.

        Args:
            diagram (any): The active diagram data instance managing relationships.
            connection (any): The new edge entity containing link nodes metadata.
        """
        self.diagram = diagram
        self.connection = connection

    def execute(self):
        """Establishes a connection path link across diagram nodes."""
        self.diagram.add_connection(self.connection)

    def undo(self):
        """Severs the established connection path link from the diagram layout."""
        self.diagram.remove_connection(self.connection)

    def get_description(self) -> str:
        """
        Provides a descriptor label for new path routing operations.

        Returns:
            str: Describing text ("Add connection").
        """
        return "Add connection"


class RemoveConnectionCommand(Command):
    """Manages manual disconnection events of structural edge components."""

    def __init__(self, diagram, connection):
        """
        Initializes diagram containers and connection descriptors for deletion.

        Args:
            diagram (any): The active diagram tracking schema components.
            connection (any): The specific layout connection line target to safely slice out.
        """
        self.diagram = diagram
        self.connection = connection

    def execute(self):
        """Removes the designated visual link line connection."""
        self.diagram.remove_connection(self.connection)

    def undo(self):
        """Reinserts the visual link line configuration back into the active pool."""
        self.diagram.add_connection(self.connection)

    def get_description(self) -> str:
        """
        Provides a descriptor label for path removal activities.

        Returns:
            str: Describing text ("Remove connection").
        """
        return "Remove connection"


class EditShapePropertiesCommand(Command):
    """Manages attributes mutations, supporting reversible changes on properties schemas."""

    def __init__(self, shape, old_properties, new_properties, diagram=None):
        """
        Caches snapshot data structures representing properties before and after changes.

        Args:
            shape (any): The target node entity receiving attribute updates.
            old_properties (Dict[str, Any]): A snapshot capturing the property parameters before modification.
            new_properties (Dict[str, Any]): A dictionary mapping the new configuration variables.
        """
        self.shape = shape
        self.diagram = diagram
        self.old_properties = deepcopy(old_properties)
        self.new_properties = deepcopy(new_properties)
        self._missing_properties = {
            key
            for key in new_properties
            if hasattr(shape, "properties")
            and key not in shape.properties
            and not hasattr(shape, key)
        }

    def execute(self):
        """Applies new property updates directly to the destination shape."""
        self._apply_properties(self.new_properties)

    def undo(self):
        """Re-injects initial property values to restore original shape attributes."""
        self._apply_properties(self.old_properties)
        for key in self._missing_properties:
            self.shape.properties.pop(key, None)

    def _apply_properties(self, properties):
        """
        Introspects and maps keys into internal property mappings or direct class attributes.

        Args:
            properties (Dict[str, Any]): The collection dataset containing attributes to append.
        """
        if self.diagram is not None:
            self.diagram.modified = True
        for key, value in properties.items():
            if hasattr(self.shape, "properties") and (
                key in self.shape.properties or not hasattr(self.shape, key)
            ):
                self.shape.properties[key] = deepcopy(value)
            elif hasattr(self.shape, key):
                setattr(self.shape, key, deepcopy(value))

    def get_description(self) -> str:
        """
        Builds a customized contextual name for model properties modifications.

        Returns:
            str: Text string declaring an asset customization event.
        """
        return f"Edit {self.shape.shape_type} properties"


class MultiCommand(Command):
    """Macro command container that aggregates independent commands into a single transactional block."""

    def __init__(self, commands: List[Command], description: str = "Multiple actions"):
        self.commands = commands
        self.description = description

    def execute(self):
        """Processes nested command instructions sequentially in forward order."""
        for command in self.commands:
            command.execute()

    def undo(self):
        """Reverts aggregated tasks sequentially in reverse execution order to ensure system integrity."""
        for command in reversed(self.commands):
            command.undo()

    def get_description(self) -> str:
        """Returns the descriptive text summarizing the bundled transactional execution."""
        return self.description
