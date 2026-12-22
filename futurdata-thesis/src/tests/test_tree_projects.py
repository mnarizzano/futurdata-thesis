"""Phase 6 portable persistence, migration, schema and integrity tests."""
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import patch
import zipfile

import pytest
from PIL import Image
from jsonschema import Draft202012Validator

from src.main.domain import (
    Artifact, Process, Instruction, MaterialEntry, CatalogReference, Quantity,
    Status, VisualReference, PathwaySelection, SeparationTree, TreeConnection,
)
from src.main.examples.cable import cable_tree
from src.main.repositories.tree_project_repository import (
    TreeProjectRepository, visual_references, portable_catalogs,
)
from src.main.services.tree_migration import migrate_legacy
from src.main.services.tree_schema import project_schema
from src.main.services.tree_validation import validate_tree


def legacy_payload(alternatives=False):
    shapes = [
        {"id": 1, "type": "component", "x": 100, "y": 100, "name": "Product",
         "node_type": "Root", "weight": 100, "weight_unit": "g", "material_id": 4},
        {"id": 2, "type": "diamond", "x": 100, "y": 300, "name": "Remove cover"},
        {"id": 4, "type": "component", "x": 100, "y": 500, "name": "Cover", "weight": 0},
        {"id": 6, "type": "action", "x": 350, "y": 300, "text": "Unscrew",
         "tools": "Phillips PH1", "image_path": "images/instruction.png"},
        {"id": 7, "type": "action", "x": 550, "y": 300, "step_description": "Lift the cover"},
    ]
    edges = [(1, 2), (2, 4), (2, 6), (6, 7)]
    if alternatives:
        shapes.extend([
            {"id": 3, "type": "diamond", "x": 500, "y": 300, "name": "Alternative"},
            {"id": 5, "type": "component", "x": 500, "y": 500, "name": "Other output"},
        ])
        edges += [(1, 3), (3, 5)]
    return {
        "metadata": {"version": "2.0"}, "diagram_id": "legacy-project",
        "shapes": shapes,
        "connections": [{"id": index+10, "from_id": a, "to_id": b} for index, (a, b) in enumerate(edges)],
        "catalogs": {"materials": [{"id": 4, "name": "Composite"}]},
    }


def test_full_json_roundtrip_preserves_all_structured_data_and_order(tmp_path):
    tree = cable_tree()
    tree.pathways = [PathwaySelection(id="manual", name="Manual", choices={"a-cable": "P0"})]
    tree.processes[0].instructions[0].notes = "Source note"
    path = tmp_path/"tree.json"
    repository = TreeProjectRepository(tmp_path/"cache")
    repository.save(tree, path)
    result = repository.load(path)
    assert result.tree.to_dict() == tree.to_dict()
    assert [item.id for item in result.tree.processes[0].instructions] == ["P0-A1", "P0-A2", "P0-A3"]
    assert len(result.tree.connections) == len(tree.connections)


def test_portable_zip_packages_only_referenced_deduplicated_assets(tmp_path):
    asset = tmp_path/"photo.png"
    Image.new("RGB", (50, 40), "blue").save(asset)
    Image.new("RGB", (20, 20), "red").save(tmp_path/"unreferenced.png")
    tree = cable_tree()
    tree.artifacts[0].visuals = [VisualReference(str(asset))]
    tree.processes[0].visuals = [VisualReference(str(asset), "drawing")]
    tree.processes[0].instructions[0].visuals = [VisualReference(str(asset))]
    original = tree.to_dict()
    archive = tmp_path/"project.zip"
    repository = TreeProjectRepository(tmp_path/"machine2")
    repository.save(tree, archive, asset_root=tmp_path)
    assert tree.to_dict() == original
    with zipfile.ZipFile(archive) as source:
        assets = [name for name in source.namelist() if name.startswith("assets/")]
        assert len(assets) == 1
        data = json.loads(source.read("diagram.json"))
        assert "asset_base_directory" not in data["metadata"]
        assert source.read(assets[0]) == asset.read_bytes()
    asset.unlink()
    loaded = repository.load(archive)
    for visual in visual_references(loaded.tree):
        assert not Path(visual.path).is_absolute()
        assert (loaded.asset_root/visual.path).is_file()
    assert loaded.tree.processes[0].instructions[0].visuals
    repository.save(loaded.tree, tmp_path/"second.zip", asset_root=loaded.asset_root)
    assert repository.load(tmp_path/"second.zip").tree == loaded.tree


def test_missing_asset_is_reported_without_losing_tree(tmp_path):
    tree = cable_tree()
    tree.artifacts[0].visuals = [VisualReference(str(tmp_path/"absent.png"))]
    repository = TreeProjectRepository(tmp_path/"cache")
    repository.save(tree, tmp_path/"missing.zip")
    assert repository.last_warnings
    result = repository.load(tmp_path/"missing.zip")
    assert result.warnings
    assert len(result.tree.artifacts) == len(tree.artifacts)
    assert result.tree.artifacts[0].visuals[0].path.startswith("assets/missing-")


def test_project_catalog_references_are_scoped_and_local_catalog_is_untouched(tmp_path):
    tree = cable_tree()
    tree.artifacts[0].materials = [MaterialEntry(name="Copper", catalog_id="1")]
    tree.processes[0].instructions[0].tools = [CatalogReference(name="Source tool", catalog_id="1")]
    original = tree.to_dict()
    candidate = portable_catalogs(tree)
    assert tree.to_dict() == original
    assert candidate.artifacts[0].materials[0].catalog_id == "project:materials:1"
    assert candidate.processes[0].instructions[0].tools[0].catalog_id == "project:tools:1"
    assert candidate.catalogs["tools"][0]["name"] == "Source tool"
    assert portable_catalogs(candidate).to_dict() == candidate.to_dict()


@pytest.mark.parametrize("filename", ["draft.json", "draft.zip"])
def test_incomplete_structural_drafts_remain_saveable(tmp_path, filename):
    tree = SeparationTree(processes=[Process(id="p", name="Unconnected")])
    repository = TreeProjectRepository(tmp_path/"cache")
    repository.save(tree, tmp_path/filename)
    result = repository.load(tmp_path/filename)
    assert validate_tree(result.tree).valid
    assert not validate_tree(result.tree, completed=True).valid


@pytest.mark.parametrize("filename", ["tree.json", "tree.zip"])
def test_failed_save_preserves_previous_project_bytes(tmp_path, filename):
    repository = TreeProjectRepository(tmp_path/"cache")
    path = tmp_path/filename
    repository.save(cable_tree(), path)
    original = path.read_bytes()
    changed = cable_tree()
    changed.artifacts[0].name = "Changed"
    with patch("os.replace", side_effect=OSError("Disk failure")):
        with pytest.raises(OSError):
            repository.save(changed, path)
    assert path.read_bytes() == original
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("payload", [
    "not-json", "[]", '{"schema_version":"99","format":"ariadne.separation-tree"}',
    '{"format":"unsupported","schema_version":"3.0"}', '{"format":"ariadne.separation-tree","schema_version":"3.0","zoom":NaN}',
])
def test_bad_json_or_version_is_clear_and_read_only(tmp_path, payload):
    path = tmp_path/"bad.json"
    path.write_text(payload)
    with pytest.raises(ValueError):
        TreeProjectRepository(tmp_path/"cache").load(path)
    assert path.read_text() == payload


def test_missing_optional_fields_receive_compatible_defaults(tmp_path):
    path = tmp_path/"minimal.json"
    path.write_text(json.dumps({
        "format": "ariadne.separation-tree", "schema_version": "3.0",
        "artifacts": [{"id": "root", "name": "Artifact"}],
    }))
    loaded = TreeProjectRepository().load(path).tree
    assert loaded.artifacts[0].mass.value is None
    assert loaded.artifacts[0].materials == []
    assert validate_tree(loaded, completed=True).valid


def test_legacy_migration_retains_instructions_images_tools_masses_and_ids():
    payload = legacy_payload()
    before = deepcopy(payload)
    result = migrate_legacy(payload)
    assert payload == before and not result.requires_review
    tree = result.tree
    assert tree.project_id == "legacy-project"
    assert [item.id for item in tree.processes[0].instructions] == ["6", "7"]
    assert tree.processes[0].instructions[0].tools[0].name == "Phillips PH1"
    assert tree.processes[0].instructions[0].visuals[0].path == "images/instruction.png"
    assert tree.node("1").mass.value == 100
    assert tree.node("1").mass.status == Status.UNKNOWN
    assert tree.node("4").mass.value == 0
    assert tree.node("1").materials[0].mass.value is None
    assert tree.provenance["legacy_document"] == payload
    assert "6" not in tree.presentation.nodes
    assert tree.connections[0].id == "10"
    assert validate_tree(tree, completed=True).valid


def test_ambiguous_sibling_operations_require_explicit_or_review():
    payload = legacy_payload(True)
    result = migrate_legacy(payload)
    assert result.requires_review
    assert "ambiguous_or" in {issue.code for issue in result.issues}
    reviewed = migrate_legacy(payload, approve_or=True)
    assert not reviewed.requires_review
    assert len(reviewed.tree.outgoing("1")) == 2


def test_instruction_branching_is_not_silently_sorted_even_after_or_approval():
    payload = legacy_payload()
    payload["connections"] = [edge for edge in payload["connections"]
                              if not (edge["from_id"] == 6 and edge["to_id"] == 7)]
    payload["connections"].append({"id": 99, "from_id": 2, "to_id": 7})
    result = migrate_legacy(payload, approve_or=True)
    assert result.requires_review
    assert "ambiguous_instruction_order" in {issue.code for issue in result.issues}


def test_outputs_from_owned_legacy_instructions_transfer_to_process():
    payload = legacy_payload()
    edge = next(edge for edge in payload["connections"] if edge["to_id"] == 4)
    edge["from_id"] = 7
    result = migrate_legacy(payload)
    assert not result.requires_review
    assert result.tree.outgoing("2") == ["4"]


def test_legacy_source_json_and_zip_are_never_overwritten(tmp_path):
    repository = TreeProjectRepository(tmp_path/"cache")
    source = tmp_path/"legacy.json"
    source.write_text(json.dumps(legacy_payload()))
    before = source.read_bytes()
    result = repository.load(source)
    assert result.migration is not None
    with pytest.raises(ValueError):
        repository.save(result.tree, source)
    assert source.read_bytes() == before
    archive = tmp_path/"legacy.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("diagram.json", before)
    original = archive.read_bytes()
    loaded = repository.load(archive)
    with pytest.raises(ValueError):
        repository.save(loaded.tree, archive)
    assert archive.read_bytes() == original


@pytest.mark.parametrize("member", ["../outside.png", "C:/outside.png", "..\\outside.png", "/outside.png"])
def test_archive_path_traversal_is_rejected(tmp_path, member):
    archive = tmp_path/"unsafe.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("diagram.json", json.dumps(cable_tree().to_dict()))
        handle.writestr(member, b"bad")
    with pytest.raises(ValueError):
        TreeProjectRepository(tmp_path/"cache").load(archive)
    assert not (tmp_path/"outside.png").exists()


def test_formal_schema_matches_full_canonical_example():
    schema = project_schema()
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(cable_tree().to_dict())
    bad = cable_tree().to_dict()
    bad["processes"][0]["tk_canvas_id"] = 123
    with pytest.raises(Exception):
        Draft202012Validator(schema).validate(bad)


def test_reported_unknown_status_requires_provenance_without_inventing_estimation():
    value = Quantity(value=12, unit="g", status=Status.UNKNOWN, source="Legacy record")
    assert value.status == Status.UNKNOWN and value.value == 12
    assert Quantity().value is None
    assert Quantity(status=Status.NOT_APPLICABLE).value is None
    with pytest.raises(ValueError):
        Quantity(value=12)


def test_normal_project_zip_reopens_with_properties_and_assets(tmp_path):
    from PIL import Image
    image = tmp_path/"photo.png"
    Image.new("RGB", (25, 30), "orange").save(image)
    tree = cable_tree()
    tree.processes[0].instructions[0].visuals = [VisualReference(str(image))]
    tree.artifacts[0].materials.append(MaterialEntry(name="Additional PVC portion"))
    archive = tmp_path/"portable.zip"
    repository = TreeProjectRepository(tmp_path/"cache")
    repository.save(tree, archive)
    loaded = repository.load(archive)
    assert loaded.tree.node("P0").instructions[0].visuals
    assert len(loaded.tree.node("a-cable").materials) == len(tree.node("a-cable").materials)
    assert loaded.tree.node("P2").costs[0].amount.value == 415
    assert loaded.tree.node("P2").costs[0].amount.status == Status.ESTIMATED


def test_bad_presentational_or_identity_data_is_rejected_before_save(tmp_path):
    tree = cable_tree()
    tree.presentation.nodes["a-cable"].x = "not-a-number"
    path = tmp_path/"bad.json"
    with pytest.raises(ValueError):
        TreeProjectRepository().save(tree, path)
    assert not path.exists()


def test_missing_asset_placeholder_and_original_reference_survive_resave(tmp_path):
    tree = cable_tree()
    original = str(tmp_path/"missing.png")
    tree.artifacts[0].visuals = [VisualReference(original)]
    repository = TreeProjectRepository(tmp_path/"cache")
    first = tmp_path/"first.zip"
    second = tmp_path/"second.zip"
    repository.save(tree, first)
    loaded = repository.load(first)
    before = loaded.tree.to_dict()
    repository.save(loaded.tree, second, asset_root=loaded.asset_root)
    restored = repository.load(second)
    assert restored.tree.to_dict() == before
    assert original in restored.tree.provenance["unresolved_assets"].values()


def test_new_local_catalog_id_cannot_overwrite_imported_definition():
    tree = cable_tree()
    tree.catalogs = {"tools": [{"id": "project:tools:1", "name": "Imported tool", "category": "Source"}]}
    tree.processes[0].instructions[0].tools = [
        CatalogReference(name="Imported tool", catalog_id="project:tools:1"),
        CatalogReference(name="Different local tool", catalog_id="1"),
    ]
    class Catalog:
        def get_all_tools(self):
            return [{"id": 1, "name": "Different local tool", "category": "Local"}]
        def get_all_materials(self):
            return []
        def get_all_colors(self):
            return []
    candidate = portable_catalogs(tree, Catalog())
    refs = candidate.processes[0].instructions[0].tools
    assert refs[0].catalog_id != refs[1].catalog_id
    by_id = {row["id"]: row for row in candidate.catalogs["tools"]}
    assert by_id[refs[0].catalog_id]["name"] == "Imported tool"
    assert by_id[refs[1].catalog_id]["name"] == "Different local tool"
    assert portable_catalogs(candidate, Catalog()).to_dict() == candidate.to_dict()
