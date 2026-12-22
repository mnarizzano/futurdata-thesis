"""Shared undo/redo history for canonical and legacy editor commands.

Execution must succeed before history is truncated or the command is recorded.
"""

from typing import List


class Command:
    """
    Abstract base interface implementing the Command Design Pattern.
    Defines the contract for executing, undoing and describing transactions.
    """

    def execute(self):
        """Executes the specific action encapsulated by the command."""
        raise NotImplementedError()

    def undo(self):
        """Reverses the operations performed during execution."""
        raise NotImplementedError()

    def get_description(self) -> str:
        """Returns a human-readable generic label identifying the command's context."""
        return "Command"


class CommandHistory:
    """
    Manages historical command states to support Undo and Redo operations.
    Maintains a pointer index and truncates stale future paths upon new actions.
    """

    def __init__(self, max_history: int = 100):
        """
        Initializes an empty command list and bounds history to a max capacity.

        Args:
            max_history (int): The maximum allowable size of the history stack. Defaults to 100.
        """
        self.history: List[Command] = []
        self.current_index = -1
        self.max_history = max_history

    def execute(self, command: Command):
        """
        Executes a new command, invalidates future redo histories, registers
        the action and enforces bounded capacity constraints.

        Args:
            command (Command): The concrete command instance to run and track.*
        """
        command.execute()
        self.history = self.history[: self.current_index + 1]
        self.history.append(command)
        self.current_index += 1
        if len(self.history) > self.max_history:
            self.history.pop(0)
            self.current_index -= 1

    def undo(self) -> bool:
        """
        Triggers the undo logic on the active history index if available
        and updates the history index backward.

        Returns:
            bool: True if a command was successfully reverted, False if history was empty.
        """
        if not self.can_undo():
            return False
        command = self.history[self.current_index]
        command.undo()
        self.current_index -= 1
        return True

    def redo(self) -> bool:
        """
        Advances the pointer index forward and re-runs the adjacent command
        if a redo path exists.

        Returns:
            bool: True if a forward command was successfully re-executed, False otherwise.
        """
        if not self.can_redo():
            return False
        command = self.history[self.current_index + 1]
        command.execute()
        self.current_index += 1
        return True

    def can_undo(self) -> bool:
        """
        Verifies if there are valid executed transactions available to revert.

        Returns:
            bool: True if the index pointer points to a valid command index, False otherwise.
        """
        return self.current_index >= 0

    def can_redo(self) -> bool:
        """
        Checks if the index pointer sits behind the absolute historical length boundary.

        Returns:
            bool: True if there are future commands available to redo, False otherwise.
        """
        return self.current_index < len(self.history) - 1

    def clear(self):
        """Resets and flushes out all items from historical memory caches."""
        self.history.clear()
        self.current_index = -1

    def get_undo_description(self) -> str:
        """
        Fetches the action name of the last executed command that can be reverted.

        Returns:
            str: The textual description of the undoable command or an empty string.
        """
        if self.can_undo():
            return self.history[self.current_index].get_description()
        return ""

    def get_redo_description(self) -> str:
        """
        Fetches the action name of the next forward command waiting to be redone.

        Returns:
            str: The textual description of the redoable command or an empty string.
        """
        if self.can_redo():
            return self.history[self.current_index + 1].get_description()
        return ""
