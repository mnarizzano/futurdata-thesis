"""Synthetic end-to-end editing workflow; reference projects are never modified."""

from copy import deepcopy
import hashlib
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from src.tests.test_tree_editor import editor as editor, tk_root as tk_root
from src.main.domain import Instruction, MaterialEntry, Quantity, Status
from src.main.domain.values import VisualReference
from src.main.commands.nodes import SetTreePresentationCommand


def test_create_edit_undo_pathway_save_reopen_and_unsaved_exports(editor, tmp_path):
    root, c, v = editor
    c.new_diagram()
    c.asset_root = tmp_path

    def add(kind, name):
        c.add_node(kind)
        key = next(iter(c.selected_nodes))
        c.rename_node(key, name)
        return key

    start = add("artifact", "Synthetic input")
    first = add("process", "Selected operation")
    other = add("process", "Alternative operation")
    outputs = [
        add("artifact", name)
        for name in ("Copper fraction", "PVC fraction", "Alternative output")
    ]
    for source, target in (
        (start, first),
        (start, other),
        (first, outputs[0]),
        (first, outputs[1]),
        (other, outputs[2]),
    ):
        assert c.session.connect(source, target).valid
    c.refresh()
    root.update()
    for key, mass in (
        (start, 100),
        (outputs[0], 75),
        (outputs[1], 25),
        (outputs[2], 100),
    ):
        candidate = deepcopy(c.tree.node(key))
        candidate.mass = Quantity(
            mass, "g", Status.ASSUMED, source="Synthetic regression fixture"
        )
        assert c.apply_node_properties(key, candidate)
    image = tmp_path / "fixture.png"
    Image.new("RGB", (90, 60), "red").save(image)
    candidate = deepcopy(c.tree.node(start))
    candidate.visuals = [VisualReference("fixture.png")]
    candidate.materials = [
        MaterialEntry(name="Rame", mass=Quantity(75, "g", Status.ASSUMED)),
        MaterialEntry(name="PVC", mass=Quantity(25, "g", Status.ASSUMED)),
    ]
    assert c.apply_node_properties(start, candidate)
    candidate = deepcopy(c.tree.node(first))
    candidate.instructions = [
        Instruction(id="fixture-i1", text="First activity"),
        Instruction(id="fixture-i2", text="Second activity"),
    ]
    assert c.apply_node_properties(first, candidate)
    candidate = deepcopy(candidate)
    candidate.instructions.reverse()
    assert c.apply_node_properties(first, candidate)
    assert [i.id for i in c.tree.node(first).instructions] == [
        "fixture-i2",
        "fixture-i1",
    ]
    c.undo()
    assert c.tree.node(first).instructions[0].id == "fixture-i1"
    c.redo()
    assert c.tree.node(first).instructions[0].id == "fixture-i2"
    position = deepcopy(c.tree.presentation.nodes[start])
    position.x += 60
    position.width = (position.width or 190) + 30
    assert c.execute(
        SetTreePresentationCommand(c.session, {start: position}),
        "Move and resize check",
    )
    c.undo()
    c.redo()
    assert c.tree.presentation.nodes[start].x == position.x
    c.navigate_to_shape(outputs[1])
    c.delete_selected()
    assert outputs[1] not in {a.id for a in c.tree.artifacts}
    c.undo()
    assert outputs[1] in {a.id for a in c.tree.artifacts}
    assert c.create_pathway("Synthetic selected route")
    route = c.active_pathway_id
    assert c.choose_pathway_process(start, first)
    analysis = c.project_analysis().pathway
    assert analysis.membership.complete and analysis.membership.process_ids == (first,)
    assert set(analysis.membership.terminal_ids) == set(outputs[:2])
    c.set_branch_collapsed(first, True)
    assert outputs[0] not in v.canvas.boxes
    c.expand_all()
    assert outputs[0] in v.canvas.boxes
    v.canvas.zoom(1.1)
    v.canvas.center_at(position.x, position.y)
    saved = tmp_path / "editable.zip"
    with patch.object(v, "ask_file_path", return_value=str(saved)):
        assert c.save_diagram()
    assert not c.session.modified
    source_hash = hashlib.sha256(saved.read_bytes()).hexdigest()
    c.new_diagram()
    with patch.object(v, "ask_file_path", return_value=str(saved)):
        c.import_diagram()
    assert c.tree.node(first).instructions[0].id == "fixture-i2"
    assert c.image_path(c.tree.node(start).visuals[0].path).is_file()
    c.rename_node(start, "Unsaved edited input")
    before = deepcopy(c.tree.to_dict())
    for fmt in ("html", "pptx", "docx", "md", "txt"):
        path = tmp_path / ("guide." + fmt)
        assert c.export_document_to(path, fmt, mode="pathway", pathway_id=route)
        assert path.stat().st_size > 100
    assert c.session.modified and c.tree.to_dict() == before
    assert hashlib.sha256(saved.read_bytes()).hexdigest() == source_hash
