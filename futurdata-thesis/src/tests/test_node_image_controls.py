"""Visible image attachment controls preserve edits, history and portable assets."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import pytest
from PIL import Image
from src.main.domain import VisualReference
from src.main.repositories.tree_project_repository import TreeProjectRepository
from src.main.utils.image_handler import ImageHandler
from src.tests.test_tree_editor import (
    editor as editor,
    tk_root as tk_root,
    install_tree,
)
from src.main.examples.cable import cable_tree


@pytest.mark.parametrize("node_id", ["a-cable", "P0"])
def test_quick_image_add_replace_remove_undo_and_portable_save(
    editor, tmp_path, node_id
):
    install_tree(editor, cable_tree())
    root, c, v = editor
    c.navigate_to_shape(node_id)
    root.update()
    panel = v.properties_panel
    before = deepcopy(c.tree.node(node_id))
    handler = ImageHandler(str(tmp_path / "managed"))
    first = tmp_path / "first.png"
    second = tmp_path / "second.png"
    Image.new("RGB", (180, 90), "red").save(first)
    Image.new("RGB", (90, 180), "blue").save(second)
    with (
        patch("src.main.utils.image_handler.get_image_handler", return_value=handler),
        patch("src.main.views.tree_canvas.get_image_handler", return_value=handler),
    ):
        panel.name.set("Image-bearing node")
        with patch(
            "src.main.views.tree_forms.filedialog.askopenfilename",
            return_value=str(first),
        ):
            panel.add_image_button.invoke()
        root.update()
        node = c.tree.node(node_id)
        assert node.name == "Image-bearing node" and len(node.visuals) == 1
        assert c.image_path(node.visuals[0].path).is_file()
        assert panel.image_photo is not None and panel.image_box.winfo_ismapped()
        assert any(
            v.canvas.type(item) == "image" for item in v.canvas.node_items[node_id]
        )
        c.undo()
        assert c.tree.node(node_id) == before
        c.redo()
        first_path = c.tree.node(node_id).visuals[0].path
        # Metadata belongs to the visual record and survives replacing its file.
        candidate = deepcopy(c.tree.node(node_id))
        candidate.visuals[0].caption = "Keep this caption"
        candidate.visuals[0].kind = "drawing"
        c.apply_node_properties(node_id, candidate)
        with patch(
            "src.main.views.tree_forms.filedialog.askopenfilename",
            return_value=str(second),
        ):
            panel.replace_image_button.invoke()
        visual = c.tree.node(node_id).visuals[0]
        assert visual.path != first_path and (visual.kind, visual.caption) == (
            "drawing",
            "Keep this caption",
        )
        archive = tmp_path / "portable.zip"
        repo = TreeProjectRepository()
        repo.save(c.tree, archive, asset_root=c.asset_root)
        loaded = repo.load(archive)
        saved = loaded.tree.node(node_id).visuals[0]
        assert (Path(loaded.asset_root) / saved.path).is_file()
        panel.remove_image_button.invoke()
        assert not c.tree.node(node_id).visuals
        assert panel.image_photo is None
        c.undo()
        assert c.tree.node(node_id).visuals[0].caption == "Keep this caption"
        if node_id == "P0":
            assert c.tree.node(node_id).instructions == before.instructions


@pytest.mark.parametrize("node_id", ["a-cable", "P0"])
def test_cancel_and_upload_failure_do_not_mutate_or_add_history(
    editor, tmp_path, node_id
):
    install_tree(editor, cable_tree())
    root, c, v = editor
    c.navigate_to_shape(node_id)
    root.update()
    panel = v.properties_panel
    before = deepcopy(c.tree.to_dict())
    history = len(c.session.history.history)
    with patch("src.main.views.tree_forms.filedialog.askopenfilename", return_value=""):
        panel.add_image_button.invoke()
    assert c.tree.to_dict() == before and len(c.session.history.history) == history
    with (
        patch(
            "src.main.views.tree_forms.filedialog.askopenfilename",
            return_value="bad.png",
        ),
        patch.object(c, "prepare_image", side_effect=ValueError("Cannot attach image")),
    ):
        panel.add_image_button.invoke()
    assert c.tree.to_dict() == before and len(c.session.history.history) == history


def test_adding_photo_keeps_other_visuals_and_edge_selection_hides_controls(
    editor, tmp_path
):
    install_tree(editor, cable_tree())
    root, c, v = editor
    c.navigate_to_shape("P0")
    root.update()
    candidate = deepcopy(c.tree.node("P0"))
    candidate.visuals = [
        VisualReference("unavailable.obj", "model3d", "Existing model")
    ]
    c.apply_node_properties("P0", candidate)
    image = tmp_path / "photo.png"
    Image.new("RGB", (30, 20), "green").save(image)
    with (
        patch(
            "src.main.utils.image_handler.get_image_handler",
            return_value=ImageHandler(str(tmp_path / "managed")),
        ),
        patch(
            "src.main.views.tree_forms.filedialog.askopenfilename",
            return_value=str(image),
        ),
    ):
        v.properties_panel.add_image_button.invoke()
        assert [ref.kind for ref in c.tree.node("P0").visuals] == [
            "model3d",
            "photograph",
        ]
        v.properties_panel.remove_image_button.invoke()
        assert c.tree.node("P0").visuals == candidate.visuals
    c.selected_nodes.clear()
    c.selected_edges = {c.tree.connections[0].id}
    c.refresh()
    root.update()
    assert not v.properties_panel.image_box.winfo_ismapped()
