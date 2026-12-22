"""Phase-4 real-widget and pure-service acceptance tests.

GUI cases use real Tk widgets. A missing display/Tcl installation is explicitly
reported as a skip; pure graph, command, layout and snapshot tests still run.
"""
import copy
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
from unittest.mock import patch

import pytest
from PIL import Image

from src.main.controllers.tree_controller import TreeController
from src.main.domain import (
    Artifact, Instruction, NodePresentation, Process, SeparationTree, TreeConnection,
    VisualReference, MaterialEntry, Quantity, Status,
)
from src.main.domain.graph import TreeQueries
from src.main.examples.cable import cable_tree
from src.main.services.tree_scene import Box, automatic_layout, connectors
from src.main.services.tree_snapshot import TreeSnapshotService
from src.main.services.tree_validation import validate_tree
from src.main.utils.tree_commands import TreeEditSession
from src.main.utils.tree_editor_commands import (
    AddTreeNodeCommand, DeleteTreeSelectionCommand, RenameTreeNodeCommand,
    SetTreePresentationCommand,
)
from src.main.views.tree_window import TreeWindow


@pytest.fixture(scope="module")
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"Real Tk widgets unavailable: {error}")
    yield root
    root.destroy()


@pytest.fixture
def editor(tk_root):
    root = tk_root
    for widget in root.winfo_children():
        widget.destroy()
    root.geometry("1250x800+20+20")
    controller = TreeController()
    view = TreeWindow(root, controller)
    controller.set_view(view)
    root.update()
    yield root, controller, view
    for widget in root.winfo_children():
        widget.destroy()


def install_tree(editor, tree):
    root, controller, view = editor
    controller.session = TreeEditSession(tree)
    controller.saved_data = tree.to_dict()
    controller.refresh()
    root.update()
    controller.layout()
    root.update()
    return root, controller, view


def click_node(editor, node_id):
    root, controller, view = editor
    box = view.canvas.boxes[node_id]
    view.canvas.center_at(box.x, box.y)
    root.update()
    x = round(box.x*view.canvas.zoom_factor-view.canvas.canvasx(0))
    y = round(box.y*view.canvas.zoom_factor-view.canvas.canvasy(0))
    view.canvas.event_generate("<ButtonPress-1>", x=x, y=y)
    view.canvas.event_generate("<ButtonRelease-1>", x=x, y=y)
    root.update()


def connect(editor, source, target):
    _, controller, view = editor
    view.creation_buttons["Connection"].invoke()
    click_node(editor, source)
    click_node(editor, target)


def test_new_palette_contains_only_canonical_creation_tools(editor):
    root, controller, view = editor
    labels = [str(widget.cget("text")) for widget in view.palette.winfo_children()
              if widget.winfo_class() == "TButton"]
    assert labels == ["Artifact", "Process", "Connection"]
    view.creation_buttons["Artifact"].invoke()
    view.creation_buttons["Process"].invoke()
    assert len(controller.tree.artifacts) == 1
    assert len(controller.tree.processes) == 1
    assert not controller.tree.connections
    assert view.canvas.cget("cursor") == ""
    assert str(view.status_label.cget("foreground")) == "#176534"
    assert controller.session.history.can_undo()


def test_creation_near_viewport_center_avoids_existing_nodes_and_undoes(editor):
    root, controller, view = editor
    center = view.canvas.viewport_center()
    artifact = controller.add_node("artifact")
    first = view.canvas.boxes[artifact.id]
    assert (first.x, first.y) == pytest.approx(center, abs=1)
    process = controller.add_node("process")
    second = view.canvas.boxes[process.id]
    assert abs(first.x-second.x) >= (first.width+second.width)/2 or abs(first.y-second.y) >= (first.height+second.height)/2
    controller.undo()
    assert len(controller.tree.processes) == 0
    controller.redo()
    assert controller.tree.processes[0].id == process.id


def test_normal_connection_tool_derives_or_and_rejects_bad_edges(editor):
    _, controller, view = editor
    root = controller.add_node("artifact")
    first = controller.add_node("process")
    second = controller.add_node("process")
    connect(editor, root.id, first.id)
    assert len(controller.tree.connections) == 1 and not view.canvas.marker_items
    connect(editor, root.id, second.id)
    assert root.id in view.canvas.marker_items
    assert view.status_label.cget("text") == "OR alternative added."
    output_a = controller.add_node("artifact")
    output_b = controller.add_node("artifact")
    connect(editor, first.id, output_a.id)
    connect(editor, first.id, output_b.id)
    assert first.id in view.canvas.marker_items
    assert view.status_label.cget("text") == "AND output added."
    before = controller.tree.to_dict()
    history = len(controller.session.history.history)
    dirty = controller.session.modified
    connect(editor, root.id, output_a.id)
    assert controller.tree.to_dict() == before
    assert len(controller.session.history.history) == history
    assert controller.session.modified == dirty
    assert str(view.status_label.cget("foreground")) == "red"
    assert view.canvas.cget("cursor") == ""


def test_uc1_uses_normal_renderer_and_one_route_per_connection(editor):
    _, controller, view = install_tree(editor, cable_tree())
    assert len(view.canvas.node_items) == 17
    assert len(view.canvas.edge_items) == 16
    assert set(view.canvas.edge_items) == {edge.id for edge in controller.tree.connections}
    assert len(view.canvas.marker_items) == 6
    assert set(view.canvas.marker_items) == {
        "a-cable", "P0", "P1", "P2", "P0-conductors", "p-illustrative-inner",
    }
    assert len(view.canvas.trunk_items) == 6
    assert validate_tree(controller.tree, completed=True).valid
    labels = [view.canvas.itemcget(item, "text")
              for item in view.canvas.find_withtag("node-label")]
    assert any("Manual" in label and "3 instructions" in label for label in labels)
    assert len(controller.tree.artifacts)+len(controller.tree.processes) == len(view.canvas.node_items)


def test_repeated_redraw_zoom_selection_and_marker_render_do_not_mutate(editor):
    _, controller, view = install_tree(editor, cable_tree())
    before = controller.tree.to_dict()
    initial_count = len(view.canvas.find_withtag("scene"))
    for _ in range(8):
        controller.refresh()
        assert len(view.canvas.find_withtag("scene")) == initial_count
    controller.navigate_to_shape("P0")
    selected_count = len(view.canvas.find_withtag("scene"))
    for _ in range(5):
        view.canvas.redraw()
        assert len(view.canvas.find_withtag("scene")) == selected_count
    view.canvas.zoom(1.4)
    view.canvas.zoom(1/1.4)
    assert controller.tree.to_dict() == before
    assert len(view.canvas.edge_items) == 16
    assert len(view.canvas.marker_items) == 6
    assert not hasattr(controller.tree.node("P0"), "canvas_id")


def test_logical_connection_selection_delete_undo_redo_and_marker_removal(editor):
    root, controller, view = install_tree(editor, cable_tree())
    edge_id = "nested-alternative"
    coords = view.canvas.coords(view.canvas.edge_items[edge_id])
    px, py = (coords[0]+coords[2])/2, (coords[1]+coords[3])/2
    view.canvas.center_at(px/view.canvas.zoom_factor, py/view.canvas.zoom_factor)
    root.update()
    x, y = round(px-view.canvas.canvasx(0)), round(py-view.canvas.canvasy(0))
    assert view.canvas.hit(x, y) == ("connection", edge_id)
    view.canvas.event_generate("<ButtonPress-1>", x=x, y=y)
    view.canvas.event_generate("<ButtonRelease-1>", x=x, y=y)
    root.update()
    assert controller.selected_edges == {edge_id}
    assert view.properties_panel.node_id is None
    assert not view.properties_panel.form.winfo_ismapped()
    controller.delete_selected()
    assert edge_id not in view.canvas.edge_items
    assert "P0-conductors" not in view.canvas.marker_items
    assert len(controller.tree.connections) == 15
    controller.undo()
    assert edge_id in view.canvas.edge_items and "P0-conductors" in view.canvas.marker_items
    controller.redo()
    assert len(controller.tree.connections) == 15


def test_marker_and_shared_trunk_are_not_individual_editable_entities(editor):
    root, controller, view = install_tree(editor, cable_tree())
    marker_item = view.canvas.marker_items["a-cable"][0]
    bounds = view.canvas.bbox(marker_item)
    px, py = (bounds[0]+bounds[2])/2, (bounds[1]+bounds[3])/2
    view.canvas.center_at(px/view.canvas.zoom_factor, py/view.canvas.zoom_factor)
    root.update()
    assert view.canvas.hit(px-view.canvas.canvasx(0), py-view.canvas.canvasy(0)) is None
    assert all(item not in view.canvas.hit_targets for items in view.canvas.marker_items.values() for item in items)
    assert all(item not in view.canvas.hit_targets for item in view.canvas.trunk_items.values())


def test_node_drag_preview_is_view_only_then_move_is_one_undoable_command(editor):
    root, controller, view = install_tree(editor, cable_tree())
    controller.snap = False
    controller.navigate_to_shape("P0")
    root.update()
    box = view.canvas.boxes["P0"]
    x, y = box.x*view.canvas.zoom_factor-view.canvas.canvasx(0), box.y*view.canvas.zoom_factor-view.canvas.canvasy(0)
    before = controller.tree.to_dict()
    old_route = view.canvas.coords(view.canvas.edge_items["output-P0-sheath"])
    controller.press(SimpleNamespace(x=x, y=y, state=0))
    controller.motion(SimpleNamespace(x=x+60, y=y+30))
    assert controller.tree.to_dict() == before
    assert view.canvas.coords(view.canvas.edge_items["output-P0-sheath"]) != old_route
    controller.release(SimpleNamespace(x=x+60, y=y+30))
    assert controller.tree.presentation.nodes["P0"].x == pytest.approx(box.x+60/view.canvas.zoom_factor, abs=2)
    controller.undo()
    assert controller.tree.to_dict() == before
    assert len(view.canvas.find_withtag("connection")) == len(controller.tree.connections)


def test_resize_updates_routes_without_mutation_until_release_and_supports_undo(editor):
    root, controller, view = install_tree(editor, cable_tree())
    controller.navigate_to_shape("P1-sheath")
    root.update()
    before = controller.tree.to_dict()
    box = view.canvas.boxes["P1-sheath"]
    handle = view.canvas.node_items["P1-sheath"][-1]
    coordinates = view.canvas.coords(handle)
    x, y = (coordinates[0]+coordinates[2])/2-view.canvas.canvasx(0), (coordinates[1]+coordinates[3])/2-view.canvas.canvasy(0)
    controller.press(SimpleNamespace(x=x, y=y, state=0))
    controller.motion(SimpleNamespace(x=x+30, y=y+20))
    assert controller.tree.to_dict() == before
    controller.release(SimpleNamespace(x=x+30, y=y+20))
    assert view.canvas.boxes["P1-sheath"].width > box.width
    controller.undo()
    assert controller.tree.to_dict() == before


def test_zoom_coordinate_transform_preserves_anchor_and_model(editor):
    _, controller, view = install_tree(editor, cable_tree())
    canvas = view.canvas
    before = controller.tree.to_dict()
    canvas.center_at(1000, 1000)
    anchor = canvas.model_point(170, 140)
    canvas.zoom(1.4, 170, 140)
    assert canvas.model_point(170, 140) == pytest.approx(anchor, abs=4)
    assert controller.tree.to_dict() == before
    canvas.zoom(10000)
    assert canvas.zoom_factor == 4
    canvas.zoom(.000001)
    assert canvas.zoom_factor == .05


def test_names_wrap_in_shapes_and_missing_images_have_no_placeholder(editor):
    _, controller, view = editor
    tree = SeparationTree(
        artifacts=[Artifact(id="a", name="A very long artifact name with a physically identifiable outer enclosure",
                            visuals=[VisualReference("missing-image.png")])],
        processes=[Process(id="p", name="A very long repeatable process name requiring multiple instruction stages")],
        connections=[TreeConnection("a", "p")],
    )
    install_tree(editor, tree)
    view.canvas.zoom(1/view.canvas.zoom_factor)
    for node_id in ("a", "p"):
        label = view.canvas.node_items[node_id][-1]
        assert "\n" in view.canvas.itemcget(label, "text")
        bounds = view.canvas.bbox(label)
        box = view.canvas.boxes[node_id]
        left, top, right, bottom = box.bounds
        assert bounds[0] >= left-3 and bounds[2] <= right+3
        assert bounds[1] >= top-3 and bounds[3] <= bottom+3
    assert not view.canvas._photos
    assert not any("No image" in view.canvas.itemcget(item, "text")
                   for item in view.canvas.find_withtag("node-label"))


def test_artifact_image_rendering_is_optional_and_read_only(editor, tmp_path):
    image = tmp_path/"artifact.png"
    Image.new("RGB", (200, 150), "orange").save(image)
    tree = SeparationTree(artifacts=[Artifact(
        id="photo", name="Artifact with image", visuals=[VisualReference(str(image))],
    )])
    root, controller, view = install_tree(editor, tree)
    before = tree.to_dict()
    assert "photo" in view.canvas._photos
    for _ in range(3):
        controller.refresh()
    assert tree.to_dict() == before
    assert len(view.canvas.find_withtag("node-image")) == 1


def test_basic_name_edit_is_command_based_and_preserves_materials_and_instructions(editor):
    _, controller, view = install_tree(editor, cable_tree())
    controller.navigate_to_shape("P0")
    before_instructions = copy.deepcopy(controller.tree.node("P0").instructions)
    view.properties_panel.name.set("Updated manual process")
    assert controller.tree.node("P0").name == "Manual stripping"
    view.properties_panel.apply_button.invoke()
    assert controller.tree.node("P0").name == "Updated manual process"
    assert controller.tree.node("P0").instructions == before_instructions
    controller.undo()
    assert controller.tree.node("P0").name == "Manual stripping"
    controller.navigate_to_shape("a-cable")
    materials = copy.deepcopy(controller.tree.node("a-cable").materials)
    view.properties_panel.name.set("Cable")
    view.properties_panel.apply_button.invoke()
    assert controller.tree.node("a-cable").materials == materials


def test_navigator_selection_and_collapsed_branches_survive_refresh(editor):
    root, controller, view = install_tree(editor, cable_tree())
    item = view.navigator.shape_items["P0"][0]
    view.navigator.tree.item(item, open=False)
    controller.refresh()
    assert not view.navigator.tree.item(item, "open")
    controller.navigate_to_shape("P1-sheath")
    root.update()
    assert view.navigator.tree.selection() == tuple(view.navigator.shape_items["P1-sheath"])
    assert controller.selected_nodes == {"P1-sheath"}


def test_ctrl_delete_in_name_field_does_not_delete_domain_node(editor):
    root, controller, view = editor
    node = controller.add_node("artifact")
    root.update()
    root.focus_force()
    view.focus_name()
    root.update()
    assert root.focus_get() == view.properties_panel.entry
    view.properties_panel.entry.event_generate("<Delete>")
    root.update()
    assert controller.tree.node(node.id) is node


def test_guarded_exports_and_save_do_not_call_legacy_serializer(editor, tmp_path):
    _, controller, view = install_tree(editor, cable_tree())
    path = tmp_path/"tree.json"
    with patch.object(view, "ask_file_path", return_value=str(path)):
        with patch("src.main.utils.serializer.DiagramSerializer.save_to_file",
                   side_effect=AssertionError("Legacy serialization forbidden")):
            assert controller.save_diagram()
    saved = TreeSnapshotService().load(path)
    assert len(saved.processes[0].instructions) == 3
    assert saved.connections == controller.tree.connections
    controller.unsupported_export()
    assert str(view.status_label.cget("foreground")) == "red"


def test_invalid_import_and_cancel_preserve_open_document(editor, tmp_path):
    _, controller, view = install_tree(editor, cable_tree())
    controller.saved_data = controller.tree.to_dict()
    controller.refresh()
    before = controller.tree.to_dict()
    legacy = tmp_path/"legacy.json"
    legacy.write_text('{"format": "unknown", "schema_version": "999"}')
    with patch.object(view, "ask_file_path", return_value=str(legacy)):
        controller.import_diagram()
    assert controller.tree.to_dict() == before
    assert "Import rejected" in view.status_label.cget("text")
    with patch.object(view, "ask_file_path", return_value=""):
        assert not controller.save_diagram_as()
    assert controller.tree.to_dict() == before


@pytest.mark.parametrize("orientation", ["vertical", "horizontal"])
def test_layout_preserves_graph_reduces_overlap_and_is_undoable(orientation):
    tree = cable_tree()
    boxes = {node.id: Box(0, 0, 200, 180) for node in [*tree.artifacts, *tree.processes]}
    before = copy.deepcopy(tree)
    changes = automatic_layout(tree, boxes, orientation=orientation)
    assert tree == before
    assert len(changes) == len(boxes)
    values = list(changes.values())
    for i, first in enumerate(values):
        for second in values[i+1:]:
            assert abs(first.x-second.x) >= 200 or abs(first.y-second.y) >= 180
    session = TreeEditSession(tree)
    session.history.execute(SetTreePresentationCommand(session, changes, "Layout"))
    assert tree.connections == before.connections
    session.history.undo()
    assert tree == before
    session.history.redo()
    assert tree.presentation.nodes == changes


def test_geometry_connection_projection_has_one_route_per_edge_and_readonly_markers():
    tree = cable_tree()
    boxes = {node.id: Box(index*40, index*220, 180, 160, isinstance(node, Process))
             for index, node in enumerate([*tree.artifacts, *tree.processes])}
    before = tree.to_dict()
    routes, markers = connectors(tree, boxes)
    assert len(routes) == len(tree.connections) == len({route.connection_id for route in routes})
    assert len(markers) == 6
    assert tree.to_dict() == before


def test_node_delete_restores_nested_edges_presentations_choices_and_identity():
    tree = cable_tree()
    before = copy.deepcopy(tree)
    session = TreeEditSession(tree)
    session.history.execute(DeleteTreeSelectionCommand(session, ["P0"]))
    assert all(edge.source != "P0" and edge.target != "P0" for edge in tree.connections)
    session.history.undo()
    assert tree == before
    assert tree.node("P0").id == "P0"
    assert validate_tree(tree, completed=True).valid


def test_snapshot_roundtrip_is_lossless_for_internal_instructions_images_and_unknowns(tmp_path):
    tree = cable_tree()
    tree.processes[0].instructions[0].visuals = [VisualReference("relative/tool.png")]
    tree.artifacts[0].extensions = {"legacy": {"retain": True}}
    tree.processes[0].instructions[0].duration = Quantity(value=12, unit="s", status=Status.ESTIMATED)
    path = tmp_path/"snapshot.json"
    before = tree.to_dict()
    TreeSnapshotService().save(tree, path)
    assert TreeSnapshotService().load(path).to_dict() == before
    assert tree.to_dict() == before


def test_snapshot_preserves_asset_resolution_base_when_saved_elsewhere(tmp_path):
    tree = cable_tree()
    path = tmp_path/"other"/"snapshot.json"
    root = tmp_path/"assets"
    TreeSnapshotService().save(tree, path, asset_root=root)
    restored = TreeSnapshotService().load(path)
    assert restored.metadata["asset_base_directory"] == str(root.resolve())
    assert "asset_base_directory" not in tree.metadata


@pytest.mark.parametrize("payload", [
    '{"shapes":[],"connections":[]}', '[]',
    '{"format":"ariadne.separation-tree","schema_version":"4.0"}',
])
def test_snapshot_rejects_legacy_invalid_or_future_data_without_overwriting(tmp_path, payload):
    path = tmp_path/"existing.json"
    path.write_text(payload)
    service = TreeSnapshotService()
    with pytest.raises(ValueError):
        service.load(path)
    with pytest.raises(ValueError):
        service.save(cable_tree(), path)
    assert path.read_text() == payload


def test_snapshot_failure_is_atomic_and_drafts_remain_saveable(tmp_path):
    service = TreeSnapshotService()
    path = tmp_path/"draft.json"
    draft = SeparationTree(processes=[Process(id="unfinished")])
    service.save(draft, path)
    assert not validate_tree(service.load(path), completed=True).valid
    original = path.read_bytes()
    with patch("src.main.services.tree_snapshot.os.replace", side_effect=OSError("test failure")):
        with pytest.raises(OSError):
            service.save(cable_tree(), path)
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_default_launcher_opens_canonical_editor(editor, monkeypatch):
    root, _, _ = editor
    for widget in root.winfo_children():
        widget.destroy()
    import src.main.main as entry
    import src.main.views.tree_window as module
    original, seen = module.TreeWindow, []
    def capture(parent, controller):
        window = original(parent, controller)
        seen.append((controller, window))
        return window
    monkeypatch.setattr(entry.tk, "Tk", lambda: root)
    monkeypatch.setattr(root, "mainloop", lambda: None)
    monkeypatch.setattr(module, "TreeWindow", capture)
    entry.main(["--example", "cable"])
    assert isinstance(seen[0][0], TreeController)
    assert len(seen[0][1].canvas.edge_items) == 11
    assert seen[0][0].tree.metadata["example_kind"] == "source-based"
    assert set(seen[0][1].creation_buttons) == {"Artifact", "Process", "Connection"}


def test_multiselection_moves_nodes_together_and_undoes(editor):
    root, controller, view = install_tree(editor, cable_tree())
    controller.selected_nodes = {"P1-sheath", "P1-conductors"}
    controller.refresh()
    controller.snap = False
    controller.navigate_to_shape("P1-sheath")
    controller.selected_nodes.add("P1-conductors")
    controller.refresh()
    root.update()
    box = view.canvas.boxes["P1-sheath"]
    x, y = box.x*view.canvas.zoom_factor-view.canvas.canvasx(0), box.y*view.canvas.zoom_factor-view.canvas.canvasy(0)
    before = copy.deepcopy(controller.tree.presentation.nodes)
    controller.press(SimpleNamespace(x=x, y=y, state=0))
    controller.motion(SimpleNamespace(x=x+25, y=y+15))
    controller.release(SimpleNamespace(x=x+25, y=y+15))
    first = controller.tree.presentation.nodes["P1-sheath"]
    second = controller.tree.presentation.nodes["P1-conductors"]
    assert first.x-before["P1-sheath"].x == pytest.approx(second.x-before["P1-conductors"].x)
    controller.undo()
    assert controller.tree.presentation.nodes == before


def test_pan_and_fit_selected_branch_are_view_only(editor):
    root, controller, view = install_tree(editor, cable_tree())
    before = controller.tree.to_dict()
    controller.set_mode("pan")
    controller.press(SimpleNamespace(x=200, y=200))
    controller.motion(SimpleNamespace(x=250, y=230))
    controller.on_escape()
    assert controller.tree.to_dict() == before
    controller.navigate_to_shape("P0")
    controller.fit_branch()
    assert controller.tree.to_dict() == before
    assert view.canvas.cget("cursor") == ""


def test_cycle_and_second_input_rejections_use_shared_service_in_real_editor(editor):
    tree = SeparationTree(
        artifacts=[Artifact(id="a"), Artifact(id="b"), Artifact(id="spare")],
        processes=[Process(id="p"), Process(id="q")],
        connections=[TreeConnection("a", "p"), TreeConnection("p", "b"), TreeConnection("b", "q")],
    )
    _, controller, view = install_tree(editor, tree)
    before = tree.to_dict()
    history_count = len(controller.session.history.history)
    connect(editor, "q", "a")
    assert "cycle" in view.status_label.cget("text")
    assert tree.to_dict() == before
    connect(editor, "spare", "p")
    assert "one input" in view.status_label.cget("text")
    assert tree.to_dict() == before
    assert len(controller.session.history.history) == history_count


@pytest.mark.parametrize("position", [
    NodePresentation(x=None), NodePresentation(x=float("nan")),
    NodePresentation(x=True), NodePresentation(width=-1), NodePresentation(height="bad"),
])
def test_bad_geometry_rejection_does_not_mutate_or_enter_history(position):
    tree = SeparationTree(artifacts=[Artifact(id="a")])
    session = TreeEditSession(tree)
    before = tree.to_dict()
    with pytest.raises(ValueError):
        session.history.execute(SetTreePresentationCommand(session, {"a": position}))
    assert tree.to_dict() == before
    assert not session.modified and not session.history.history


def test_json_adapter_rejects_zip_target_and_preserves_legacy_bytes(tmp_path):
    path = tmp_path/"legacy.zip"
    path.write_bytes(b"existing legacy asset archive")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        TreeSnapshotService().save(cable_tree(), path)
    assert path.read_bytes() == before


def test_saved_checkpoint_dirty_state_tracks_undo_and_redo(editor, tmp_path):
    _, controller, view = editor
    artifact = controller.add_node("artifact")
    with patch.object(view, "ask_file_path", return_value=str(tmp_path/"tree.json")):
        assert controller.save_diagram()
    assert not controller.session.modified
    controller.rename_node(artifact.id, "Changed")
    assert controller.session.modified
    controller.undo()
    assert not controller.session.modified
    controller.redo()
    assert controller.session.modified


def test_navigator_internal_selection_order_cannot_collapse_canvas_multiselection(editor):
    root, controller, view = install_tree(editor, cable_tree())
    controller.selected_nodes = {"P0", "P1"}
    controller.refresh()
    actual = view.navigator.tree.selection()
    view.navigator._selection = tuple(reversed(actual))
    with patch.object(view.navigator, "on_select") as callback:
        view.navigator._on_selection(None)
        callback.assert_not_called()
    root.update()
    assert controller.selected_nodes == {"P0", "P1"}