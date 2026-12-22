"""One immutable export snapshot for all formats, built from active domain data."""

import json
from dataclasses import fields, is_dataclass
from enum import Enum

from ..domain import Artifact
from ..domain.graph import Topology
from ..services.engineering import (
    analyze_pathway,
    analyze_process,
    artifact_balance,
    compare_pathways,
)
from ..services.engineering.core import Result
from ..services.pathways import order_separation_processes
from ..services.tree_validation import validate_tree
from .model import (
    ArtifactCard,
    BranchCard,
    InstructionCard,
    ProcedureCard,
    ProcedureGuide,
    ReportImage,
    ReportSection,
    ReportTable,
    RouteCard,
    TreeReport,
    quantity_text,
)


def display(value):
    if isinstance(value, Result):
        return value.display
    if value is None:
        return "Unknown"
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, bool):
        return str(value)
    return str(value)


def properties(value, prefix=""):
    """Lossless readable flattening for optional engineering and source fields."""
    if isinstance(value, Result):
        rows = [(prefix, value.display)]
        for kind, items in (
            ("Missing", value.missing),
            ("Assumption", value.assumptions),
            ("Source", value.sources),
        ):
            rows.extend((prefix + " / " + kind, str(item)) for item in items)
        if value.uncertainty is not None:
            rows.append(
                (prefix + " / uncertainty", str(value.uncertainty) + " " + value.unit)
            )
        return rows
    if is_dataclass(value):
        return [
            row
            for field in fields(value)
            for row in properties(
                getattr(value, field.name),
                (prefix + " / " if prefix else "") + field.name,
            )
        ]
    if isinstance(value, dict):
        return [
            row
            for key, item in value.items()
            for row in properties(item, (prefix + " / " if prefix else "") + str(key))
        ]
    if isinstance(value, (tuple, list)):
        return [
            row
            for index, item in enumerate(value, 1)
            for row in properties(item, prefix + f" [{index}]")
        ]
    return [(prefix, display(value))]


def prepare_report(tree, mode="tree", pathway_id=None, pathway_ids=(), asset_root=None):
    """Build a read-only export snapshot from validated topology and shared analysis. Both procedural layouts and compatibility sections use the same selected membership."""
    if mode not in ("tree", "pathway", "comparison"):
        raise ValueError("Unknown export mode")
    pathways = {p.id: p for p in tree.pathways}
    pathway = pathways.get(pathway_id)
    if mode == "pathway" and pathway is None:
        raise ValueError("Select a named pathway")
    validation = validate_separation_tree(tree, mode, pathway)
    warnings = [issue.message for issue in validation.issues]
    if tree.metadata.get("recovery_pathway_complete") is False:
        warnings.append(
            "The modeled pathway stops after initial operations; complete material recovery is not represented."
        )
    graph = Topology(tree)
    calculations = []
    comparison = None
    if mode == "comparison":
        if any(key not in pathways for key in pathway_ids):
            raise ValueError("Unknown comparison pathway")
        comparison = compare_pathways(tree, [pathways[k] for k in pathway_ids])
        calculations.extend(comparison.pathways)
        warnings.extend(comparison.warnings)
        included = frozenset(
            key for result in comparison.pathways for key in result.membership.node_ids
        )
    elif mode == "pathway":
        analysis = analyze_pathway(tree, pathway)
        calculations.append(analysis)
        warnings.extend(analysis.warnings)
        included = analysis.membership.node_ids
    else:
        included = frozenset(graph.nodes)
    order = order_separation_processes(tree, included)
    artifact_ids = tuple(
        sorted(key for key in included if isinstance(graph.nodes[key], Artifact))
    )
    edges = tuple(
        e for e in tree.connections if e.source in included and e.target in included
    )
    sections = []
    title = tree.metadata.get("name", "ARIADNE separation tree")
    paragraphs = [
        f"Mode: {mode}.",
        "Complete tree shows OR alternatives, not one executable sequence; alternative totals are never summed."
        if mode == "tree"
        else "Dependency-aware Process levels; independent ties use stable occurrence identifiers, not canvas coordinates.",
        "Calculated values preserve unknown, estimated and assumed inputs. Electricity emissions are not a full LCA.",
    ]
    if tree.metadata.get("example_kind") == "synthetic":
        paragraphs.append(
            "SYNTHETIC VALIDATION DATA: not experimental cable measurements."
        )
    sections.append(
        ReportSection(
            "Project and analysis basis",
            tuple(paragraphs),
            (
                ReportTable(
                    ("Field", "Value"),
                    tuple(
                        properties(tree.metadata)
                        + properties(tree.provenance, "Provenance")
                    ),
                ),
            ),
        )
    )
    from .overview import topology_svg

    diagram = topology_svg(graph, included, edges)
    sections.append(
        ReportSection(
            "AND-OR separation tree overview",
            (
                "OR = choose one alternative Process. AND = every joint output Artifact. Nested branches retain distinct occurrences.",
            ),
            (
                ReportTable(
                    ("Source", "Relationship", "Target"),
                    tuple(
                        (
                            graph.nodes[e.source].name,
                            graph.relationship(e),
                            graph.nodes[e.target].name,
                        )
                        for e in edges
                    ),
                ),
            ),
            diagram=diagram,
        )
    )
    if mode == "comparison":
        headers = (
            "Pathway",
            "Processes",
            "Duration",
            "Cost",
            "Energy",
            "Losses",
            "Electricity CO2e",
            "Choices",
        )
        rows = tuple(
            (
                a.name,
                str(len(a.processes)),
                a.duration.display,
                a.cost.display,
                a.energy.display,
                a.losses.display,
                a.electricity_emissions.display,
                "Complete" if a.membership.complete else "Incomplete",
            )
            for a in comparison.pathways
        )
        sections.append(
            ReportSection(
                "Engineering comparison",
                (comparison.basis, *comparison.warnings),
                (ReportTable(headers, rows),),
            )
        )
    for analysis in calculations:
        sections.append(
            ReportSection(
                "Pathway analysis: " + analysis.name,
                tuple(analysis.warnings),
                (ReportTable(("Metric", "Value"), tuple(properties(analysis))),),
            )
        )
    image_cache = {}

    def images(owner):
        if owner.id in image_cache:
            return image_cache[owner.id]
        result = []
        for visual in owner.visuals:
            from ..services.image_staging import resolve_image
            from ..utils.image_handler import get_image_handler

            path = resolve_image(visual.path, get_image_handler(), asset_root)
            if path is None:
                warnings.append(
                    f"Unavailable image for {getattr(owner, 'name', getattr(owner, 'id', 'record'))}: {visual.path}"
                )
                continue
            try:
                from io import BytesIO

                from PIL import Image

                with Image.open(path) as image:
                    output = BytesIO()
                    image.convert("RGBA").save(output, format="PNG")
                result.append(
                    ReportImage(
                        output.getvalue(), ".png", visual.caption or "", owner.id
                    )
                )
            except (OSError, ValueError):
                warnings.append("Unreadable image: " + visual.path)
        image_cache[owner.id] = tuple(result)
        return image_cache[owner.id]

    for artifact_id in artifact_ids:
        artifact = graph.nodes[artifact_id]
        rows = tuple(
            properties(artifact)
            + properties(artifact_balance(artifact), "Material balance")
        )
        sections.append(
            ReportSection(
                "Artifact: " + artifact.name,
                ("Occurrence: " + artifact_id,),
                (ReportTable(("Property", "Value"), rows),),
                images(artifact),
            )
        )
    process_analyses = {}
    for process_id in order:
        process = graph.nodes[process_id]
        inputs = graph.incoming[process_id]
        start = graph.nodes[inputs[0].source] if len(inputs) == 1 else None
        outputs = [
            graph.nodes[e.target]
            for e in graph.outgoing[process_id]
            if e.target in included
        ]
        result = analyze_process(process, start, outputs)
        process_analyses[process_id] = result
        details = (
            f"Process occurrence: {process_id}",
            f"Starting Artifact: {start.name if start else 'Unknown'}",
            f"Starting Artifact occurrence: {start.id if start else 'Unknown'}",
            process.description,
            "Purpose: " + process.purpose,
            "Expected result: " + process.expected_result,
        )
        # Input image remains first and explicitly labelled; Process illustrations are separate.
        sections.append(
            ReportSection(
                "Process: " + process.name,
                details,
                images=images(start) if start else (),
            )
        )
        sections.append(
            ReportSection(
                "Process resources, safety and conditions",
                tables=(
                    ReportTable(
                        ("Property", "Value"),
                        tuple(
                            properties(process.resources, "Resource")
                            + properties(process.safety, "Safety")
                        ),
                    ),
                ),
                images=images(process),
                level=2,
            )
        )
        for index, instruction in enumerate(process.instructions, 1):
            sections.append(
                ReportSection(
                    f"Instruction {index}: {instruction.text}",
                    tables=(
                        ReportTable(
                            ("Property", "Value"), tuple(properties(instruction))
                        ),
                    ),
                    images=images(instruction),
                    level=2,
                )
            )
        output_rows = []
        for output in outputs:
            continuing = bool(graph.outgoing[output.id])
            output_rows.append(
                (
                    output.name,
                    output.id,
                    display(output.mass.value) + " " + output.mass.unit,
                    "Continuing Artifact" if continuing else "Terminal Artifact",
                    output.recovery_classification or "unclassified",
                )
            )
        sections.append(
            ReportSection(
                "AND joint outputs",
                (
                    "All outputs are jointly produced; every continuing branch is preserved.",
                ),
                (
                    ReportTable(
                        ("Artifact", "Occurrence", "Mass", "Role", "Classification"),
                        tuple(output_rows),
                    ),
                ),
                tuple(image for output in outputs for image in images(output)),
                level=2,
            )
        )
        sections.append(
            ReportSection(
                "Process engineering results",
                tables=(ReportTable(("Metric", "Value"), tuple(properties(result))),),
                level=2,
            )
        )
        sections.append(
            ReportSection(
                "Reported Process data and sources",
                tables=(
                    ReportTable(("Property", "Value"), tuple(properties(process))),
                ),
                level=2,
            )
        )
    warnings = tuple(dict.fromkeys(warnings))
    sections.append(
        ReportSection(
            "Validation, missing information and limitations",
            warnings or ("No structural warnings.",),
        )
    )
    sections.append(
        ReportSection(
            "Source references and assumptions",
            (
                "No missing engineering measurement is replaced with zero. No automatic pathway ranking. Source values remain distinct from calculated values.",
            ),
            (ReportTable(("Property", "Value"), tuple(properties(tree.provenance))),),
        )
    )

    guide = prepare_procedures(
        tree,
        graph,
        included,
        order,
        images,
        process_analyses,
        calculations,
        mode,
        pathway,
        diagram,
        warnings,
        validation.complete,
    )
    return TreeReport(
        title,
        mode,
        json.dumps(tree.to_dict(), ensure_ascii=False, allow_nan=False),
        artifact_ids,
        order,
        tuple(e.id for e in edges),
        tuple(sections),
        tuple(calculations),
        warnings,
        tuple((key, graph.nodes[key].name) for key in artifact_ids),
        comparison.comparable if comparison else False,
        guide,
    )


def prepare_procedures(
    tree,
    graph,
    included,
    order,
    images,
    analyses,
    calculations,
    mode,
    selected,
    overview,
    warnings,
    valid,
):
    """Single preparation boundary: topology, engineering and visuals are resolved here."""
    from ..services.engineering import analyze_pathway
    from .diagrams import diagram_bytes

    artifacts = {}
    for artifact in tree.artifacts:
        if artifact.id not in included:
            continue
        downstream = tuple(
            e.target for e in graph.outgoing[artifact.id] if e.target in included
        )
        materials = "; ".join(
            m.name + (f" ({quantity_text(m.mass)})" if m.mass.value is not None else "")
            for m in artifact.materials
        )
        facts = []
        if artifact.mass.value is not None:
            facts.append(("Mass", quantity_text(artifact.mass)))
        if materials:
            facts.append(("Materials", materials))
        for label, text in (
            ("Description", artifact.extensions.get("description")),
            ("Physical description", artifact.physical.characteristics),
        ):
            if text:
                facts.append((label, str(text)))
        role = (
            "Root"
            if not graph.incoming[artifact.id]
            else "Intermediate"
            if downstream
            else "Terminal"
        )
        artifacts[artifact.id] = ArtifactCard(
            artifact.id,
            artifact.name,
            artifact.mass.value,
            artifact.mass.unit,
            materials,
            role,
            artifact.recovery_classification,
            images(artifact),
            downstream,
            tuple(facts),
            artifact.color.name if artifact.color else None,
        )
    procedures = []
    for index, key in enumerate(order, 1):
        p = graph.nodes[key]
        analysis = analyses[key]
        input_card = artifacts.get(analysis.input_id)
        instructions = []
        repeated_notes = {
            i.notes
            for i in p.instructions
            if i.notes and sum(other.notes == i.notes for other in p.instructions) > 1
        }
        for instruction in p.instructions:
            details = []
            if instruction.target:
                details.append("Target: " + instruction.target)
            if instruction.repetitions is not None:
                details.append("Repetitions: " + str(instruction.repetitions))
            if instruction.duration.value is not None:
                details.append("Duration: " + quantity_text(instruction.duration))
            if instruction.continue_when:
                details.append("Continue when: " + instruction.continue_when)
            if instruction.notes and instruction.notes not in repeated_notes:
                details.append(instruction.notes)
            instructions.append(
                InstructionCard(
                    instruction.id,
                    instruction.text,
                    tuple(t.name for t in instruction.tools if t.name),
                    images(instruction),
                    tuple(details),
                )
            )
        tools = tuple(
            dict.fromkeys(
                [r.reference.name for r in p.resources if r.reference.name]
                + [t for i in instructions for t in i.tools]
            )
        )
        safety = tuple(
            dict.fromkeys(
                [
                    *p.safety.preconditions,
                    *p.safety.risks,
                    *p.safety.precautions,
                    *p.safety.ppe,
                ]
            )
        )
        indicators = []
        for label, result in (
            ("Duration", analysis.time.duration),
            ("Cost", analysis.cost.total),
            ("Energy", analysis.energy),
            ("Electricity emissions", analysis.environment.electricity_related),
            ("Material losses", analysis.losses),
        ):
            if (
                result.value is not None
                or result.lower is not None
                or result.status == "not_applicable"
            ):
                indicators.append((label, result.display))
        if p.productivity:
            known = [quantity_text(q) for q in p.productivity if q.value is not None]
            if known:
                indicators.append(("Reported productivity", "; ".join(known)))
        reported = [
            quantity_text(c.amount)
            for c in p.costs
            if c.category.lower() in ("total", "reported total", "reported_total")
            and c.amount.value is not None
        ]
        if reported:
            indicators.append(("Reported cost", "; ".join(reported)))
        energy_records = [quantity_text(q) for q in p.energy if q.value is not None]
        if energy_records:
            indicators.append(("Reported energy", "; ".join(energy_records)))
        bounds = p.analysis.energy_range
        legacy_range = p.extensions.get("reported_energy_range")
        if (
            bounds is not None
            and bounds.lower.value is not None
            and bounds.upper.value is not None
        ):
            indicators.append(
                (
                    "Reported energy range",
                    quantity_text(bounds.lower) + " to " + quantity_text(bounds.upper),
                )
            )
        elif legacy_range is not None:
            indicators.append(
                (
                    "Reported energy range",
                    str(legacy_range.get("lower"))
                    + "–"
                    + str(legacy_range.get("upper"))
                    + " "
                    + str(legacy_range.get("unit")),
                )
            )
        details = [("Mass balance", analysis.balance.status)] + [
            ("Instruction source / note", note) for note in sorted(repeated_notes)
        ]
        for label, result in (
            ("Calculated processing time", analysis.time.processing),
            ("Reported total duration", analysis.time.reported_total),
            ("Cost breakdown", analysis.cost.breakdown),
            ("Cost discrepancy", analysis.cost.discrepancy),
            ("Direct emissions", analysis.environment.direct),
            ("Mass discrepancy", analysis.balance.discrepancy),
        ):
            if result.value is not None or result.lower is not None:
                details.append((label, result.display))
        for label, result in analysis.cost.entries:
            if (
                label.lower() not in ("total", "reported total", "reported_total")
                and result.value is not None
            ):
                details.append(("Cost — " + label, result.display))
        for result in (
            analysis.time.duration,
            analysis.cost.total,
            analysis.energy,
            analysis.balance.discrepancy,
        ):
            details.extend(("Assumption", a) for a in result.assumptions)
            details.extend(
                ("Source", a.replace(chr(92), "/").rsplit("/", 1)[-1])
                for a in result.sources
            )
            if result.uncertainty is not None:
                details.append(
                    ("Uncertainty", f"± {result.uncertainty:g} {result.unit}")
                )
        missing = tuple(
            label
            for label, result in (
                ("Duration", analysis.time.duration),
                ("Cost", analysis.cost.total),
                ("Energy", analysis.energy),
                ("Mass balance", analysis.balance.discrepancy),
            )
            if result.missing
        )
        if missing:
            details.append(
                (
                    "Data completeness",
                    ", ".join(missing)
                    + " cannot be fully evaluated from the recorded data. Unrecorded values remain unknown.",
                )
            )
        if p.extensions.get("source_discrepancies"):
            details.append(
                ("Source discrepancy", str(p.extensions["source_discrepancies"]))
            )
        alternatives = (
            tuple(
                e.target for e in graph.outgoing[input_card.id] if e.target in included
            )
            if input_card
            else ()
        )
        procedures.append(
            ProcedureCard(
                key,
                index,
                p.name,
                input_card,
                tuple(instructions),
                tuple(artifacts[k] for k in analysis.output_ids if k in artifacts),
                tools,
                safety,
                p.description,
                p.purpose,
                images(p),
                tuple(indicators),
                tuple(dict.fromkeys(details)),
                alternatives,
                tuple(
                    ReportImage(
                        diagram_bytes(
                            input_card.name if input_card else "Unrecorded input",
                            p.name,
                            [
                                artifacts[k].name
                                for k in analysis.output_ids[offset : offset + 4]
                                if k in artifacts
                            ],
                        ),
                        ".png",
                        "OR alternative Process → AND joint outputs (overview labels may be shortened)",
                        p.id,
                    )
                    for offset in range(0, len(analysis.output_ids), 4)
                ),
            )
        )
    branches = tuple(
        BranchCard(
            a.id,
            a.name,
            tuple(
                (e.target, graph.nodes[e.target].name)
                for e in graph.outgoing[a.id]
                if e.target in included
            ),
        )
        for a in tree.artifacts
        if a.id in included and graph.outgoing[a.id]
    )
    routes = []
    route_analyses = list(calculations)
    if mode == "tree":
        route_analyses = [analyze_pathway(tree, p) for p in tree.pathways]
    configurations = {p.id: p for p in tree.pathways}
    for result in route_analyses:
        config = configurations.get(result.pathway_id)
        metrics = [
            ("Duration", result.duration.display),
            ("Cost", result.cost.display),
            ("Energy", result.energy.display),
            ("Material losses", result.losses.display),
            ("Electricity emissions", result.electricity_emissions.display),
        ]
        if result.recovery:
            metrics.append(("Terminal mass", result.recovery.terminal_mass.display))
            for material in result.recovery.materials:
                metrics.extend(
                    (
                        (material.material + " recovered", material.recovered.display),
                        (material.material + " yield", material.yield_percent.display),
                    )
                )
                metrics.extend(
                    (name + " — " + material.material + " purity", value.display)
                    for name, value in material.purity
                )
        routes.append(
            RouteCard(
                result.pathway_id or "",
                result.name,
                tuple(config.choices.items()) if config else (),
                result.membership.process_ids,
                result.membership.terminal_ids,
                result.membership.complete,
                tuple(metrics),
                result.warnings,
            )
        )
    roots = tuple(k for k in graph.roots() if k in included)
    product = artifacts.get(roots[0]) if roots else next(iter(artifacts.values()), None)
    terminal_ids = (
        calculations[0].membership.terminal_ids
        if mode == "pathway" and calculations
        else tuple(k for k, a in artifacts.items() if not a.downstream)
    )
    note = (
        "Complete tree: OR branches are alternatives, not one executable sequence. No combined total across alternatives."
        if mode == "tree"
        else "Selected pathway: all AND outputs are included; dependency order is preserved."
        if mode == "pathway"
        else "Engineering comparison: outputs and data completeness must be considered before comparing values."
    )
    return ProcedureGuide(
        tree.metadata.get("name", product.name if product else "ARIADNE"),
        mode,
        product,
        tuple(artifacts.values()),
        tuple(procedures),
        branches,
        tuple(routes),
        tuple(selected.choices.items()) if selected and mode == "pathway" else (),
        tuple(artifacts[k] for k in terminal_ids if k in artifacts),
        tuple(warnings),
        note,
        overview,
        roots,
        valid,
    )


def normalize_separation_tree(source):
    """Detach source data so export can never mutate the active project."""
    from ..domain import SeparationTree

    if isinstance(source, SeparationTree):
        return SeparationTree.from_dict(source.to_dict())
    return SeparationTree.from_dict(source)


def build_tree_report(source, **options):
    """Validate, resolve, analyze and prepare one detached canonical export."""
    return prepare_report(normalize_separation_tree(source), **options)


def validate_separation_tree(tree, mode="tree", pathway=None):
    """Gate executable exports using shared tree and pathway validation policies."""
    from ..services.pathways import evaluate_pathway

    result = validate_tree(tree, completed=True)
    if mode == "pathway":
        evaluation = evaluate_pathway(tree, pathway)
        unnamed = [
            node.id
            for node in (*tree.artifacts, *tree.processes)
            if node.id in evaluation.node_ids and not node.name.strip()
        ]
        if unnamed:
            raise ValueError(
                "Executable pathway export blocked: included Artifacts and Processes require names: "
                + ", ".join(unnamed)
            )
        if not evaluation.complete:
            raise ValueError(
                "Executable pathway export blocked: unresolved choices or invalid/incomplete tree. "
                + "; ".join((*evaluation.issues, *evaluation.unresolved_ids))
            )
    return result
