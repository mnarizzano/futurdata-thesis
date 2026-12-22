"""Phase 7 traversal, configuration integrity and graph-independent visualization."""
from copy import deepcopy
from unittest.mock import patch

import pytest

from src.main.domain import (
    Artifact, Process, SeparationTree, TreeConnection, PathwaySelection, NodePresentation,
)
from src.main.examples.cable import cable_tree
from src.main.services.pathways import evaluate_pathway
from src.main.repositories.tree_project_repository import TreeProjectRepository
from src.main.services.tree_scene import outline_rows
from src.main.utils.tree_commands import TreeEditSession
from src.main.utils.tree_editor_commands import DeleteTreeSelectionCommand
from src.main.utils.pathway_commands import SetPathwaysCommand
from src.tests.test_tree_editor import editor, tk_root, install_tree


@pytest.mark.parametrize("process", ["P0", "P1", "P2", "P3"])
def test_one_root_alternative_and_every_and_output_are_selected(process):
    tree = cable_tree()
    before = tree.to_dict()
    route = PathwaySelection(name="Choice", choices={"a-cable": process})
    result = evaluate_pathway(tree, route)
    assert result.process_ids == (process,)
    assert all(other not in result.node_ids for other in ("P0", "P1", "P2", "P3") if other != process)
    expected = {"P3-mixed"} if process == "P3" else {process+"-sheath", process+"-conductors"}
    assert expected <= set(result.artifact_ids)
    assert tree.to_dict() == before
    assert result.complete == (process != "P0")


def test_no_alternative_is_silently_chosen():
    tree = cable_tree()
    result = evaluate_pathway(tree, PathwaySelection(name="Unresolved"))
    assert not result.complete and result.unresolved_ids == ("a-cable",)
    assert result.process_ids == ()


@pytest.mark.parametrize("nested,outputs", [
    ("p-illustrative-inner", {"a-illustrative-fraction", "a-illustrative-residue"}),
    ("p-illustrative-alternative", {"a-illustrative-alternative-output"}),
])
def test_nested_choices_follow_independently_and_include_all_outputs(nested, outputs):
    tree = cable_tree()
    route = PathwaySelection(name="Nested", choices={"a-cable": "P0", "P0-conductors": nested})
    result = evaluate_pathway(tree, route)
    assert result.complete and set(result.process_ids) == {"P0", nested}
    assert outputs <= set(result.artifact_ids)
    assert "P0-sheath" in result.terminal_ids
    assert "P0-conductors" not in result.terminal_ids


def test_invalid_or_and_choice_cannot_be_treated_as_complete():
    tree = cable_tree()
    route = PathwaySelection(name="Bad", choices={"a-cable": "P2", "P2": "P2-sheath"})
    result = evaluate_pathway(tree, route)
    assert not result.complete and result.issues


def test_valid_preferences_in_an_inactive_branch_do_not_select_that_branch():
    tree = cable_tree()
    route = PathwaySelection(name="Motorized", choices={
        "a-cable": "P2", "P0-conductors": "p-illustrative-inner",
    })
    result = evaluate_pathway(tree, route)
    assert result.complete and result.process_ids == ("P2",)


def test_sole_process_is_followed_automatically_at_depth_without_choice_explosion():
    depth = 1800
    tree = SeparationTree(
        artifacts=[Artifact(id=f"a{i}", name=f"Artifact {i}") for i in range(depth+1)],
        processes=[Process(id=f"p{i}", name=f"Process {i}") for i in range(depth)],
        connections=[edge for i in range(depth) for edge in (
            TreeConnection(f"a{i}", f"p{i}"), TreeConnection(f"p{i}", f"a{i+1}"))],
    )
    result = evaluate_pathway(tree, PathwaySelection(name="Sole route"))
    assert result.complete
    assert len(result.process_ids) == depth
    assert result.terminal_ids == (f"a{depth}",)


def test_incomplete_or_disconnected_tree_is_not_an_executable_complete_route():
    tree = SeparationTree(artifacts=[Artifact(id="a", name="A")], processes=[Process(id="p", name="P")],
                          connections=[TreeConnection("a", "p")])
    result = evaluate_pathway(tree)
    assert not result.complete and result.issues
    tree.artifacts.append(Artifact(id="second-root"))
    assert evaluate_pathway(tree).root_id is None


def test_named_pathway_commands_preserve_graph_and_undo_configs():
    tree = cable_tree()
    session = TreeEditSession(tree)
    before_graph = deepcopy((tree.artifacts, tree.processes, tree.connections, tree.presentation))
    configurations = [*tree.pathways, PathwaySelection(name="Custom", choices={"a-cable": "P2"})]
    session.history.execute(SetPathwaysCommand(session, configurations))
    assert (tree.artifacts, tree.processes, tree.connections, tree.presentation) == before_graph
    session.history.undo()
    assert len(tree.pathways) == 4
    session.history.redo()
    assert len(tree.pathways) == 5


def test_duplicate_named_configuration_is_rejected_without_history_entry():
    tree = cable_tree()
    session = TreeEditSession(tree)
    configs = deepcopy(tree.pathways)
    configs.append(PathwaySelection(name=configs[0].name))
    with pytest.raises(ValueError):
        session.history.execute(SetPathwaysCommand(session, configs))
    assert not session.history.history and not session.modified


def test_process_deletion_invalidates_affected_route_and_undo_restores_it():
    tree = cable_tree()
    session = TreeEditSession(tree)
    before = tree.to_dict()
    session.history.execute(DeleteTreeSelectionCommand(session, ["P2"]))
    route = next(path for path in tree.pathways if path.id == "route-motorized")
    assert "a-cable" not in route.choices
    assert route.invalidations and not evaluate_pathway(tree, route).complete
    session.history.undo()
    assert tree.to_dict() == before


def test_connection_deletion_invalidates_choice_and_undo_restores_config():
    tree = cable_tree()
    session = TreeEditSession(tree)
    before = tree.to_dict()
    session.disconnect("input-P1")
    route = next(path for path in tree.pathways if path.id == "route-semi")
    assert not route.choices and route.invalidations
    session.history.undo()
    assert tree.to_dict() == before


@pytest.mark.parametrize("suffix", [".json", ".zip"])
def test_named_configs_and_invalidations_roundtrip(tmp_path, suffix):
    tree = cable_tree()
    tree.pathways[0].choices["P0-conductors"] = "p-illustrative-inner"
    tree.pathways[1].invalidations["old"] = "An earlier choice needs review"
    repository = TreeProjectRepository(tmp_path/"assets")
    path = tmp_path/("pathways"+suffix)
    repository.save(tree, path)
    result = repository.load(path)
    assert result.tree.pathways == tree.pathways
    assert result.warnings
    assert evaluate_pathway(result.tree, result.tree.pathways[0]).complete


def test_imported_broken_choices_are_reported_not_silently_executed(tmp_path):
    tree = cable_tree()
    tree.pathways[0].choices["a-cable"] = "missing"
    repository = TreeProjectRepository(tmp_path/"cache")
    path = tmp_path/"broken.json"
    repository.save(tree, path)
    result = repository.load(path)
    assert result.warnings
    assert not evaluate_pathway(result.tree, result.tree.pathways[0]).complete


def test_presentation_groups_have_no_domain_occurrences():
    tree = cable_tree()
    before = tree.to_dict()
    rows = outline_rows(tree, groups=True, included={"a-cable", "P2"})
    groups = [row for row in rows if row.shape_id is None]
    assert len(groups) == 6
    assert any("OR" in row.label for row in groups)
    assert any("AND" in row.label for row in groups)
    assert {row.shape_id for row in rows if row.shape_id is not None} == {
        node.id for node in (*tree.artifacts, *tree.processes)}
    assert tree.to_dict() == before


def test_active_path_switch_and_display_toggle_are_view_state_only(editor):
    root, controller, view = install_tree(editor, cable_tree())
    before = controller.tree.to_dict()
    dirty = controller.session.modified
    controller.activate_pathway("route-motorized")
    controller.set_display_mode("selected")
    assert controller.pathway_evaluation.complete
    assert view.canvas.included_nodes == {"a-cable", "P2", "P2-sheath", "P2-conductors"}
    assert len(view.canvas.node_items) == 17 and len(view.canvas.edge_items) == 16
    excluded_body = view.canvas.node_items["P1"][0]
    assert view.canvas.itemcget(excluded_body, "fill") == "#edf0f3"
    item = view.navigator.shape_items["P1"][0]
    assert view.navigator.tree.item(item, "tags") == ("excluded",)
    controller.activate_pathway("route-shredding")
    assert controller.pathway_evaluation.terminal_ids == ("P3-mixed",)
    controller.set_display_mode("complete")
    assert view.canvas.included_nodes is None
    assert controller.tree.to_dict() == before
    assert controller.session.modified == dirty


def test_named_management_choices_and_clear_are_undoable_in_editor(editor):
    root, controller, view = install_tree(editor, cable_tree())
    assert controller.create_pathway("Custom route")
    new_id = controller.active_pathway_id
    assert controller.choose_pathway_process("a-cable", "P0")
    assert not controller.pathway_evaluation.complete
    assert controller.choose_pathway_process("P0-conductors", "p-illustrative-inner")
    assert controller.pathway_evaluation.complete
    assert controller.rename_pathway("Manual custom")
    assert controller.duplicate_pathway("Manual duplicate")
    duplicate = controller.active_pathway_id
    assert duplicate != new_id and controller.active_pathway().choices["a-cable"] == "P0"
    assert controller.clear_pathway()
    assert not controller.active_pathway().choices
    controller.undo()
    controller.activate_pathway(duplicate)
    assert controller.active_pathway().choices["a-cable"] == "P0"
    assert controller.delete_pathway()
    assert not any(path.id == duplicate for path in controller.tree.pathways)
    controller.undo()
    assert any(path.id == duplicate for path in controller.tree.pathways)


def test_ui_cannot_exclude_an_and_output_or_choose_unconnected_process(editor):
    _, controller, view = install_tree(editor, cable_tree())
    controller.activate_pathway("route-motorized")
    before = controller.tree.to_dict()
    count = len(controller.session.history.history)
    assert not controller.choose_pathway_process("P2", "P2-sheath")
    assert not controller.choose_pathway_process("P2-sheath", "P1")
    assert controller.tree.to_dict() == before
    assert len(controller.session.history.history) == count


def test_pathway_sidebar_uses_names_and_updates_nested_unresolved_choices(editor):
    root, controller, view = install_tree(editor, cable_tree())
    controller.activate_pathway("route-manual")
    panel = view.pathways_panel
    assert "Incomplete" in panel.summary.cget("text")
    assert "Insulated copper conductors" in panel.summary.cget("text")
    assert "Manual separation pathway" in panel.pathway_combo.cget("values")
    controller.choose_pathway_process("P0-conductors", "p-illustrative-inner")
    assert "Complete" in panel.summary.cget("text")
    assert "Processes: 2" in panel.summary.cget("text")


def test_saved_project_reopens_named_routes_through_normal_controller(editor, tmp_path):
    root, controller, view = install_tree(editor, cable_tree())
    controller.snapshots.cache_root = tmp_path/"cache"
    controller.activate_pathway("route-manual")
    controller.choose_pathway_process("P0-conductors", "p-illustrative-inner")
    path = tmp_path/"editable.zip"
    with patch.object(view, "ask_file_path", return_value=str(path)):
        assert controller.save_diagram()
    saved = deepcopy(controller.tree.pathways)
    with patch.object(view, "ask_file_path", return_value=str(path)):
        controller.import_diagram()
    assert controller.tree.pathways == saved
    assert controller.active_pathway_id is None
    controller.activate_pathway("route-manual")
    assert controller.pathway_evaluation.complete
    assert controller.tree.node("P0").instructions[0].text


def test_nested_alternative_can_be_chosen_by_names_through_sidebar_widgets(editor):
    root, controller, view = install_tree(editor, cable_tree())
    controller.activate_pathway("route-manual")
    controller.navigate_to_shape("a-cable")
    panel = view.pathways_panel
    nested_name = next(name for name, key in panel.artifacts.items() if key == "P0-conductors")
    panel.artifact.set(nested_name)
    panel.artifact_combo.event_generate("<<ComboboxSelected>>")
    selected_name = next(name for name, key in panel.alternatives.items() if key == "p-illustrative-inner")
    panel.alternative.set(selected_name)
    panel.alternative_combo.event_generate("<<ComboboxSelected>>")
    root.update()
    assert controller.active_pathway().choices["P0-conductors"] == "p-illustrative-inner"
    assert panel.artifacts[panel.artifact.get()] == "P0-conductors"
    assert controller.pathway_evaluation.complete


def test_full_uc1_editor_property_image_save_reopen_pathway_flow(editor, tmp_path):
    from PIL import Image
    from src.main.domain import VisualReference, MaterialEntry, Quantity, Status
    root, controller, view = install_tree(editor, cable_tree())
    controller.snapshots.cache_root = tmp_path/"cache"
    image = tmp_path/"technical-drawing.png"
    Image.new("RGB", (30, 20), "orange").save(image)
    original_nodes = len(controller.tree.artifacts)+len(controller.tree.processes)
    artifact = deepcopy(controller.tree.node("a-cable"))
    artifact.mass = Quantity(value=100, unit="g", status=Status.ESTIMATED, source="Synthetic integration test")
    artifact.materials.append(MaterialEntry(name="Synthetic test portion"))
    artifact.visuals = [VisualReference(str(image), "drawing", "Synthetic test illustration")]
    controller.apply_node_properties(artifact.id, artifact)
    process = deepcopy(controller.tree.node("P0"))
    process.instructions[0].visuals = [VisualReference(str(image))]
    process.instructions.reverse()
    controller.apply_node_properties("P0", process)
    controller.activate_pathway("route-manual")
    controller.choose_pathway_process("P0-conductors", "p-illustrative-inner")
    controller.set_display_mode("selected")
    assert controller.pathway_evaluation.complete
    path = tmp_path/"integrated.zip"
    with patch.object(view, "ask_file_path", return_value=str(path)):
        assert controller.save_diagram()
    image.unlink()
    with patch.object(view, "ask_file_path", return_value=str(path)):
        controller.import_diagram()
    controller.activate_pathway("route-manual")
    controller.set_display_mode("selected")
    assert controller.pathway_evaluation.complete
    assert controller.tree.node("a-cable").mass.value == 100
    assert controller.tree.node("P0").instructions[-1].id == "P0-A1"
    assert controller.image_path(controller.tree.node("a-cable").visuals[0].path).is_file()
    assert len(controller.tree.artifacts)+len(controller.tree.processes) == original_nodes
    assert len(view.canvas.edge_items) == len(controller.tree.connections)
    assert "a-cable" in view.canvas._photos
