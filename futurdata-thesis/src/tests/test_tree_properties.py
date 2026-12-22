"""Phase 5 properties, collections, catalogs and images; no calculation engine."""
from copy import deepcopy
from unittest.mock import patch

import pytest
from PIL import Image

from src.main.domain import (
    Artifact, Process, MaterialEntry, Instruction, Quantity, Status, Origin,
    CatalogReference, VisualReference, CostEntry, Resource, convert,
)
from src.main.controllers.tree_catalog import TreeCatalogController
from src.main.repositories.json_repository import JsonRepository
from src.main.utils.tree_property_commands import EditTreeNodeCommand
from src.main.utils.tree_commands import TreeEditSession
from src.main.utils.image_handler import ImageHandler
from src.main.views.tree_forms import MaterialForm, CatalogPicker, QuantityForm
from src.tests.test_tree_editor import editor, tk_root, install_tree
from src.main.examples.cable import cable_tree


def panel_for(editor, node_id, tmp_path):
    root, controller, view = install_tree(editor, cable_tree())
    controller._catalog = TreeCatalogController(JsonRepository(str(tmp_path/"catalog.json")))
    controller.navigate_to_shape(node_id)
    root.update()
    return root, controller, view.properties_panel


def collection(panel, tab, name):
    return panel.sections[tab].editors[name][0]


def test_artifact_properties_are_temporary_until_apply_and_preserve_identity(editor, tmp_path):
    root, controller, panel = panel_for(editor, "a-cable", tmp_path)
    node = controller.tree.node("a-cable")
    before = deepcopy(node)
    panel.name.set("Cable assembly")
    panel.sections["General"].fields["artifact_type_id"].set("cable-type")
    assert node == before
    panel.apply()
    assert node.name == "Cable assembly"
    assert node.artifact_type_id == "cable-type" and node.id == before.id
    controller.undo()
    assert node == before
    controller.redo()
    assert node.name == "Cable assembly"


def test_unknown_zero_and_not_applicable_measurements(editor, tmp_path):
    root, controller, panel = panel_for(editor, "a-cable", tmp_path)
    field = panel.sections["Mass"].editors["mass"][0]
    assert field.vars["value"].get() == ""
    field.vars["value"].set("0")
    field.vars["status"].set("measured")
    field.vars["unit"].set("kg")
    panel.apply()
    assert controller.tree.node("a-cable").mass.value == 0
    controller.undo()
    assert controller.tree.node("a-cable").mass.value is None
    assert Quantity(status=Status.NOT_APPLICABLE).value is None
    assert convert(1, "kWh/kg", "kWh/t") == 1000


def test_invalid_mass_does_not_modify_node_or_history(editor, tmp_path):
    _, controller, panel = panel_for(editor, "a-cable", tmp_path)
    before = controller.tree.to_dict()
    history = len(controller.session.history.history)
    field = panel.sections["Mass"].editors["mass"][0]
    field.vars["value"].set("-2")
    field.vars["status"].set("estimated")
    panel.apply()
    assert controller.tree.to_dict() == before
    assert len(controller.session.history.history) == history
    assert str(controller.view.status_label.cget("foreground")) == "red"


def test_same_material_portions_are_distinct_and_undoable(editor, tmp_path):
    _, controller, panel = panel_for(editor, "a-cable", tmp_path)
    original_count = len(controller.tree.node("a-cable").materials)
    table = collection(panel, "Materials", "materials")
    material = MaterialEntry(name="PVC internal insulation")
    with patch.object(table, "edit_record", return_value=material):
        table.add()
    table = collection(panel, "Materials", "materials")
    table.table.selection_set(str(len(table.records)-1))
    table.duplicate()
    entries = controller.tree.node("a-cable").materials
    assert len(entries) == original_count+2 and entries[-1].id != entries[-2].id
    assert all(entry.mass.value is None for entry in entries)
    controller.undo()
    assert len(controller.tree.node("a-cable").materials) == original_count+1
    table = collection(panel, "Materials", "materials")
    table.table.selection_set("0")
    table.remove()
    assert len(controller.tree.node("a-cable").materials) == original_count


def test_instruction_add_edit_duplicate_reorder_remove_and_undo(editor, tmp_path):
    _, controller, panel = panel_for(editor, "P0", tmp_path)
    original_nodes = len(controller.tree.artifacts)+len(controller.tree.processes)
    table = collection(panel, "Instructions", "instructions")
    instruction = Instruction(text="Inspect the cable", notes="Source note", repetitions=2,
                              tools=[CatalogReference(name="Caliper")])
    with patch.object(table, "edit_record", return_value=instruction):
        table.add()
    table = collection(panel, "Instructions", "instructions")
    table.table.selection_set("3")
    table.duplicate()
    assert len(controller.tree.node("P0").instructions) == 5
    assert controller.tree.node("P0").instructions[3].id != controller.tree.node("P0").instructions[4].id
    table = collection(panel, "Instructions", "instructions")
    table.table.selection_set("4")
    table.move(-1)
    assert controller.tree.node("P0").instructions[3].text == "Inspect the cable"
    controller.undo()
    table = collection(panel, "Instructions", "instructions")
    table.table.selection_set("4")
    edited = deepcopy(table.records[4])
    edited.text = "Updated instruction"
    with patch.object(table, "edit_record", return_value=edited):
        table.edit()
    assert controller.tree.node("P0").instructions[4].text == "Updated instruction"
    table = collection(panel, "Instructions", "instructions")
    table.table.selection_set("4")
    table.remove()
    assert len(controller.tree.node("P0").instructions) == 4
    controller.undo()
    assert len(controller.tree.node("P0").instructions) == 5
    assert len(controller.tree.artifacts)+len(controller.tree.processes) == original_nodes


def test_process_engineering_sections_and_source_costs_remain_optional(editor, tmp_path):
    _, controller, panel = panel_for(editor, "P2", tmp_path)
    assert set(panel.sections) == {"General", "Instructions", "Resources", "Analysis", "Time", "Safety", "Costs", "Impact", "Errors"}
    before = deepcopy(controller.tree.node("P2"))
    panel.name.set("Motorized sheath stripping")
    panel.apply()
    node = controller.tree.node("P2")
    assert node.costs == before.costs
    assert node.mass_losses is None
    assert node.costs[0].amount.value == 415
    assert node.energy == before.energy


def test_catalog_hierarchy_and_new_tool_refresh(editor, tmp_path):
    root, controller, panel = panel_for(editor, "a-cable", tmp_path)
    category = controller.create_catalog("category", "Test polymer family")
    sub = controller.create_catalog("subcategory", "Thermoplastic", category_id=category)
    controller.create_catalog("type", "PVC grade", category_id=category, subcategory_id=sub)
    form = MaterialForm(panel, MaterialEntry(name="PVC"), controller)
    form.vars["category"].set("Test polymer family")
    form.hierarchy_changed("category")
    assert "Thermoplastic" in form.combos["subcategory"].cget("values")
    form.vars["subcategory"].set("Thermoplastic")
    form.hierarchy_changed("subcategory")
    assert "PVC grade" in form.combos["material_type"].cget("values")
    picker = CatalogPicker(panel, CatalogReference(), controller)
    controller.create_catalog("tool", "New insulated stripping tool")
    picker.refresh()
    assert "New insulated stripping tool" in picker.combo.cget("values")
    picker.var.set("New insulated stripping tool")
    assert picker.collect().catalog_id is not None
    assert JsonRepository(str(tmp_path/"catalog.json")).get_all_tools()


def test_image_attachment_uses_existing_handler_and_undo_preserves_instruction(editor, tmp_path):
    _, controller, panel = panel_for(editor, "P0", tmp_path)
    image = tmp_path/"photo.png"
    Image.new("RGB", (40, 30), "orange").save(image)
    handler = ImageHandler(str(tmp_path/"managed"))
    with patch("src.main.utils.image_handler.get_image_handler", return_value=handler):
        reference = controller.prepare_image(str(image))
        assert controller.image_path(reference).is_file()
    node = deepcopy(controller.tree.node("P0"))
    node.visuals = [VisualReference(reference)]
    node.instructions[0].visuals = [VisualReference(reference, "drawing")]
    before = deepcopy(controller.tree.node("P0"))
    assert controller.apply_node_properties("P0", node)
    assert controller.tree.node("P0").instructions[0].visuals
    controller.undo()
    assert controller.tree.node("P0") == before


def test_selecting_loading_and_connection_selection_never_mutate_properties(editor, tmp_path):
    root, controller, panel = panel_for(editor, "P0", tmp_path)
    before = controller.tree.to_dict()
    controller.navigate_to_shape("a-cable")
    controller.navigate_to_shape("P0")
    panel.collect()
    controller.selected_nodes.clear()
    controller.selected_edges = {controller.tree.connections[0].id}
    controller.refresh()
    root.update()
    assert panel.node_id is None and not panel.form.winfo_ismapped()
    assert controller.tree.to_dict() == before


def test_failed_identity_or_instruction_edits_are_atomic():
    from src.main.domain import SeparationTree
    tree = SeparationTree(processes=[Process(id="p", name="Process")])
    session = TreeEditSession(tree)
    candidate = deepcopy(tree.processes[0])
    candidate.id = "changed"
    with pytest.raises(ValueError):
        session.history.execute(EditTreeNodeCommand(session, "p", candidate))
    assert not session.history.history and not session.modified


def test_property_edit_roundtrip_preserves_structured_costs_and_notes():
    from src.main.domain import SeparationTree
    tree = SeparationTree(processes=[Process(id="p", name="P")])
    session = TreeEditSession(tree)
    candidate = deepcopy(tree.processes[0])
    candidate.instructions = [Instruction(text="Repeat", notes="Technical note")]
    candidate.energy = [Quantity(value=2, unit="kWh/kg", status=Status.ESTIMATED)]
    candidate.costs = [CostEntry(category="ordinary maintenance", amount=Quantity(
        value=15, unit="EUR/t", status=Status.ESTIMATED, source="Reference",
        calculation_basis="Reported per tonne", origin=Origin.REPORTED))]
    session.history.execute(EditTreeNodeCommand(session, "p", candidate))
    assert SeparationTree.from_dict(tree.to_dict()) == tree
    session.history.undo()
    assert tree.processes[0].instructions == []
