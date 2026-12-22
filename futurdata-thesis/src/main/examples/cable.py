"""Early UC1 fixture, not a complete transcription of the scanned page-2 tree.

Source-derived: root designation, P0-P3 methods, instruction summaries for P0,
reported estimated productivity and total costs. Stripping output categories
follow the use case; their masses are unknown. Each alternative has its own
occurrences. P3 produces a mixed fraction, never invented pure Cu/PVC outputs.

The nested branch is deliberately ILLUSTRATIVE: page-2 small scanned labels
are not reliably readable. It tests future nested selection without claiming
that its method or identifiers were transcribed from the source.
"""
from ..domain import (
    Artifact, CostEntry, Instruction, MaterialEntry, NodePresentation,
    Process, Quantity, SeparationTree, Status, TreeConnection,
)


def cable_tree() -> SeparationTree:
    source = "UCI Cavo Tripolare.pdf"
    tree = SeparationTree(
        project_id="uc1-cable-fixture",
        metadata={"name": "UC1 three-core cable", "fixture": True},
        provenance={
            "source": source,
            "uncertainty": "Page 2 nested labels not reliably readable",
            "illustrative_nodes": [
                "p-illustrative-inner", "a-illustrative-fraction",
                "p-illustrative-alternative", "a-illustrative-alternative-output",
                "a-illustrative-residue",
            ],
        },
    )
    tree.artifacts.append(Artifact(
        id="a-cable", name="H05VV-F 3G1.0 mm² three-core cable",
        materials=[MaterialEntry(name="Copper"), MaterialEntry(name="PVC")],
    ))
    variants = [
        ("P0", "Manual stripping", "manual", 6, "kg/h", 4365),
        ("P1", "Hand-cranked stripping", "hand_cranked", 25, "kg/h", 1060),
        ("P2", "Motorized stripping", "motorized", 80, "kg/h", 415),
        ("P3", "Primary shredding", "shredding", 10, "t/h", 18),
    ]
    for code, name, method, throughput, unit, cost in variants:
        process = Process(
            id=code, code=code, name=name, method=method,
            productivity=[Quantity(
                value=throughput, unit=unit, status=Status.ESTIMATED,
                source=source, method="Reported source estimate",
            )],
            costs=[CostEntry(amount=Quantity(
                value=cost, unit="EUR/t", status=Status.ESTIMATED,
                source=source, calculation_basis="Per tonne of input cable",
            ))],
        )
        if code == "P0":
            process.instructions = [
                Instruction(id="P0-A1", text="Prepare and adjust the stripping tool."),
                Instruction(id="P0-A2", text="Incise the external sheath."),
                Instruction(id="P0-A3", text="Remove the external sheath."),
            ]
        tree.processes.append(process)
        tree.connections.append(TreeConnection(
            id=f"input-{code}", source="a-cable", target=code,
        ))
        outputs = (
            [("mixed", "Mixed shredded fraction")]
            if code == "P3" else
            [("sheath", "PVC outer sheath"), ("conductors", "Insulated copper conductors")]
        )
        for suffix, label in outputs:
            artifact_id = f"{code}-{suffix}"
            identified_materials = (
                [MaterialEntry(name="PVC")] if suffix == "sheath" else
                [MaterialEntry(name="Copper"), MaterialEntry(name="PVC")]
            )
            tree.artifacts.append(Artifact(
                id=artifact_id, name=label, materials=identified_materials,
            ))
            tree.connections.append(TreeConnection(
                id=f"output-{artifact_id}", source=code, target=artifact_id,
            ))
    # A documented illustrative continuation for future nested-pathway tests.
    tree.processes.append(Process(
        id="p-illustrative-inner", name="Illustrative further conductor processing",
        extensions={"illustrative": True},
    ))
    tree.artifacts.append(Artifact(
        id="a-illustrative-fraction", name="Illustrative processed conductor fraction",
        extensions={"illustrative": True},
    ))
    tree.connections.extend([
        TreeConnection(id="nested-input", source="P0-conductors", target="p-illustrative-inner"),
        TreeConnection(id="nested-output", source="p-illustrative-inner", target="a-illustrative-fraction"),
    ])
    # The nested Artifact also has two alternatives; one jointly produces two outputs.
    tree.processes.append(Process(
        id="p-illustrative-alternative", name="Illustrative alternative processing",
        extensions={"illustrative": True},
    ))
    tree.artifacts.extend([
        Artifact(id="a-illustrative-alternative-output", name="Illustrative alternative output",
                 extensions={"illustrative": True}),
        Artifact(id="a-illustrative-residue", name="Illustrative residue",
                 extensions={"illustrative": True}),
    ])
    tree.connections.extend([
        TreeConnection(id="nested-alternative", source="P0-conductors", target="p-illustrative-alternative"),
        TreeConnection(id="nested-alternative-output", source="p-illustrative-alternative",
                       target="a-illustrative-alternative-output"),
        TreeConnection(id="nested-joint-output", source="p-illustrative-inner",
                       target="a-illustrative-residue"),
    ])
    for index, node in enumerate([*tree.artifacts, *tree.processes]):
        tree.presentation.nodes[node.id] = NodePresentation(x=(index % 4) * 240, y=(index // 4) * 180)
    enrich_reference_data(tree)
    from ..domain import PathwaySelection
    from ..services.tree_scene import Box, automatic_layout
    tree.pathways = [
        PathwaySelection(id="route-manual", name="Manual separation pathway", choices={"a-cable": "P0"}),
        PathwaySelection(id="route-semi", name="Semi-manual separation pathway", choices={"a-cable": "P1"}),
        PathwaySelection(id="route-motorized", name="Motorized separation pathway", choices={"a-cable": "P2"}),
        PathwaySelection(id="route-shredding", name="Industrial shredding pathway", choices={"a-cable": "P3"}),
    ]
    boxes = {node.id: Box(0, 0, 200, 110) for node in tree.artifacts}
    boxes.update({node.id: Box(0, 0, 240, 240, True) for node in tree.processes})
    tree.presentation.nodes = automatic_layout(tree, boxes)
    return tree

def enrich_reference_data(tree):
    """Paraphrased process sheets, UCI Cavo Tripolare.pdf pp.3-8.

    Values remain source-reported estimates. Bounds and discrepancies are
    retained verbatim as data/notes rather than reconciled or calculated.
    Nested illustrative graph branches remain separately marked.
    """
    from ..domain import Resource, CatalogReference, CostEntry, Instruction, Quantity, Status, Safety
    reference = "UCI Cavo Tripolare.pdf"
    descriptions = {
        "P0": "Manually incise and remove the common outer PVC sheath using a compatible stripping tool.",
        "P1": "Feed the cable through a bench-mounted, hand-cranked stripping machine with an adjusted blade.",
        "P2": "Remove the outer sheath using a motorized cable stripping machine.",
        "P3": "Primary coarse size reduction of cable in an industrial single-shaft shredder; the output is a mixed fraction.",
    }
    instructions = {
        "P0": [
            "Prepare and adjust the stripping tool for the outer sheath diameter (the source gives approximately 6.7-8 mm).",
            "Incise the external sheath.",
            "Pull off the incised sheath while holding the other part of the cable steady.",
        ],
        "P1": [
            "Secure the machine to the bench and check the blade and rollers.",
            "Adjust the cable guide and blade depth; verify the setting on a trial section.",
            "Insert the cable and align it with the guide.",
            "Turn the crank to advance the cable and incise the outer sheath without damaging internal insulation.",
            "Remove the incised sheath, inspect the cable and adjust the setting if necessary.",
        ],
        "P2": [
            "Secure and inspect the machine, including the blade, rollers and guards.",
            "Adjust roller opening and cutting depth for the cable diameter and sheath.",
            "Test a cable section and correct the adjustment if necessary.",
            "Feed the cable and start motorized advance, keeping hands away from the intake.",
            "Verify that only the sheath was cut and internal conductors were not damaged.",
        ],
        "P3": [
            "Check that the shredder, guards and emergency-stop devices are operational.",
            "Check that the feed is compatible with the machine and contains no prohibited objects.",
            "Feed cable into the hopper using the provided feeding system.",
            "Start shredding and monitor the rotor and feeding system.",
            "Direct the shredded fraction to the next processing stage; stop for anomalies or blockages.",
        ],
    }
    equipment = {
        "P0": ["Outer-sheath stripping tool", "Cable support or clamp where required"],
        "P1": ["Bench-mounted hand-cranked cable stripper with adjustable blade and feed rollers",
               "Caliper where needed to verify cable diameter"],
        "P2": ["Motorized cable stripping machine with blade and feed rollers", "Cable support/guide where required"],
        "P3": ["Industrial single-shaft shredder (source example: CAMEC GSR480)",
               "Configured hopper, feeding and collection systems"],
    }
    reported = {
        "P0": [("labor", 4300), ("consumables", 50), ("energy", 0),
               ("ordinary maintenance", 15), ("extraordinary maintenance", 0)],
        "P1": [("labor", 1025), ("consumables", 20), ("energy", 0),
               ("ordinary maintenance", 10), ("extraordinary maintenance", 5)],
        "P2": [("labor", 325), ("consumables", 30), ("energy", 5),
               ("ordinary maintenance", 20), ("extraordinary maintenance", 35)],
        "P3": [("labor", 2.60), ("consumables", 5), ("energy", 1.13), ("ordinary maintenance", 4)],
    }
    risks = {
        "P0": ["Cuts or punctures during incision and handling", "Possible damage to inner insulation"],
        "P1": ["Blade cuts", "Crushing or entrapment at rollers/feed points", "Contact with the rotating crank"],
        "P2": ["Cuts, crushing and drawing-in at blade/rollers", "Electrical risk"],
        "P3": ["Drawing-in, crushing and cuts at feed/shredding areas", "Possible ejected fragments, noise and dust"],
    }
    for code in ("P0", "P1", "P2", "P3"):
        process = tree.node(code)
        process.description = descriptions[code]
        process.purpose = "Separate the outer sheath" if code != "P3" else "Reduce cable size before further separation"
        process.expected_result = ("PVC sheath and insulated copper conductors" if code != "P3"
                                   else "Mixed shredded cable fraction")
        process.instructions = [
            Instruction(id=f"{code}-A{index}", text=text, notes="Paraphrased from "+reference)
            for index, text in enumerate(instructions[code], 1)
        ]
        process.resources = [Resource(kind="equipment", reference=CatalogReference(name=name),
                                      notes="Source-described equipment, not a universal equipment prescription")
                             for name in equipment[code]]
        process.safety = Safety(
            risks=risks[code],
            preconditions=[
                "Cable disconnected from its power source and verified not energized where applicable.",
                "Cable and material compatible with the configured equipment.",
                "Equipment stable and guards/required safeguards in place.",
            ],
            precautions=[
                "Follow the equipment manufacturer's instructions and workplace risk assessment.",
                "Stop and isolate equipment before adjustment, cleaning or clearing a blockage where applicable.",
            ],
            ppe=["As defined by the laboratory/workplace risk assessment and equipment instructions."],
        )
        total = process.costs[0]
        process.costs = [total] + [
            CostEntry(category=category, amount=Quantity(
                value=value, unit="EUR/t", status=Status.ESTIMATED, source=reference,
                calculation_basis="Reported category cost per tonne of input cable; total is a separate reported value",
            )) for category, value in reported[code]
        ]
        process.extensions["source_pages"] = {"P0": [3, 4], "P1": [4, 5], "P2": [6, 7], "P3": [7, 8]}[code]
        process.extensions["source_discrepancies"] = (
            "Reported values and calculation assumptions are retained without automatic reconciliation. "
            "Reported total costs are not additional cost categories to sum with the breakdown.")
    tree.node("P2").energy = [Quantity(
        unit="kWh/t", source=reference, method="Reported range 6-12 kWh/t, not a single measured value")]
    tree.node("P2").extensions["reported_energy_range"] = {"lower": 6, "upper": 12, "unit": "kWh/t"}
    tree.node("P3").energy = [Quantity(
        value=5, unit="kWh/t", status=Status.ESTIMATED, source=reference,
        calculation_basis="Source hypothesis for primary shredding")]
    tree.node("P1").extensions["source_discrepancies"] += " The source labor-rate assumption and reported labor entry differ."
    tree.node("P2").extensions["source_discrepancies"] += " The source narrative and tabulated energy-cost figures differ."
    tree.node("P3").extensions["source_discrepancies"] += " The available breakdown is retained without inventing a residual category."
    tree.artifacts[0].materials = [
        MaterialEntry(name="Copper conductors", material_type="Copper"),
        MaterialEntry(name="PVC internal insulation", material_type="PVC"),
        MaterialEntry(name="PVC external sheath", material_type="PVC"),
    ]
