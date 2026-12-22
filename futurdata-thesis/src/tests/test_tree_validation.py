"""Shared graph foundation and atomic command integration for the new domain."""
import ast
import copy
from dataclasses import FrozenInstanceError
from pathlib import Path
import subprocess
import sys

import pytest

from src.main.domain import Artifact, Instruction, Process, SeparationTree, TreeConnection
from src.main.domain.graph import GraphQueryError, TreeQueries
from src.main.services.tree_validation import (
    ConnectionValidationError, IssueKind, validate_connection, validate_tree,
)
from src.main.utils.commands import CommandHistory
from src.main.utils.tree_commands import (
    AddTreeConnectionCommand, RemoveTreeConnectionCommand, TreeEditSession,
)
from src.tests.cable_fixture import cable_tree


def simple_tree():
    return SeparationTree(
        artifacts=[Artifact(id="root"), Artifact(id="output"), Artifact(id="spare")],
        processes=[Process(id="process"), Process(id="other")],
    )


def codes(result):
    return {issue.code for issue in result.issues}


@pytest.mark.parametrize("source,target,relationship", [
    ("root", "process", "OR"), ("process", "output", "AND"),
])
def test_valid_connection_and_derived_semantics_without_mutation(source, target, relationship):
    tree = simple_tree()
    edge = TreeConnection(source, target)
    before = copy.deepcopy(tree)
    result = validate_connection(tree, edge)
    assert result.valid and not result.complete and result.scope == "connection"
    assert tree.relationship(edge) == relationship
    assert tree == before


@pytest.mark.parametrize("source,target,code", [
    ("root", "output", "same_type_connection"),
    ("process", "other", "same_type_connection"),
    ("root", "root", "self_connection"),
    ("missing", "process", "missing_endpoint"),
    ("root", "missing", "missing_endpoint"),
    ("", "process", "missing_endpoint"),
])
def test_rejected_edge_has_structured_issue_without_mutation(source, target, code):
    tree = simple_tree()
    edge = TreeConnection(source, target, id="candidate")
    before = copy.deepcopy(tree)
    result = validate_connection(tree, edge)
    assert not result.valid and code in codes(result)
    assert tree == before
    for issue in result.issues:
        assert issue.code and issue.message
        assert isinstance(issue.node_ids, tuple)
        assert issue.connection_ids == ("candidate",)


@pytest.mark.parametrize("new_edge,code", [
    (TreeConnection("root", "process", id="new"), "duplicate_connection"),
    (TreeConnection("spare", "process", id="new"), "multiple_process_inputs"),
    (TreeConnection("root", "other", id="existing"), "duplicate_connection_id"),
    (TreeConnection("root", "other", id=""), "invalid_connection_id"),
])
def test_connection_conflicts(new_edge, code):
    tree = simple_tree()
    tree.connections.append(TreeConnection("root", "process", id="existing"))
    assert code in codes(validate_connection(tree, new_edge))


def test_multiple_artifact_producers_rejected_even_for_identical_types():
    tree = simple_tree()
    tree.connections.append(TreeConnection("process", "output"))
    result = validate_connection(tree, TreeConnection("other", "output"))
    assert "multiple_artifact_producers" in codes(result)


def test_cycle_closure_is_rejected_before_it_can_remove_the_root():
    tree = SeparationTree(
        artifacts=[Artifact(id="a"), Artifact(id="b")],
        processes=[Process(id="p"), Process(id="q")],
        connections=[TreeConnection("a", "p"), TreeConnection("p", "b"), TreeConnection("b", "q")],
    )
    before = copy.deepcopy(tree)
    result = validate_connection(tree, TreeConnection("q", "a"))
    assert codes(result) == {"cycle"}
    assert tree == before


@pytest.mark.parametrize("factory", [
    lambda: SeparationTree(),
    lambda: SeparationTree(artifacts=[Artifact(id="a"), Artifact(id="b")]),
    lambda: SeparationTree(processes=[Process(id="p")]),
    lambda: SeparationTree(artifacts=[Artifact(id="a")], processes=[Process(id="p")]),
    lambda: SeparationTree(artifacts=[Artifact(id="a")], processes=[Process(id="p")],
                           connections=[TreeConnection("a", "p")]),
])
def test_incomplete_drafts_are_editable_but_not_completed_trees(factory):
    tree = factory()
    draft = validate_tree(tree)
    complete = validate_tree(tree, completed=True)
    assert draft.valid and draft.structurally_valid
    assert draft.incompleteness and not draft.complete
    assert not complete.valid and not complete.complete
    assert all(issue.kind == IssueKind.INCOMPLETE for issue in draft.issues)
    assert SeparationTree.from_dict(tree.to_dict()) == tree


def test_isolated_artifact_is_valid_root_and_terminal():
    tree = SeparationTree(artifacts=[Artifact(id="only")])
    result = validate_tree(tree, completed=True)
    assert result.valid and result.complete
    queries = TreeQueries(tree)
    assert queries.root_candidates() == (tree.artifacts[0],)
    assert queries.artifact_role("only") == "root"
    assert queries.is_terminal("only")
    assert queries.terminal_artifacts() == (tree.artifacts[0],)


@pytest.mark.parametrize("defect,expected", [
    ("duplicate_node", "duplicate_node_id"),
    ("cross_type_id", "duplicate_node_id"),
    ("duplicate_connection_id", "duplicate_connection_id"),
    ("duplicate_pair", "duplicate_connection"),
    ("same_type", "same_type_connection"),
    ("self", "self_connection"),
    ("dangling", "missing_endpoint"),
    ("two_inputs", "multiple_process_inputs"),
    ("two_producers", "multiple_artifact_producers"),
    ("cycle", "cycle"),
    ("bad_node_id", "invalid_node_id"),
    ("bad_connection_id", "invalid_connection_id"),
    ("bad_endpoint", "missing_endpoint"),
    ("legacy_edge", "invalid_connection_type"),
    ("wrong_collection", "invalid_node_type"),
    ("duplicate_instruction", "duplicate_instruction_id"),
])
def test_whole_tree_detects_corrupt_or_imported_structure(defect, expected):
    tree = cable_tree()
    if defect == "duplicate_node":
        tree.artifacts.append(copy.deepcopy(tree.artifacts[0]))
    elif defect == "cross_type_id":
        tree.processes.append(Process(id="a-cable"))
    elif defect == "duplicate_connection_id":
        edge = tree.connections[-1]
        tree.connections[-1] = TreeConnection(edge.source, edge.target, tree.connections[0].id)
    elif defect == "duplicate_pair":
        tree.connections.append(TreeConnection("a-cable", "P0"))
    elif defect == "same_type":
        tree.connections.append(TreeConnection("P1-sheath", "P2-sheath"))
    elif defect == "self":
        tree.connections.append(TreeConnection("P0", "P0"))
    elif defect == "dangling":
        tree.connections.append(TreeConnection("a-cable", "missing"))
    elif defect == "two_inputs":
        tree.connections.append(TreeConnection("P1-sheath", "P0"))
    elif defect == "two_producers":
        tree.connections.append(TreeConnection("P1", "P0-sheath"))
    elif defect == "cycle":
        tree.connections.append(TreeConnection("P0", "a-cable"))
    elif defect == "bad_node_id":
        tree.artifacts[0].id = ""
    elif defect == "bad_connection_id":
        edge = tree.connections[0]
        tree.connections[0] = TreeConnection(edge.source, edge.target, "")
    elif defect == "bad_endpoint":
        tree.connections.append(TreeConnection([], "P0"))
    elif defect == "legacy_edge":
        tree.connections.append({"type": "arrow"})
    elif defect == "wrong_collection":
        tree.processes.append(Artifact(id="wrong"))
    elif defect == "duplicate_instruction":
        tree.processes[1].instructions.append(Instruction(id="P0-A1"))
    before = copy.deepcopy(tree)
    result = validate_tree(tree, completed=True)
    assert not result.valid and not result.structurally_valid
    assert expected in codes(result)
    assert tree == before


def test_disconnected_cycle_and_its_descendant_are_reported_without_hanging():
    tree = SeparationTree(
        artifacts=[Artifact(id="root"), Artifact(id="a"), Artifact(id="leaf")],
        processes=[Process(id="p")],
        connections=[TreeConnection("a", "p"), TreeConnection("p", "a"),
                     TreeConnection("p", "leaf")],
    )
    result = validate_tree(tree, completed=True)
    assert {"cycle", "disconnected_nodes"} <= codes(result)
    issue = next(issue for issue in result.issues if issue.code == "cycle")
    assert set(issue.node_ids) == {"a", "p"}
    queries = TreeQueries(tree)
    assert queries.disconnected_nodes() == ("a", "leaf", "p")
    assert queries.descendants("a") == ("p", "leaf")
    assert queries.ancestors("a") == ("p",)


def test_full_uc1_is_a_completed_tree_with_canonical_or_and_connections():
    tree = cable_tree()
    assert tree.node("a-cable").name == "H05VV-F 3G1.0 mm² three-core cable"
    assert validate_tree(tree, completed=True).valid
    queries = TreeQueries(tree)
    assert [node.id for node in queries.root_candidates()] == ["a-cable"]
    assert [node.code for node in queries.alternative_processes("a-cable")] == ["P0", "P1", "P2", "P3"]
    output_ids = []
    for process in tree.processes:
        assert queries.input_artifact(process.id) is not None
        outputs = queries.joint_outputs(process.id)
        assert outputs
        output_ids.extend(output.id for output in outputs)
    assert len(output_ids) == len(set(output_ids))
    assert queries.producing_process("a-cable") is None
    assert queries.producing_process("P0-sheath").id == "P0"
    assert queries.artifact_role("P0-conductors") == "intermediate"
    assert queries.artifact_role("P0-sheath") == "terminal"
    assert queries.input_artifact("P0").id == "a-cable"
    assert not queries.disconnected_nodes()
    assert set(queries.reachable_nodes()) == {node.id for node in [*tree.artifacts, *tree.processes]}


def test_uc1_nested_or_and_marker_descriptors_have_no_geometry():
    tree = cable_tree()
    queries = TreeQueries(tree)
    nested = queries.branching("P0-conductors")
    assert nested.relationship == "OR" and nested.show_marker
    assert len(nested.target_ids) == 2
    joint = queries.branching("p-illustrative-inner")
    assert joint.relationship == "AND" and joint.show_marker
    assert len(joint.target_ids) == 2
    assert queries.branching("P3").relationship == "AND"
    assert not queries.branching("P3").show_marker
    assert queries.branching("P3-mixed").relationship == "OR"
    assert not queries.branching("P3-mixed").show_marker
    assert {marker.source_id for marker in queries.branching_markers()} >= {"a-cable", "P0", "P0-conductors"}
    assert set(vars(nested)) == {"source_id", "relationship", "target_ids", "connection_ids"}


def test_queries_are_read_only_live_and_do_not_pick_ambiguous_roots():
    tree = cable_tree()
    queries = TreeQueries(tree)
    before = copy.deepcopy(tree)
    queries.ancestors("a-illustrative-residue")
    queries.descendants("a-cable")
    queries.branching_markers()
    queries.terminal_artifacts()
    assert tree == before
    tree.connections = [edge for edge in tree.connections if edge.source != "P0-conductors"]
    assert queries.artifact_role("P0-conductors") == "terminal"
    assert not queries.branching("P0-conductors").show_marker
    # Orphaned Processes are disconnected, not new Artifact root candidates.
    assert "p-illustrative-inner" in queries.disconnected_nodes()
    tree.artifacts.append(Artifact(id="provisional-root"))
    with pytest.raises(GraphQueryError, match="Specify a root"):
        queries.reachable_nodes()
    assert "p-illustrative-inner" in queries.disconnected_nodes("a-cable")


@pytest.mark.parametrize("method,node_id", [
    ("input_artifact", "a-cable"), ("producing_process", "P0"),
    ("alternative_processes", "P0"), ("joint_outputs", "a-cable"),
    ("artifact_role", "P0"), ("is_terminal", "P0"), ("descendants", "missing"),
])
def test_typed_queries_reject_wrong_node_kinds(method, node_id):
    with pytest.raises(GraphQueryError):
        getattr(TreeQueries(cable_tree()), method)(node_id)


def test_queries_do_not_guess_multiple_parents_or_identity_collisions():
    tree = cable_tree()
    queries = TreeQueries(tree)
    tree.connections.append(TreeConnection("P1-sheath", "P0"))
    with pytest.raises(GraphQueryError, match="multiple inputs"):
        queries.input_artifact("P0")
    tree.connections.append(TreeConnection("P1", "P0-sheath"))
    with pytest.raises(GraphQueryError, match="multiple producers"):
        queries.producing_process("P0-sheath")
    tree.artifacts.append(Artifact(id="a-cable"))
    with pytest.raises(GraphQueryError, match="unique"):
        queries.root_candidates()


def test_deep_alternating_tree_uses_iterative_validation_and_traversal():
    depth = 2200
    tree = SeparationTree(artifacts=[Artifact(id=f"a{i}") for i in range(depth + 1)],
                          processes=[Process(id=f"p{i}") for i in range(depth)])
    tree.connections = [edge for i in range(depth) for edge in (
        TreeConnection(f"a{i}", f"p{i}", id=f"in{i}"),
        TreeConnection(f"p{i}", f"a{i+1}", id=f"out{i}"),
    )]
    assert validate_tree(tree, completed=True).valid
    queries = TreeQueries(tree)
    assert len(queries.descendants("a0")) == depth * 2
    assert len(queries.ancestors(f"a{depth}")) == depth * 2
    assert not queries.disconnected_nodes()
    result = validate_connection(tree, TreeConnection(f"p{depth-1}", "a0"))
    assert "cycle" in codes(result)


@pytest.mark.parametrize("modified", [False, True])
def test_invalid_operations_preserve_all_state_and_redo_tail(modified):
    tree = simple_tree()
    session = TreeEditSession(tree, modified=modified)
    assert session.connect("root", "process").valid
    session.history.undo()
    before = copy.deepcopy(tree)
    history_before = list(session.history.history), session.history.current_index
    dirty = session.modified
    result = session.connect("root", "output")
    assert not result.valid
    assert tree == before and session.modified == dirty
    assert (session.history.history, session.history.current_index) == history_before
    assert session.history.can_redo()
    assert session.history.redo()
    assert tree.connections[0].source == "root"


def test_direct_command_revalidates_and_raises_structured_result_before_history_change():
    tree = simple_tree()
    session = TreeEditSession(tree)
    command = AddTreeConnectionCommand(session, TreeConnection("root", "output"))
    before = copy.deepcopy(tree)
    with pytest.raises(ConnectionValidationError) as error:
        session.history.execute(command)
    assert "same_type_connection" in codes(error.value.result)
    assert tree == before and not session.modified
    assert session.history.current_index == -1 and not session.history.history


def test_rejected_redo_preserves_history_pointer_domain_and_dirty_flag():
    session = TreeEditSession(simple_tree())
    assert session.connect("root", "process", connection_id="first").valid
    session.history.undo()
    # Simulate externally changed state; redo must check again.
    session.tree.connections.append(TreeConnection("spare", "process", id="external"))
    before = copy.deepcopy(session.tree)
    with pytest.raises(ConnectionValidationError):
        session.history.redo()
    assert session.history.current_index == -1
    assert session.history.can_redo()
    assert session.tree == before and not session.modified


def test_delete_undo_redo_updates_live_roles_and_markers_without_node_mutation():
    tree = cable_tree()
    session, queries = TreeEditSession(tree), TreeQueries(tree)
    before = tree.to_dict()
    assert queries.branching("P0-conductors").show_marker
    assert session.disconnect("nested-input").valid
    assert not queries.branching("P0-conductors").show_marker
    assert queries.artifact_role("P0-conductors") == "intermediate"
    assert session.disconnect("nested-alternative").valid
    assert queries.artifact_role("P0-conductors") == "terminal"
    assert session.history.undo()
    assert queries.artifact_role("P0-conductors") == "intermediate"
    assert session.history.undo()
    assert queries.branching("P0-conductors").show_marker
    assert tree.to_dict() == before and not session.modified
    assert session.history.redo()
    assert not queries.branching("P0-conductors").show_marker
    assert session.modified


def test_delete_undo_restores_connection_order_and_invalid_delete_is_noop():
    tree = cable_tree()
    session = TreeEditSession(tree)
    before = copy.deepcopy(tree)
    assert not session.disconnect("missing").valid
    assert not session.history.history and not session.modified
    command = RemoveTreeConnectionCommand(session, "input-P1")
    session.history.execute(command)
    session.history.undo()
    assert tree == before
    assert [edge.id for edge in tree.connections] == [edge.id for edge in before.connections]


def test_connection_identity_and_endpoints_are_immutable():
    edge = TreeConnection("a", "p")
    with pytest.raises(FrozenInstanceError):
        edge.id = "changed"
    with pytest.raises(FrozenInstanceError):
        edge.target = "changed"


def test_validation_rejects_bad_existing_tree_instead_of_extending_ambiguity():
    tree = cable_tree()
    tree.artifacts.append(Artifact(id="a-cable"))
    session = TreeEditSession(tree)
    before = copy.deepcopy(tree)
    assert not session.connect("P0", "P1-sheath").valid
    assert tree == before and not session.modified and not session.history.history


def test_services_and_queries_import_without_tkinter_or_repository_dependencies():
    root = Path(__file__).resolve().parents[2]
    script = """
import sys
from src.main.domain.graph import TreeQueries
from src.main.services.tree_validation import validate_tree
from src.main.utils.tree_commands import TreeEditSession
assert 'tkinter' not in sys.modules
assert not any('.repositories' in name for name in sys.modules)
"""
    result = subprocess.run([sys.executable, "-c", script], cwd=root,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    for relative in ("domain/graph.py", "services/tree_validation.py"):
        parsed = ast.parse((root / "src/main" / relative).read_text(encoding="utf-8"))
        for node in ast.walk(parsed):
            if isinstance(node, ast.ImportFrom):
                assert not any(word in (node.module or "").split(".")
                               for word in ("views", "repositories", "exporters", "tkinter"))


def test_and_marker_and_terminal_role_follow_deletion_undo_and_redo():
    tree = cable_tree()
    queries, session = TreeQueries(tree), TreeEditSession(tree)
    assert queries.branching("P1").show_marker
    assert session.disconnect("output-P1-sheath").valid
    assert not queries.branching("P1").show_marker
    assert queries.artifact_role("P1-sheath") == "root"
    assert not validate_tree(tree, completed=True).valid
    assert session.history.undo()
    assert queries.branching("P1").show_marker
    assert queries.artifact_role("P1-sheath") == "terminal"
    assert validate_tree(tree, completed=True).valid
    assert session.history.redo()
    assert not queries.branching("P1").show_marker


def test_rejected_undo_preserves_connection_list_history_and_dirty_state():
    tree = simple_tree()
    tree.connections.append(TreeConnection("root", "process", id="original"))
    session = TreeEditSession(tree)
    assert session.disconnect("original").valid
    tree.connections.append(TreeConnection("spare", "process", id="external"))
    before = copy.deepcopy(tree)
    with pytest.raises(ConnectionValidationError):
        session.history.undo()
    assert tree == before
    assert session.history.current_index == 0
    assert session.modified


def test_stale_command_checks_current_topology_at_execution():
    tree = simple_tree()
    session = TreeEditSession(tree)
    command = AddTreeConnectionCommand(session, TreeConnection("root", "process"))
    tree.connections.append(TreeConnection("spare", "process"))
    before = copy.deepcopy(tree)
    with pytest.raises(ConnectionValidationError):
        session.history.execute(command)
    assert tree == before and not session.modified
    assert not session.history.history


def test_rejected_commands_do_not_write_repository_data(tmp_path):
    from src.main.repositories.json_repository import JsonRepository
    path = tmp_path / "repository.json"
    repository = JsonRepository(str(path))
    original_records = repository.export_snapshot()
    original_bytes = path.read_bytes()
    session = TreeEditSession(simple_tree())
    assert not session.connect("root", "output").valid
    assert not session.disconnect("missing").valid
    assert path.read_bytes() == original_bytes
    assert repository.export_snapshot() == original_records


def test_uc1_known_composition_is_not_invented_material_mass_or_pure_shredded_outputs():
    tree = cable_tree()
    for process_id in ("P0", "P1", "P2"):
        conductors = tree.node(f"{process_id}-conductors")
        assert conductors.name == "Insulated copper conductors"
        assert {entry.name for entry in conductors.materials} == {"Copper", "PVC"}
        assert all(entry.mass.value is None for entry in conductors.materials)
    mixed = tree.node("P3-mixed")
    assert mixed.name == "Mixed shredded fraction"
    assert mixed.mass.value is None


def test_invalid_internal_instruction_identity_is_a_structured_error():
    process = Process(id="p", instructions=[Instruction(id="")])
    result = validate_tree(SeparationTree(processes=[process]))
    assert "invalid_instruction_id" in codes(result)
    process.instructions = ["not-an-instruction"]
    assert "invalid_instruction" in codes(validate_tree(SeparationTree(processes=[process])))


def test_invalid_connection_record_is_rejected_without_attribute_error():
    result = validate_connection(simple_tree(), {"source": "root", "target": "process"})
    assert codes(result) == {"invalid_connection_type"}
    assert not result.valid and not result.complete


def test_explicit_root_queries_support_forests_without_silently_selecting_one():
    tree = simple_tree()
    queries = TreeQueries(tree)
    assert {node.id for node in queries.root_candidates()} == {"root", "output", "spare"}
    assert queries.reachable_nodes("root") == ("root",)
    assert set(queries.disconnected_nodes("root")) == {"output", "spare", "process", "other"}
    with pytest.raises(GraphQueryError):
        queries.disconnected_nodes()
