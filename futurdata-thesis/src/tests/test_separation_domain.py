"""Phase-2 contracts: scientific values, occurrence identity, and UC1 topology."""
import ast
import copy
import json
from pathlib import Path

import pytest

from src.main.domain import (
    Artifact, CatalogReference, CostEntry, EnvironmentalData, Instruction,
    MassLoss, MaterialEntry, Origin, PathwaySelection, Process, Quantity,
    Resource, Safety, SeparationTree, Status, Timing, TreeConnection,
    VisualReference, Waste, convert,
)
from src.tests.cable_fixture import cable_tree


@pytest.mark.parametrize("source,target,value,result", [
    ("kg", "g", 2, 2000), ("t", "kg", 1, 1000),
    ("g", "t", 500000, 0.5), ("min", "s", 2, 120),
    ("h", "min", 2, 120), ("kWh", "Wh", 2, 2000),
    ("t/h", "kg/h", 10, 10000), ("EUR/t", "EUR/kg", 4365, 4.365),
    ("EUR/kg", "EUR/t", 1.06, 1060),
    ("kWh/t", "kWh/t", 12, 12), ("EUR/h", "EUR/h", 26, 26),
])
def test_compatible_units(source, target, value, result):
    assert convert(value, source, target) == pytest.approx(result)


@pytest.mark.parametrize("unit", [
    "g", "kg", "t", "s", "min", "h", "kg/h", "t/h", "Wh", "kWh",
    "kWh/t", "EUR", "EUR/h", "EUR/kg", "EUR/t",
])
def test_requested_units_preserve_unknown(unit):
    quantity = Quantity(unit=unit)
    assert quantity.value is None
    assert quantity.status == Status.UNKNOWN


@pytest.mark.parametrize("source,target", [
    ("kg", "s"), ("kWh/t", "kWh"), ("EUR/t", "EUR"), ("EUR/h", "EUR/kg"),
])
def test_rates_need_calculation_basis_not_unit_conversion(source, target):
    with pytest.raises(ValueError):
        convert(1, source, target)


@pytest.mark.parametrize("kwargs", [
    {"value": -1, "status": "estimated"},
    {"value": float("nan"), "status": "estimated"},
    {"value": float("inf"), "status": "measured"},
    {"value": True, "status": "measured"},
    {"value": 1},
    {"status": "measured"},
    {"uncertainty": -1},
    {"unit": "unsupported"},
])
def test_invalid_measurements_fail_explicitly(kwargs):
    with pytest.raises(ValueError):
        Quantity(**kwargs)


def test_zero_is_explicit_and_distinct_from_unknown():
    zero = Quantity(value=0, status=Status.MEASURED)
    assert zero.value == 0
    assert Quantity().value is None


@pytest.mark.parametrize("factory", [
    lambda: Artifact(mass=Quantity(unit="s")),
    lambda: MaterialEntry(mass=Quantity(unit="EUR")),
    lambda: Instruction(duration=Quantity(unit="g")),
    lambda: Timing(waiting=Quantity(unit="kg")),
    lambda: CostEntry(amount=Quantity(unit="g")),
    lambda: Process(productivity=[Quantity(unit="h")]),
    lambda: Process(energy=[Quantity(unit="kg")]),
    lambda: MassLoss(mass=Quantity(unit="s")),
    lambda: Waste(mass=Quantity(unit="EUR")),
])
def test_field_dimensions_are_checked(factory):
    with pytest.raises(ValueError):
        factory()


def test_occurrences_are_distinct_even_with_same_classification():
    first = Artifact(name="Steel", artifact_type_id="steel-fraction")
    second = Artifact(name="Steel", artifact_type_id="steel-fraction")
    assert first.id != second.id
    first.materials.append(MaterialEntry(name="Steel"))
    first.extensions["note"] = "One occurrence"
    assert not second.materials
    assert not second.extensions


def test_material_composition_does_not_assign_unknown_mass():
    artifact = Artifact(materials=[MaterialEntry(name="Copper"), MaterialEntry(name="PVC")])
    assert len(artifact.materials) == 2
    assert all(material.mass.value is None for material in artifact.materials)
    assert artifact.unidentified_material_mass.value is None


def test_internal_instruction_order_and_copy_are_independent():
    process = Process(instructions=[Instruction(text="First"), Instruction(text="Second")])
    tree = SeparationTree(processes=[process])
    assert not tree.artifacts and not tree.connections
    process.instructions.reverse()
    restored = SeparationTree.from_dict(json.loads(json.dumps(tree.to_dict())))
    assert [item.text for item in restored.processes[0].instructions] == ["Second", "First"]
    restored.processes[0].instructions[0].tools.append(CatalogReference(name="Tool"))
    assert not process.instructions[0].tools


def test_unknown_loss_record_differs_from_explicit_no_losses():
    assert Process().mass_losses is None
    tree = SeparationTree(processes=[Process(mass_losses=[])])
    assert SeparationTree.from_dict(tree.to_dict()).processes[0].mass_losses == []


def test_full_structured_data_round_trip_preserves_values_assets_and_extensions():
    tree = cable_tree()
    process = tree.processes[0]
    process.instructions[0].visuals = [VisualReference("images/tool.png", "drawing")]
    process.instructions[0].duration = Quantity(
        value=10, unit="s", status=Status.ESTIMATED, uncertainty=2,
        method="Timing estimate", origin=Origin.CALCULATED,
        source="experiment", calculation_basis="One repetition",
    )
    process.instructions[0].tools = [CatalogReference(name="Stripper", catalog_id="tool-1")]
    process.resources = [Resource(reference=CatalogReference(name="Bench"))]
    process.energy = [Quantity(value=0, unit="Wh", status=Status.ESTIMATED)]
    process.safety = Safety(preconditions=["Reference precondition"], ppe=["Reference PPE"])
    process.environment = EnvironmentalData(
        emissions=[Quantity(unit="kg")], waste=[Waste(name="Unknown residue")]
    )
    process.mass_losses = [MassLoss(name="Unmeasured residue")]
    process.extensions = {"legacy": {"field": ["retain"]}}
    tree.catalogs = {"tools": [{"id": "tool-1", "name": "Stripper"}]}
    tree.pathways = [PathwaySelection(name="Manual", choices={"a-cable": "P0"})]
    payload = json.loads(json.dumps(tree.to_dict(), allow_nan=False))
    restored = SeparationTree.from_dict(payload)
    assert restored == tree
    payload["processes"][0]["extensions"]["legacy"]["field"].append("changed")
    assert restored.processes[0].extensions == {"legacy": {"field": ["retain"]}}
    assert process.costs[0].amount.value == 4365
    assert process.costs[0].amount.origin == Origin.REPORTED


@pytest.mark.parametrize("payload", [
    {}, {"schema_version": "3.0"}, {"format": "ariadne.separation-tree", "schema_version": "4.0"},
])
def test_legacy_and_future_contracts_are_not_silently_accepted(payload):
    with pytest.raises(ValueError):
        SeparationTree.from_dict(payload)


def test_unknown_fields_and_wrong_types_are_not_silently_discarded():
    payload = SeparationTree(artifacts=[Artifact()]).to_dict()
    payload["artifacts"][0]["typo_mass"] = 20
    with pytest.raises(ValueError, match="Unknown fields"):
        SeparationTree.from_dict(payload)
    del payload["artifacts"][0]["typo_mass"]
    payload["artifacts"][0]["name"] = None
    with pytest.raises(ValueError):
        SeparationTree.from_dict(payload)


def test_cable_has_four_or_alternatives_and_distinct_and_outputs():
    tree = cable_tree()
    assert tree.outgoing("a-cable") == ["P0", "P1", "P2", "P3"]
    assert all(tree.relationship(edge) == "OR" for edge in tree.connections if edge.source == "a-cable")
    outputs = []
    for process_id in ("P0", "P1", "P2"):
        children = tree.outgoing(process_id)
        assert len(children) == 2
        outputs.extend(children)
        assert all(tree.incoming(child) == [process_id] for child in children)
        assert all(tree.relationship(edge) == "AND" for edge in tree.connections if edge.source == process_id)
    assert len(set(outputs)) == 6
    assert [tree.node(child).name for child in tree.outgoing("P3")] == ["Mixed shredded fraction"]
    assert tree.artifact_role("a-cable") == "root"
    assert tree.artifact_role("P0-conductors") == "intermediate"
    assert tree.artifact_role("P3-mixed") == "terminal"


def test_cable_keeps_reported_estimates_and_uncertainty_about_scan():
    tree = cable_tree()
    for process_id, throughput, unit, cost in [
        ("P0", 6, "kg/h", 4365), ("P1", 25, "kg/h", 1060),
        ("P2", 80, "kg/h", 415), ("P3", 10, "t/h", 18),
    ]:
        process = tree.node(process_id)
        assert process.productivity[0].value == throughput
        assert process.productivity[0].unit == unit
        assert process.costs[0].amount.value == cost
        assert process.costs[0].amount.unit == "EUR/t"
        assert process.costs[0].amount.status == Status.ESTIMATED
        assert process.costs[0].amount.source == "UCI Cavo Tripolare.pdf"
    assert tree.provenance["uncertainty"]
    assert tree.node("p-illustrative-inner").extensions["illustrative"]
    assert all(artifact.mass.value is None for artifact in tree.artifacts)


def test_topology_queries_do_not_mutate_domain_and_roles_follow_edges():
    tree = cable_tree()
    before = copy.deepcopy(tree)
    for artifact in tree.artifacts:
        tree.artifact_role(artifact.id)
        tree.is_terminal(artifact.id)
    for edge in tree.connections:
        tree.relationship(edge)
    assert tree == before
    tree.connections = [edge for edge in tree.connections if edge.source != "P0-conductors"]
    assert tree.artifact_role("P0-conductors") == "terminal"


def test_standalone_artifact_can_be_both_root_and_terminal():
    artifact = Artifact()
    tree = SeparationTree(artifacts=[artifact])
    assert tree.artifact_role(artifact.id) == "root"
    assert tree.is_terminal(artifact.id)


def test_invalid_semantics_are_not_guessed_and_drafts_remain_representable():
    first, second = Artifact(), Artifact()
    edge = TreeConnection(source=first.id, target=second.id)
    tree = SeparationTree(artifacts=[first, second], connections=[edge])
    with pytest.raises(ValueError, match="alternate"):
        tree.relationship(edge)
    assert SeparationTree.from_dict(tree.to_dict()) == tree


def test_domain_has_no_ui_legacy_repository_or_export_dependencies():
    root = Path(__file__).resolve().parents[1] / "main" / "domain"
    for path in root.glob("*.py"):
        parsed = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(parsed):
            if isinstance(node, ast.Import):
                imports = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                imports = [node.module or ""]
            else:
                continue
            assert not any(
                forbidden in name.split(".")
                for name in imports for forbidden in ("tkinter", "models", "repositories", "services", "views")
            )


def test_cable_has_explicitly_illustrative_nested_or_and_branches():
    tree = cable_tree()
    alternatives = tree.outgoing("P0-conductors")
    assert len(alternatives) == 2
    assert all(tree.node(node_id).extensions["illustrative"] for node_id in alternatives)
    assert len(tree.outgoing("p-illustrative-inner")) == 2
    for edge in tree.connections:
        if edge.source == "P0-conductors":
            assert tree.relationship(edge) == "OR"
        elif edge.source == "p-illustrative-inner":
            assert tree.relationship(edge) == "AND"
    recorded = set(tree.provenance["illustrative_nodes"])
    actual = {node.id for node in [*tree.artifacts, *tree.processes]
              if node.extensions.get("illustrative")}
    assert recorded == actual


def test_calculated_batch_result_coexists_with_reported_specific_cost():
    from src.main.domain import CalculationResult
    tree = cable_tree()
    process = tree.node("P0")
    original_cost = copy.deepcopy(process.costs[0])
    process.calculated_results.append(CalculationResult(
        metric="processing_cost",
        result=Quantity(value=4.365, unit="EUR", status=Status.ESTIMATED,
                        origin=Origin.CALCULATED,
                        calculation_basis="Reported 4365 EUR/t applied to 1 kg"),
        input_mass=Quantity(value=1, unit="kg", status=Status.MEASURED),
        assumptions="Only initial processing; not a complete recovery pathway",
    ))
    restored = SeparationTree.from_dict(tree.to_dict())
    assert restored.node("P0").costs[0] == original_cost
    assert restored.node("P0").calculated_results[0].result.value == 4.365
    with pytest.raises(ValueError, match="calculated origin"):
        CalculationResult(metric="cost", result=Quantity(unit="EUR"))
