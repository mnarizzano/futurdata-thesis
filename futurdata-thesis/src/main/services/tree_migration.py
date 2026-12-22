"""Non-destructive legacy conversion with explicit semantic review gates.

No file writes, node merging, invented remaining assemblies, or inferred material
masses. Original records remain in provenance/extensions for unresolved data.
"""

from copy import deepcopy
from dataclasses import dataclass

from ..domain import (
    Artifact,
    CatalogReference,
    Instruction,
    MaterialEntry,
    NodePresentation,
    Process,
    Quantity,
    SeparationTree,
    Status,
    TreeConnection,
    VisualReference,
)
from ..domain.values import new_id
from .tree_validation import validate_tree


@dataclass(frozen=True)
class MigrationIssue:
    code: str
    message: str
    node_ids: tuple[str, ...] = ()
    blocking: bool = True


@dataclass
class MigrationResult:
    tree: SeparationTree
    issues: tuple[MigrationIssue, ...]

    @property
    def requires_review(self):
        return any(issue.blocking for issue in self.issues)


def migrate_legacy(payload, *, source="Legacy project", approve_or=False):
    if not isinstance(payload, dict) or not isinstance(payload.get("shapes"), list):
        raise ValueError("Not a supported legacy diagram")
    metadata = payload.get("metadata") or {}
    if not isinstance(metadata, dict):
        raise ValueError("Legacy metadata must be an object")
    tree = SeparationTree(metadata=deepcopy(metadata))
    if payload.get("diagram_id"):
        tree.project_id = str(payload["diagram_id"])
    tree.provenance = {
        "migration_source": source,
        "legacy_document": deepcopy(payload),
        "migration_review": "approved OR alternatives" if approve_or else "pending",
    }
    repository = payload.get("repository") or {}
    catalogs = (
        payload.get("catalogs")
        or repository.get("catalogs")
        or {key: repository.get(key, []) for key in ("materials", "tools", "colors")}
    )
    tree.catalogs = deepcopy(catalogs) if isinstance(catalogs, dict) else {}
    issues, shapes = [], {}

    def issue(code, message, ids=(), blocking=True):
        issues.append(MigrationIssue(code, message, tuple(ids), blocking))

    for raw in payload["shapes"]:
        if not isinstance(raw, dict):
            issue("unsupported_record", "A legacy shape is not an object")
            continue
        if raw.get("type") == "arrow":
            continue
        identifier = str(raw["id"]) if raw.get("id") is not None else new_id()
        if identifier in shapes:
            issue(
                "duplicate_occurrence",
                "Legacy node identifiers are ambiguous",
                (identifier,),
            )
            continue
        shapes[identifier] = deepcopy(raw)
    edges, legacy_edges = [], {}
    for raw in payload.get("connections", []) + [
        item
        for item in payload["shapes"]
        if isinstance(item, dict) and item.get("type") == "arrow"
    ]:
        source_id = raw.get("from_shape_id", raw.get("from_id"))
        target_id = raw.get("to_shape_id", raw.get("to_id"))
        if source_id is None or target_id is None:
            issue("missing_endpoint", "A legacy connection has no attached endpoint")
            continue
        pair = str(source_id), str(target_id)
        if pair not in edges:
            edges.append(pair)
            legacy_edges[pair] = raw
    out = {key: [] for key in shapes}
    for source_id, target_id in edges:
        if source_id not in shapes or target_id not in shapes:
            issue(
                "missing_endpoint",
                "A legacy connection references an absent node",
                (source_id, target_id),
            )
            continue
        out[source_id].append(target_id)

    def quantity(raw, key, unit_key, default_unit):
        value = raw.get(key)
        unit = raw.get(unit_key) or default_unit
        if value is None or str(value).strip() == "":
            return Quantity(
                unit=unit if unit in ("g", "kg", "t", "s", "min", "h") else default_unit
            )
        try:
            number = float(value)
            status = (
                raw.get("measurement_status") or raw.get(key + "_status") or "unknown"
            )
            return Quantity(
                value=number,
                unit=unit,
                status=Status(status),
                source=source,
                method=raw.get("measurement_method")
                or "Legacy value; measurement status may be unrecorded",
            )
        except (ValueError, TypeError):
            issue(
                "measurement_review",
                f"Unparsed legacy {key} retained in original data",
                blocking=False,
            )
            return Quantity(unit=default_unit)

    def visuals(raw):
        path = raw.get("image_path") or raw.get("unresolved_image_path")
        return [VisualReference(str(path))] if path else []

    def tools(raw):
        value = raw.get("tools") or raw.get("tool_name") or ""
        names = (
            value
            if isinstance(value, list)
            else [name.strip() for name in str(value).split(",") if name.strip()]
        )
        return [
            CatalogReference(
                name=str(name),
                catalog_id=str(raw["tool_id"]) if raw.get("tool_id") else None,
            )
            for name in names
        ]

    for key, raw in shapes.items():
        data = {**raw.get("properties", {}), **raw}
        kind = data.get("type")
        if kind in ("component", "product"):
            artifact = Artifact(
                id=key,
                name=str(
                    data.get("name")
                    or data.get("component_name")
                    or data.get("text")
                    or "Artifact"
                ),
                mass=quantity(data, "weight", "weight_unit", "g"),
                visuals=visuals(data),
                brand=data.get("brand"),
                model=data.get("model"),
                extensions={"legacy": deepcopy(raw)},
            )
            if data.get("description"):
                artifact.extensions["description"] = data["description"]
            if data.get("quantity") is not None:
                try:
                    artifact.quantity = float(data["quantity"])
                except (TypeError, ValueError):
                    issue(
                        "quantity_review",
                        "Unparsed quantity retained in legacy data",
                        (key,),
                        False,
                    )
            if data.get("color_id") is not None or data.get("color"):
                artifact.color = CatalogReference(
                    name=str(data.get("color") or ""),
                    catalog_id=str(data["color_id"]) if data.get("color_id") else None,
                )
            if data.get("material_id") is not None or data.get("material"):
                definition = next(
                    (
                        row
                        for row in tree.catalogs.get("materials", [])
                        if str(row.get("id")) == str(data.get("material_id"))
                    ),
                    {},
                )
                artifact.materials.append(
                    MaterialEntry(
                        name=str(data.get("material") or definition.get("name") or ""),
                        catalog_id=str(data["material_id"])
                        if data.get("material_id") is not None
                        else None,
                        category=definition.get("category_name"),
                        subcategory=definition.get("subcategory_name"),
                        material_type=definition.get("type_name"),
                    )
                )
            tree.artifacts.append(artifact)
        elif kind == "diamond":
            process = Process(
                id=key,
                name=str(data.get("name") or data.get("text") or "Process"),
                code=str(data.get("action_id")) if data.get("action_id") else None,
                description=str(data.get("description") or ""),
                visuals=visuals(data),
                extensions={"legacy": deepcopy(raw)},
            )
            from ..domain import Resource

            process.resources = [
                Resource(reference=reference) for reference in tools(data)
            ]
            tree.processes.append(process)
        elif kind != "action":
            issue("unsupported_node", f"Unsupported legacy node type: {kind}", (key,))
        if kind in ("component", "product", "diamond"):
            tree.presentation.nodes[key] = NodePresentation(
                x=float(data.get("x") or 0),
                y=float(data.get("y") or 0),
            )

    artifact_ids = {node.id for node in tree.artifacts}
    process_ids = {node.id for node in tree.processes}
    instruction_owner, outputs = {}, []
    for process in tree.processes:
        candidates = [
            child
            for child in out.get(process.id, [])
            if shapes[child].get("type") == "action"
        ]
        if len(candidates) > 1:
            issue(
                "ambiguous_instruction_order",
                "Multiple instruction roots require explicit ordering review",
                (process.id, *candidates),
            )
            continue
        seen = set()
        current = candidates[0] if candidates else None
        while current is not None:
            if current in seen:
                issue(
                    "instruction_cycle",
                    "Legacy instruction chain contains a cycle",
                    (process.id, current),
                )
                break
            seen.add(current)
            if (
                current in instruction_owner
                and instruction_owner[current] != process.id
            ):
                issue(
                    "shared_instruction",
                    "An instruction has multiple owning Processes",
                    (current,),
                )
                break
            instruction_owner[current] = process.id
            raw = shapes[current]
            process.instructions.append(
                Instruction(
                    id=current,
                    text=str(raw.get("step_description") or raw.get("text") or ""),
                    target=raw.get("target"),
                    tools=tools(raw),
                    visuals=visuals(raw),
                    duration=quantity(raw, "duration", "duration_unit", "s"),
                    continue_when=raw.get("continue_when"),
                    notes=raw.get("notes"),
                    extensions={"legacy": deepcopy(raw)},
                )
            )
            if raw.get("repetitions") is not None:
                try:
                    count = int(raw["repetitions"])
                    if count < 1:
                        raise ValueError()
                    process.instructions[-1].repetitions = count
                except (TypeError, ValueError):
                    issue(
                        "repetitions_review",
                        "Legacy repetitions retained for review",
                        (current,),
                        False,
                    )
            outputs.extend(
                (process.id, child)
                for child in out.get(current, [])
                if child in artifact_ids
            )
            next_actions = [
                child
                for child in out.get(current, [])
                if shapes[child].get("type") == "action"
            ]
            if len(next_actions) > 1:
                issue(
                    "ambiguous_instruction_order",
                    "Instruction fan-out requires ordering review",
                    (current, *next_actions),
                )
                break
            current = next_actions[0] if next_actions else None
    for key, raw in shapes.items():
        if raw.get("type") == "action" and key not in instruction_owner:
            issue(
                "unowned_instruction",
                "An instruction could not be assigned to one Process",
                (key,),
            )
    pairs = []
    for source_id, target_id in [*edges, *outputs]:
        if (source_id in artifact_ids and target_id in process_ids) or (
            source_id in process_ids and target_id in artifact_ids
        ):
            if (source_id, target_id) not in pairs:
                pairs.append((source_id, target_id))
        elif source_id in instruction_owner and target_id in artifact_ids:
            continue
        elif (
            shapes.get(source_id, {}).get("type") == "action"
            and shapes.get(target_id, {}).get("type") == "action"
        ):
            continue
        elif (
            source_id in process_ids
            and shapes.get(target_id, {}).get("type") == "action"
        ):
            continue
        else:
            issue(
                "unsupported_connection",
                "Legacy connection cannot be safely placed in an alternating tree",
                (source_id, target_id),
            )
    used_edge_ids = set()
    for index, (source_id, target_id) in enumerate(pairs):
        original_edge = legacy_edges.get((source_id, target_id), {})
        identifier = (
            str(original_edge["id"])
            if original_edge.get("id") is not None
            else f"legacy-edge-{index + 1}"
        )
        if identifier in used_edge_ids:
            identifier = new_id()
        used_edge_ids.add(identifier)
        tree.connections.append(TreeConnection(source_id, target_id, id=identifier))
        from ..domain import EdgePresentation

        tree.presentation.edges[identifier] = EdgePresentation(
            original_edge.get("from_anchor", "bottom"),
            original_edge.get("to_anchor", "top"),
        )
    diagram_settings = payload.get("diagram", {})
    for field in ("canvas_size", "zoom_level", "grid_enabled", "snap_to_grid"):
        if field in diagram_settings:
            setattr(tree.presentation, field, deepcopy(diagram_settings[field]))
    for artifact in tree.artifacts:
        alternatives = [
            edge.target for edge in tree.connections if edge.source == artifact.id
        ]
        if len(alternatives) > 1 and not approve_or:
            issue(
                "ambiguous_or",
                "Sibling legacy operations may be cumulative rather than OR alternatives",
                (artifact.id, *alternatives),
            )
    result = validate_tree(tree)
    for problem in result.errors:
        issue(problem.code, problem.message, problem.node_ids)
    # Draft incompleteness is preserved and reported, not repaired through invented nodes.
    for problem in result.incompleteness:
        issue(problem.code, problem.message, problem.node_ids, False)
    tree.provenance["migration_issues"] = [
        {
            "code": item.code,
            "message": item.message,
            "node_ids": list(item.node_ids),
            "blocking": item.blocking,
        }
        for item in issues
    ]
    return MigrationResult(tree, tuple(issues))
