"""Project-file, asset and document workflows coordinated for the editor.

The editor remains the single owner of session/selection/saved-state fields.
This collaborator changes those fields only after the same validation and I/O
boundaries used by the public TreeController methods have succeeded.
"""

import logging
from pathlib import Path

from ..commands.connections import TreeEditSession
from ..domain import SeparationTree
from ..services.image_staging import image_candidates
from ..utils.feedback import FeedbackType

logger = logging.getLogger(__name__)


class ProjectController:
    """Coordinate persistence/export without duplicating editor or domain state."""

    def __init__(self, editor):
        self.editor = editor

    def check_unsaved_changes(self):
        editor = self.editor
        if not editor.session.modified:
            return True
        answer = editor.view.ask_save_changes()
        if answer == "save":
            return editor.save_diagram()
        return answer == "discard"

    def new_diagram(self):
        editor = self.editor
        if not editor.check_unsaved_changes():
            return
        editor.cancel_interaction()
        editor.session = TreeEditSession(SeparationTree())
        editor.active_pathway_id = None
        editor.display_mode = "complete"
        editor.file_path = None
        editor.asset_root = Path.cwd()
        editor.saved_data = editor.tree.to_dict()
        editor.selected_nodes.clear()
        editor.selected_edges.clear()
        editor.refresh()
        editor.status("New separation tree.")

    def save_diagram(self, force_path=False):
        editor = self.editor
        path = None if force_path else editor.file_path
        if not path:
            path = editor.view.ask_file_path(
                save=True,
                file_types=[
                    ("Project ZIP", "*.zip"),
                    ("Separation tree JSON", "*.json"),
                ],
            )
        if not path:
            return False
        try:
            editor.snapshots.catalog_provider = editor.catalog
            editor.snapshots.save(editor.tree, path, asset_root=editor.asset_root)
        except (OSError, ValueError, TypeError) as error:
            logger.debug("Project save failed", exc_info=True)
            editor.status("Save failed: " + str(error), FeedbackType.ERROR)
            return False
        editor.file_path = str(path)
        editor.saved_data = editor.tree.to_dict()
        editor.refresh()
        warnings = editor.snapshots.last_warnings
        editor.status(
            "Project saved." + (" " + warnings[0] if warnings else ""),
            FeedbackType.WARNING if warnings else FeedbackType.SUCCESS,
        )
        return True

    def import_diagram(self):
        editor = self.editor
        if not editor.check_unsaved_changes():
            return
        path = editor.view.ask_file_path(
            save=False, file_types=[("ARIADNE projects", "*.json *.zip")]
        )
        if not path:
            return
        try:
            import hashlib

            original_hash = hashlib.sha256(Path(path).read_bytes()).digest()
            loaded = editor.snapshots.load(path)
            if loaded.requires_review:
                if not editor.view.review_migration(loaded.migration):
                    editor.status(
                        "Migration requires review; the original and current project are unchanged.",
                        FeedbackType.WARNING,
                    )
                    return
                if hashlib.sha256(Path(path).read_bytes()).digest() != original_hash:
                    raise ValueError("Source changed during review; review it again")
                loaded = editor.snapshots.load(path, approve_or=True)
                if loaded.requires_review:
                    editor.status(
                        "Migration blocked: " + loaded.migration.issues[0].message,
                        FeedbackType.ERROR,
                    )
                    return
        except (OSError, ValueError, TypeError) as error:
            logger.debug("Project import rejected", exc_info=True)
            editor.status(
                "Import rejected: "
                + str(error)
                + ". Original projects remain unchanged.",
                FeedbackType.ERROR,
            )
            return
        editor.cancel_interaction()
        editor.session = TreeEditSession(loaded.tree)
        editor.active_pathway_id = None
        editor.display_mode = "complete"
        editor.asset_root = loaded.asset_root
        editor.file_path = None if loaded.migration else str(path)
        editor.saved_data = None if loaded.migration else loaded.tree.to_dict()
        editor.selected_nodes.clear()
        editor.selected_edges.clear()
        editor.refresh()
        editor.view.canvas.fit()
        message = (
            "Migrated copy imported; save to a new project."
            if loaded.migration
            else "Project imported."
        )
        if loaded.warnings:
            message += " " + loaded.warnings[0]
        editor.status(
            message, FeedbackType.WARNING if loaded.warnings else FeedbackType.SUCCESS
        )

    def export_project_zip(self):
        editor = self.editor
        path = editor.view.ask_file_path(
            save=True, file_types=[("Project ZIP", "*.zip")]
        )
        if not path:
            return False
        try:
            editor.snapshots.catalog_provider = editor.catalog
            editor.snapshots.save(editor.tree, path, asset_root=editor.asset_root)
        except (OSError, ValueError, TypeError) as error:
            editor.status("Project export failed: " + str(error), FeedbackType.ERROR)
            return False
        editor.status("Editable project ZIP exported.", FeedbackType.SUCCESS)
        return True

    def image_path(self, reference):
        editor = self.editor
        from ..utils.image_handler import get_image_handler

        path = Path(reference)
        if path.is_absolute():
            return path
        candidates = image_candidates(path, get_image_handler(), editor.asset_root)
        # Editors preserve the managed path even when a file is missing, so its
        # name remains visible and can be repaired through Properties.
        return candidates[0] if candidates[0].is_file() else candidates[1]

    def prepare_image(self, source):
        from ..utils.image_handler import get_image_handler

        path = get_image_handler().upload_image(source, entity_type="component")
        if not path:
            raise ValueError("The image could not be attached")
        return path

    def export_document_to(
        self,
        path,
        format_id,
        mode="tree",
        pathway_id=None,
        pathway_ids=(),
        options=None,
    ):
        editor = self.editor
        from ..exporters.document import TreeDocumentExportService

        try:
            TreeDocumentExportService().export(
                editor.tree,
                path,
                format_id,
                mode=mode,
                pathway_id=pathway_id,
                pathway_ids=pathway_ids,
                asset_root=editor.asset_root,
                options=options,
            )
        except (ValueError, OSError, TypeError, ImportError) as error:
            logger.debug("Document export failed", exc_info=True)
            editor.status("Export failed: " + str(error), FeedbackType.ERROR)
            return False
        editor.status(
            "Documentation exported from the current diagram.", FeedbackType.SUCCESS
        )
        return True
