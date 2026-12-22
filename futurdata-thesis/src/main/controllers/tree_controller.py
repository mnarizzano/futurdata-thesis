"""Controller for the new canonical editor; the legacy controller remains separate."""

from copy import deepcopy
from pathlib import Path

from ..commands.connections import TreeEditSession
from ..commands.nodes import (
    AddTreeNodeCommand,
    DeleteTreeSelectionCommand,
    RenameTreeNodeCommand,
    SetTreePresentationCommand,
)
from ..domain import Artifact, NodePresentation, Process, SeparationTree
from ..domain.graph import TreeQueries
from ..repositories.tree_project_repository import TreeProjectRepository
from ..services.tree_scene import automatic_layout, branch_visibility, outline_rows
from ..services.tree_validation import validate_tree
from ..utils.feedback import FeedbackType
from .project_controller import ProjectController


class TreeController:
    """Coordinate interaction, selection, commands and prepared View state. Project workflows delegate to ProjectController while this object owns the editor session."""

    def __init__(self, tree=None):
        self.session = TreeEditSession(tree or SeparationTree())
        self.view = None
        self.selected_nodes, self.selected_edges = set(), set()
        self.mode, self.connection_source, self.drag = "select", None, None
        self.file_path = None
        self.asset_root = Path.cwd()
        self.saved_data = self.tree.to_dict()
        self.snap = True
        self.active_pathway_id = None
        self.collapsed_nodes = set()
        self._visibility_tree = self.tree
        self.display_mode = "complete"
        self.pathway_evaluation = None
        self.analysis_window = None
        self.snapshots = TreeProjectRepository()
        self.projects = ProjectController(self)

    @property
    def tree(self):
        return self.session.tree

    def set_view(self, view):
        self.view = view
        canvas = view.canvas
        canvas.bind("<ButtonPress-1>", self.press)
        canvas.bind("<B1-Motion>", self.motion)
        canvas.bind("<ButtonRelease-1>", self.release)
        canvas.bind("<Motion>", self.pointer_motion)
        canvas.bind("<Double-Button-1>", self.double_click)
        self.refresh()

    def status(self, text, kind=FeedbackType.INFO):
        self.view.set_status(text, kind)

    def refresh(self):
        self.session.modified = self.tree.to_dict() != self.saved_data
        existing = {node.id for node in (*self.tree.artifacts, *self.tree.processes)}
        if self._visibility_tree is not self.tree:
            self.collapsed_nodes.clear()
            self._visibility_tree = self.tree
        self.collapsed_nodes.intersection_update(existing)
        visibility = branch_visibility(self.tree, self.collapsed_nodes)
        self.collapsed_nodes.intersection_update(
            key for key, count in visibility.child_counts.items() if count
        )
        self.selected_nodes.intersection_update(visibility.visible_ids)
        self.selected_edges.intersection_update(
            edge.id
            for edge in self.tree.connections
            if edge.source in visibility.visible_ids
            and edge.target in visibility.visible_ids
        )
        self.view.canvas.collapsed_nodes = set(self.collapsed_nodes)
        from ..services.pathways import evaluate_pathway

        if self.active_pathway() is None:
            self.active_pathway_id = None
        self.pathway_evaluation = evaluate_pathway(self.tree, self.active_pathway())
        included = (
            self.pathway_evaluation.node_ids
            if self.display_mode == "selected"
            else None
        )
        self.view.canvas.included_nodes = included
        self.view.canvas.included_edges = (
            frozenset(self.pathway_evaluation.connection_ids)
            if included is not None
            else None
        )
        self.view.canvas.asset_root = self.asset_root
        self.view.canvas.redraw(self.tree, self.selected_nodes, self.selected_edges)
        self.view.navigator.show_rows(
            outline_rows(self.tree, groups=True, included=included),
            collapsed=self.collapsed_nodes,
        )
        self.view.navigator.select_shapes(self.selected_nodes)
        node = (
            self.tree.node(next(iter(self.selected_nodes)))
            if len(self.selected_nodes) == 1
            else None
        )
        self.view.show_selection(node, self.selected_edges)
        self.view.update_ui_state()
        self.view.pathways_panel.refresh()
        if self.analysis_window is not None and self.analysis_window.winfo_exists():
            self.analysis_window.refresh()

    def execute(self, command, message):
        previous_invalidations = {
            path.id: dict(path.invalidations) for path in self.tree.pathways
        }
        try:
            self.session.history.execute(command)
        except ValueError as error:
            self.status(str(error), FeedbackType.ERROR)
            return False
        self.refresh()
        invalidated = [
            value
            for path in self.tree.pathways
            for key, value in path.invalidations.items()
            if previous_invalidations.get(path.id, {}).get(key) != value
        ]
        self.status(
            message + (" " + invalidated[0] if invalidated else ""),
            FeedbackType.WARNING if invalidated else FeedbackType.SUCCESS,
        )
        return True

    def add_node(self, kind):
        if kind not in ("artifact", "process"):
            raise ValueError("Choose Artifact or Process")
        self.cancel_interaction()
        node = (
            Artifact(name="Artifact") if kind == "artifact" else Process(name="Process")
        )
        cx, cy = self.view.canvas.viewport_center()
        boxes = [
            value[0]
            for value in self.view.canvas.measure(
                self.tree, visible_only=False
            ).values()
        ]
        # Search deterministic rings around the visible viewport center.
        position = None
        for ring in range(50):
            offsets = (
                [(0, 0)]
                if ring == 0
                else [
                    (dx, dy)
                    for dx in range(-ring, ring + 1)
                    for dy in range(-ring, ring + 1)
                    if abs(dx) == ring or abs(dy) == ring
                ]
            )
            for dx, dy in offsets:
                x, y = cx + dx * 260, cy + dy * 260
                if all(
                    abs(x - box.x) >= (230 + box.width) / 2 + 20
                    or abs(y - box.y) >= (230 + box.height) / 2 + 20
                    for box in boxes
                ):
                    position = NodePresentation(x=x, y=y)
                    break
            if position is not None:
                break
        position = position or NodePresentation(x=cx + 13000, y=cy)
        self.selected_nodes, self.selected_edges = {node.id}, set()
        if self.execute(
            AddTreeNodeCommand(self.session, node, position),
            "Artifact added." if kind == "artifact" else "Process added.",
        ):
            self.view.canvas.center_at(position.x, position.y)
        return node

    def set_mode(self, mode):
        self.cancel_interaction()
        self.mode = mode
        self.view.canvas.configure(
            cursor="crosshair"
            if mode == "connect"
            else "fleur"
            if mode == "pan"
            else ""
        )
        self.status(
            "Select source, then destination."
            if mode == "connect"
            else "Drag to pan."
            if mode == "pan"
            else "Ready"
        )

    def cancel_interaction(self):
        self.mode, self.connection_source, self.drag = "select", None, None
        if self.view:
            self.view.canvas.preview_positions.clear()
            self.view.canvas.delete("preview")
            self.view.canvas.configure(cursor="")

    def on_escape(self, event=None):
        self.cancel_interaction()
        self.refresh()
        self.status("Ready")

    def press(self, event):
        canvas = self.view.canvas
        canvas.focus_set()
        if self.mode == "pan":
            canvas.scan_mark(event.x, event.y)
            return
        hit = canvas.hit(event.x, event.y)
        if hit and hit[0] == "collapse":
            self.toggle_branch(hit[1])
            return
        if self.mode == "connect":
            if hit is None or hit[0] != "node":
                return
            node_id = hit[1]
            if self.connection_source is None:
                self.connection_source = node_id
                self.selected_nodes, self.selected_edges = {node_id}, set()
                self.refresh()
                self.status("Select destination node.")
                return
            source = self.connection_source
            result = self.session.connect(source, node_id)
            self.cancel_interaction()
            self.refresh()
            if result.valid:
                descriptor = TreeQueries(self.tree).branching(source)
                message = f"{descriptor.relationship} " + (
                    "alternative added."
                    if descriptor.relationship == "OR"
                    else "output added."
                )
                self.status(
                    message if descriptor.show_marker else "Connection created.",
                    FeedbackType.SUCCESS,
                )
            else:
                self.status(
                    "Connection rejected: " + result.issues[0].message,
                    FeedbackType.ERROR,
                )
            return
        extend = bool(event.state & 0x0001 or event.state & 0x0004)
        if hit is None:
            self.selected_nodes.clear()
            self.selected_edges.clear()
        elif hit[0] == "connection":
            if not extend:
                self.selected_nodes.clear()
                self.selected_edges.clear()
            if hit[1] in self.selected_edges and extend:
                self.selected_edges.remove(hit[1])
            else:
                self.selected_edges.add(hit[1])
        else:
            key = hit[1]
            if not extend and key not in self.selected_nodes:
                self.selected_nodes.clear()
                self.selected_edges.clear()
            if extend and key in self.selected_nodes and hit[0] != "resize":
                self.selected_nodes.remove(key)
            else:
                self.selected_nodes.add(key)
            if key in self.selected_nodes:
                originals = {}
                for node_id in self.selected_nodes:
                    value = deepcopy(
                        self.tree.presentation.nodes.get(node_id, NodePresentation())
                    )
                    box = canvas.boxes[node_id]
                    value.x, value.y = box.x, box.y
                    originals[node_id] = value
                self.drag = (
                    hit[0],
                    key,
                    canvas.model_point(event.x, event.y),
                    originals,
                )
        self.refresh()

    def motion(self, event):
        canvas = self.view.canvas
        if self.mode == "pan":
            canvas.scan_dragto(event.x, event.y, gain=1)
            return
        if not self.drag:
            return
        kind, key, start, originals = self.drag
        point = canvas.model_point(event.x, event.y)
        changes = {}
        for node_id, original in originals.items():
            value = deepcopy(original)
            if kind == "resize":
                if node_id != key:
                    continue
                value.width = max(130, abs(point[0] - value.x) * 2)
                value.height = max(70, abs(point[1] - value.y) * 2)
            else:
                value.x += point[0] - start[0]
                value.y += point[1] - start[1]
                if self.snap:
                    value.x, value.y = (
                        round(value.x / 10) * 10,
                        round(value.y / 10) * 10,
                    )
            changes[node_id] = value
        canvas.preview_positions = changes
        canvas.redraw()

    def release(self, event):
        if not self.drag:
            return
        self.drag = None
        changes = deepcopy(self.view.canvas.preview_positions)
        self.view.canvas.preview_positions.clear()
        changes = {
            key: value
            for key, value in changes.items()
            if value != self.tree.presentation.nodes.get(key)
        }
        if changes:
            self.execute(
                SetTreePresentationCommand(self.session, changes),
                "Node position/size updated.",
            )
        else:
            self.refresh()

    def pointer_motion(self, event):
        if self.mode == "connect" and self.connection_source:
            self.view.canvas.preview_connection(
                self.connection_source, self.view.canvas.model_point(event.x, event.y)
            )

    def delete_selected(self):
        if not self.selected_nodes and not self.selected_edges:
            return
        self.cancel_interaction()
        command = DeleteTreeSelectionCommand(
            self.session, self.selected_nodes, self.selected_edges
        )
        self.execute(command, "Selection deleted.")

    def rename_node(self, node_id, name):
        if name.strip() == self.tree.node(node_id).name:
            return
        self.execute(
            RenameTreeNodeCommand(self.session, node_id, name), "Name updated."
        )

    def undo(self):
        self.cancel_interaction()
        try:
            changed = self.session.history.undo()
        except ValueError as error:
            self.status(str(error), FeedbackType.ERROR)
            return
        self.refresh()
        self.status("Undo." if changed else "Nothing to undo.")

    def redo(self):
        self.cancel_interaction()
        try:
            changed = self.session.history.redo()
        except ValueError as error:
            self.status(str(error), FeedbackType.ERROR)
            return
        self.refresh()
        self.status("Redo." if changed else "Nothing to redo.")

    def select_all(self):
        self.selected_nodes = set(
            branch_visibility(self.tree, self.collapsed_nodes).visible_ids
        )
        self.selected_edges.clear()
        self.refresh()

    def navigate_to_shape(self, node_id):
        if self.tree.node(node_id) is None:
            return
        self.collapsed_nodes.difference_update(
            TreeQueries(self.tree).ancestors(node_id)
        )
        self.selected_nodes, self.selected_edges = {node_id}, set()
        self.refresh()
        box = self.view.canvas.boxes[node_id]
        self.view.canvas.center_at(box.x, box.y)

    def layout(self, orientation="vertical"):
        self.cancel_interaction()
        boxes = {
            key: value[0]
            for key, value in self.view.canvas.measure(
                self.tree, visible_only=False
            ).items()
        }
        changes = automatic_layout(self.tree, boxes, orientation=orientation)
        if changes:
            self.execute(
                SetTreePresentationCommand(
                    self.session, changes, "Automatic tree layout"
                ),
                "Tree layout updated.",
            )
            self.view.canvas.fit()

    def set_branch_collapsed(self, node_id, collapsed):
        if self.tree.node(node_id) is None:
            return
        self.cancel_interaction()
        if collapsed:
            self.collapsed_nodes.add(node_id)
        else:
            self.collapsed_nodes.discard(node_id)
        self.refresh()
        self.status("Branch collapsed." if collapsed else "Branch expanded.")

    def toggle_branch(self, node_id):
        self.set_branch_collapsed(node_id, node_id not in self.collapsed_nodes)

    def collapse_selected(self):
        self.cancel_interaction()
        self.collapsed_nodes.update(self.selected_nodes)
        self.refresh()
        self.status("Selected branches collapsed. Use + to expand.")

    def expand_selected(self):
        self.cancel_interaction()
        self.collapsed_nodes.difference_update(self.selected_nodes)
        self.refresh()
        self.status("Selected branches expanded.")

    def collapse_all(self):
        self.cancel_interaction()
        self.collapsed_nodes = {edge.source for edge in self.tree.connections}
        self.refresh()
        self.view.canvas.fit()
        self.status("All branches collapsed. Use + to expand one level.")

    def expand_all(self):
        self.cancel_interaction()
        self.collapsed_nodes.clear()
        self.refresh()
        self.view.canvas.fit()
        self.status("All branches expanded.")

    def fit_branch(self):
        if self.selected_nodes:
            queries = TreeQueries(self.tree)
            branch = set(self.selected_nodes)
            for key in self.selected_nodes:
                branch.update(queries.descendants(key))
            self.view.canvas.fit(branch)
        else:
            self.view.canvas.fit()

    def toggle_snap(self):
        self.snap = not self.snap
        self.view.snap_button.configure(text="Snap: ON" if self.snap else "Snap: OFF")

    def validate(self):
        result = validate_tree(self.tree, completed=True)
        self.status(
            "Complete separation tree." if result.valid else result.issues[0].message,
            FeedbackType.SUCCESS if result.valid else FeedbackType.ERROR,
        )

    def check_unsaved_changes(self):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.check_unsaved_changes()

    def new_diagram(self):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.new_diagram()

    def clear_canvas(self):
        self.selected_nodes = {
            node.id for node in (*self.tree.artifacts, *self.tree.processes)
        }
        self.selected_edges.clear()
        self.delete_selected()

    def save_diagram(self, force_path=False):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.save_diagram(force_path)

    def save_diagram_as(self):
        return self.save_diagram(force_path=True)

    def import_diagram(self):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.import_diagram()

    def export_project_zip(self):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.export_project_zip()

    def unsupported_export(self):
        self.status(
            "Use File > Export Document to choose complete-tree, pathway or comparison documentation.",
            FeedbackType.ERROR,
        )

    @property
    def catalog(self):
        if getattr(self, "_catalog", None) is None:
            from ..repositories.json_repository import get_repository
            from .tree_catalog import TreeCatalogController

            self._catalog = TreeCatalogController(get_repository())
        self._catalog.project_supplier = lambda: self.tree
        return self._catalog

    def create_catalog(self, kind, name, **values):
        return self.catalog.create(kind, name, **values)

    def apply_node_properties(self, node_id, candidate):
        from ..commands.properties import EditTreeNodeCommand

        if candidate == self.tree.node(node_id):
            return True
        return self.execute(
            EditTreeNodeCommand(self.session, node_id, candidate), "Properties updated."
        )

    def image_path(self, reference):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.image_path(reference)

    def prepare_image(self, source):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.prepare_image(source)

    def double_click(self, event):
        if self.mode == "connect":
            self.press(event)
            return
        self.press(event)
        self.drag = None
        self.view.focus_name()

    def active_pathway(self):
        return next(
            (path for path in self.tree.pathways if path.id == self.active_pathway_id),
            None,
        )

    def activate_pathway(self, pathway_id):
        if pathway_id is not None and not any(
            path.id == pathway_id for path in self.tree.pathways
        ):
            self.status("Choose an existing named pathway.", FeedbackType.ERROR)
            return
        self.active_pathway_id = pathway_id
        self.refresh()

    def set_display_mode(self, mode):
        if mode not in ("complete", "selected"):
            raise ValueError("Unknown display mode")
        self.display_mode = mode
        self.refresh()

    def _set_pathways(self, configurations, message, active_id=None):
        from ..commands.pathways import SetPathwaysCommand

        if self.execute(
            SetPathwaysCommand(self.session, configurations, message), message
        ):
            self.active_pathway_id = active_id
            self.refresh()
            return True
        return False

    def create_pathway(self, name):
        from ..domain import PathwaySelection

        pathway = PathwaySelection(name=name.strip())
        return self._set_pathways(
            [*self.tree.pathways, pathway], "Pathway created.", pathway.id
        )

    def rename_pathway(self, name):
        active = self.active_pathway()
        if active is None:
            return False
        configurations = deepcopy(self.tree.pathways)
        next(
            path for path in configurations if path.id == active.id
        ).name = name.strip()
        return self._set_pathways(configurations, "Pathway renamed.", active.id)

    def duplicate_pathway(self, name):
        from ..domain.values import new_id

        active = self.active_pathway()
        if active is None:
            return False
        copied = deepcopy(active)
        copied.id, copied.name = new_id(), name.strip()
        return self._set_pathways(
            [*self.tree.pathways, copied], "Pathway duplicated.", copied.id
        )

    def delete_pathway(self):
        active = self.active_pathway()
        if active is None:
            return False
        return self._set_pathways(
            [path for path in self.tree.pathways if path.id != active.id],
            "Pathway deleted.",
        )

    def clear_pathway(self):
        active = self.active_pathway()
        if active is None:
            return False
        configurations = deepcopy(self.tree.pathways)
        target = next(path for path in configurations if path.id == active.id)
        target.choices.clear()
        target.invalidations.clear()
        return self._set_pathways(configurations, "Pathway choices cleared.", active.id)

    def choose_pathway_process(self, artifact_id, process_id):
        active = self.active_pathway()
        if active is None:
            self.status("Create or select a named pathway first.", FeedbackType.ERROR)
            return False
        try:
            alternatives = TreeQueries(self.tree).alternative_processes(artifact_id)
        except ValueError as error:
            self.status(str(error), FeedbackType.ERROR)
            return False
        if not any(process.id == process_id for process in alternatives):
            self.status(
                "Choose a Process connected to this Artifact.", FeedbackType.ERROR
            )
            return False
        configurations = deepcopy(self.tree.pathways)
        target = next(path for path in configurations if path.id == active.id)
        target.choices[artifact_id] = process_id
        target.invalidations.pop(artifact_id, None)
        return self._set_pathways(configurations, "Pathway choice updated.", active.id)

    def show_analysis(self):
        from ..views.analysis_window import AnalysisWindow

        if self.analysis_window is None or not self.analysis_window.winfo_exists():
            self.analysis_window = AnalysisWindow(self.view.root, self)
        else:
            self.analysis_window.refresh()
            self.analysis_window.lift()

    def export_document(self):
        from ..views.tree_export_dialog import TreeExportDialog

        TreeExportDialog(self.view.root, self)

    def export_document_to(
        self,
        path,
        format_id,
        mode="tree",
        pathway_id=None,
        pathway_ids=(),
        options=None,
    ):
        """Delegate this project workflow while preserving the editor API."""
        return self.projects.export_document_to(
            path, format_id, mode, pathway_id, pathway_ids, options
        )

    def project_analysis(self):
        from ..services.engineering.pathway import analyze_project

        return analyze_project(self.tree, self.active_pathway())

    def compare_analysis(self, pathways):
        from ..services.engineering import compare_pathways

        return compare_pathways(self.tree, pathways)

    def pathway_panel_state(self, previous=None, previous_selection=None):
        """Prepare branch choices and readable selection state for PathwayPanel.

        Preserve the current Artifact unless a new canvas selection explicitly
        requests another branch. This avoids refreshes resetting a user's choice.
        """
        tree = self.tree
        active = self.active_pathway()
        result = self.pathway_evaluation
        queries = TreeQueries(tree)
        artifacts = {}
        for node in tree.artifacts:
            if len(queries.alternative_processes(node.id)) > 1:
                producer = queries.producing_process(node.id)
                name = node.name + (f" / after {producer.name}" if producer else "")
                while name in artifacts:
                    name += " / another occurrence"
                artifacts[name] = node.id
        selected = (
            next(iter(self.selected_nodes), None)
            if len(self.selected_nodes) == 1
            else None
        )
        if selected is not None and isinstance(tree.node(selected), Process):
            parent = queries.input_artifact(selected)
            selected = parent.id if parent else None
        current_selection = frozenset(self.selected_nodes)
        if current_selection != previous_selection and selected in artifacts.values():
            target = selected
        elif previous in artifacts.values():
            target = previous
        elif selected in artifacts.values():
            target = selected
        elif result and result.unresolved_ids:
            target = result.unresolved_ids[0]
        else:
            target = next(iter(artifacts.values()), None)
        summary = "Create or select a named pathway.\nNo OR alternative is chosen automatically."
        if active is not None:
            names = {node.id: node.name for node in (*tree.artifacts, *tree.processes)}
            terminal_names = (
                ", ".join(names[key] for key in result.terminal_ids) or "None yet"
            )
            unresolved = (
                ", ".join(names[key] for key in result.unresolved_ids) or "None"
            )
            summary = (
                f"{active.name}\n{'Complete' if result.complete else 'Incomplete'}\n"
                f"Start: {names.get(result.root_id, 'Unresolved root')}\n"
                f"Processes: {len(result.process_ids)}\nArtifacts: {len(result.artifact_ids)}\n"
                f"Terminal: {terminal_names}\nUnresolved choices: {unresolved}"
            )
            if result.issues:
                summary += "\nReview: " + result.issues[0]
        return {
            "names": {path.name: path.id for path in tree.pathways},
            "active_name": active.name if active else "",
            "mode": "Selected pathway"
            if self.display_mode == "selected"
            else "Complete tree",
            "artifacts": artifacts,
            "target_name": next(
                (name for name, key in artifacts.items() if key == target), ""
            ),
            "selection": current_selection,
            "summary": summary,
        }

    def pathway_options(self, artifact_id):
        """Return named alternatives and the active choice without mutating state."""
        alternatives = {}
        if artifact_id is not None:
            for process in TreeQueries(self.tree).alternative_processes(artifact_id):
                name = (process.code + " - " if process.code else "") + process.name
                while name in alternatives:
                    name += " / another occurrence"
                alternatives[name] = process.id
        active = self.active_pathway()
        chosen = active.choices.get(artifact_id) if active and artifact_id else None
        return alternatives, next(
            (name for name, value in alternatives.items() if value == chosen),
            "Choose an alternative...",
        )
