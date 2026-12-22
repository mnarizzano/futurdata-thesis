"""Behavioral contracts at the consolidated architectural boundaries."""

from copy import deepcopy
from pathlib import Path
import subprocess, sys
from unittest.mock import patch

from src.main.domain import Artifact, Process, SeparationTree, TreeConnection
from src.main.controllers.tree_controller import TreeController
from src.main.exporters.document import TreeDocumentExportService
from src.main.examples.engineering_examples import synthetic_tree
from src.main.services.image_staging import image_candidates, resolve_image


def test_compatibility_imports_share_class_identity():
    from src.main.commands.history import Command, CommandHistory
    from src.main.utils.commands import (
        Command as OldCommand,
        CommandHistory as OldHistory,
    )
    from src.main.commands.connections import TreeEditSession
    from src.main.utils.tree_commands import TreeEditSession as OldSession
    from src.main.repositories.tree_snapshot import TreeSnapshotService
    from src.main.services.tree_snapshot import TreeSnapshotService as OldSnapshot
    from src.main.exporters.model import ReportImage, TreeReport
    from src.main.services.tree_report import (
        ReportImage as OldImage,
        TreeReport as OldReport,
    )
    from src.main.services.tree_document_export import (
        TreeDocumentExportService as OldExport,
    )

    assert (
        Command,
        CommandHistory,
        TreeEditSession,
        TreeSnapshotService,
        ReportImage,
        TreeReport,
        TreeDocumentExportService,
    ) == (
        OldCommand,
        OldHistory,
        OldSession,
        OldSnapshot,
        OldImage,
        OldReport,
        OldExport,
    )


def test_canonical_export_does_not_enter_legacy_builder():
    tree = synthetic_tree()
    before = deepcopy(tree.to_dict())
    with patch(
        "src.main.loader_se.disassembly_loader.build_tree_report",
        side_effect=AssertionError("legacy route"),
    ):
        report = TreeDocumentExportService().prepare(tree, mode="tree")
    assert report.guide.procedures
    assert tree.to_dict() == before


def test_domain_commands_and_numerical_services_do_not_load_tk():
    code = "import sys; import src.main.domain; import src.main.commands.connections; import src.main.services.engineering; assert 'tkinter' not in sys.modules"
    subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        cwd=Path(__file__).resolve().parents[2],
    )


def test_project_workflow_keeps_one_editor_state_and_public_dispatch():
    controller = TreeController()
    assert controller.projects.editor is controller
    with patch.object(controller.projects, "save_diagram", return_value=True) as saved:
        assert controller.save_diagram(force_path=True)
        saved.assert_called_once_with(True)
    with patch.object(
        controller.projects, "export_document_to", return_value=True
    ) as exported:
        assert controller.export_document_to(
            "x.md", "md", mode="pathway", pathway_id="route"
        )
        assert exported.call_args.args == ("x.md", "md", "pathway", "route", (), None)


def test_pathway_panel_state_is_prepared_without_mutation():
    from src.main.services.pathways import evaluate_pathway

    controller = TreeController(synthetic_tree())
    controller.pathway_evaluation = evaluate_pathway(controller.tree)
    before = deepcopy(controller.tree.to_dict())
    state = controller.pathway_panel_state()
    assert state["artifacts"]
    assert state["active_name"] == ""
    assert "No OR alternative is chosen automatically." in state["summary"]
    artifact_id = next(iter(state["artifacts"].values()))
    options, chosen = controller.pathway_options(artifact_id)
    assert len(options) > 1 and chosen == "Choose an alternative..."
    assert controller.tree.to_dict() == before


def test_image_candidate_precedence_and_missing_name_are_preserved(tmp_path):
    class Handler:
        def get_full_path(self, reference):
            return str(tmp_path / "managed" / Path(reference).name)

    handler = Handler()
    project = tmp_path / "project"
    project.mkdir()
    managed = tmp_path / "managed"
    managed.mkdir()
    reference = Path("image.png")
    (managed / reference).write_bytes(b"managed")
    assert image_candidates(reference, handler, project) == [
        project / reference,
        managed / reference,
        reference,
    ]
    assert resolve_image(str(reference), handler, project) == managed / reference
    (project / reference).write_bytes(b"project")
    assert resolve_image(str(reference), handler, project) == project / reference
    controller = TreeController()
    controller.asset_root = project
    with patch("src.main.utils.image_handler.get_image_handler", return_value=handler):
        assert controller.image_path("missing.png") == managed / "missing.png"
        assert (
            controller.image_path(str(tmp_path / "absolute-missing.png"))
            == tmp_path / "absolute-missing.png"
        )


def test_legacy_loader_remains_importable_as_standalone_package():
    root = Path(__file__).resolve().parents[2]
    code = "import sys; sys.path.insert(0, 'src/main/loader_se'); from disassembly_loader import build_guide; assert callable(build_guide)"
    subprocess.run([sys.executable, "-c", code], cwd=root, check=True)
