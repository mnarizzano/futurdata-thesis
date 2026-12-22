"""Source-only and deliberately synthetic validation examples; never app logic."""
from .cable import cable_tree
from ..domain import (
    Artifact, Process, MaterialEntry, Quantity, Status, CostEntry, Instruction,
    PathwaySelection, SeparationTree, TreeConnection, AnalysisParameters,
)

def source_cable_tree():
    tree=cable_tree()
    illustrative=set(tree.provenance["illustrative_nodes"])
    tree.artifacts[:]=[a for a in tree.artifacts if a.id not in illustrative]
    tree.processes[:]=[p for p in tree.processes if p.id not in illustrative]
    tree.connections[:]=[e for e in tree.connections if e.source not in illustrative and e.target not in illustrative]
    tree.presentation.nodes={k:v for k,v in tree.presentation.nodes.items() if k not in illustrative}
    tree.project_id="UC1_Three_Core_Cable"
    tree.metadata.update(name="UC1_Three_Core_Cable",example_kind="source-based",recovery_pathway_complete=False)
    tree.provenance.update(source_review="Scanned original pages 1-8 visually rechecked during Phase 8.",
                           downstream_uncertainty="Page 2 labels and arrows cannot be reliably transcribed; downstream recovery not claimed.")
    tree.provenance.pop("illustrative_nodes",None)
    for artifact in tree.artifacts:
        artifact.recovery_classification="mixed_fraction" if artifact.id=="P3-mixed" else "unprocessed"
    for process in tree.processes:
        process.analysis.energy_carrier="electricity" if process.id in ("P2","P3") else None
        process.analysis.cost_breakdown_complete=process.id in ("P0","P1","P2")
        process.extensions["source_review"]="UCI Cavo Tripolare.pdf pages "+str(process.extensions["source_pages"])
    tree.node("P0").extensions["source_discrepancies"] += " 26 EUR/h divided by 6 kg/h implies 4333.333 EUR/t labor, versus reported 4300."
    tree.node("P1").extensions["source_discrepancies"] += " 26 EUR/h divided by 25 kg/h implies 1040 EUR/t labor, versus reported 1025."
    tree.node("P3").extensions["source_discrepancies"] += " Listed categories sum to 12.73 EUR/t versus reported total 18 EUR/t; residual unspecified."
    return tree

def q(value,unit="g"):
    return Quantity(value,unit,Status.ASSUMED,source="SYNTHETIC validation data; not a cable measurement")

def synthetic_tree():
    tree=SeparationTree(project_id="SYNTHETIC_Engineering_Validation",
                        metadata={"name":"SYNTHETIC engineering validation","example_kind":"synthetic"},
                        provenance={"warning":"All engineering values are illustrative test data, not experimental cable measurements."})
    def artifact(key,name,mass,parts,classification=None):
        a=Artifact(id=key,name=name,mass=q(mass),unidentified_material_mass=q(0),
                   recovery_classification=classification,
                   materials=[MaterialEntry(name=material,material_type=material,mass=q(value)) for material,value in parts])
        tree.artifacts.append(a)
        return a
    artifact("root","Synthetic 1 kg cable",1000,[("Copper",270),("PVC",730)])
    for key in ("manual","motor"):
        artifact(key+"-sheath","PVC sheath",420,[("PVC",420)],"recovered_material")
        artifact(key+"-inner","Insulated conductors",580,[("Copper",270),("PVC",310)],"unprocessed")
        artifact(key+"-copper","Copper fraction",270,[("Copper",270)],"recovered_material")
        artifact(key+"-pvc","Inner PVC fraction",310,[("PVC",310)],"recovered_material")
        process=Process(id=key,name="Synthetic "+key+" stripping",
                        productivity=[q(80 if key=="motor" else 6,"kg/h")],
                        costs=[CostEntry("total",amount=q(415 if key=="motor" else 4365,"EUR/t"))],
                        energy=[q(0.01 if key=="motor" else 0,"kWh/kg")],mass_losses=[],
                        instructions=[Instruction(id=key+"-i1",text="Synthetic incision"),Instruction(id=key+"-i2",text="Synthetic removal")],
                        analysis=AnalysisParameters(setup=q(0,"s"),batch_constrained=False,
                                                    energy_carrier="electricity"))
        process.timing.waiting=q(0,"s")
        tree.processes.append(process)
        tree.connections.extend([TreeConnection("root",key,id="e-root-"+key),
                                 TreeConnection(key,key+"-sheath",id="e-"+key+"-s"),
                                 TreeConnection(key,key+"-inner",id="e-"+key+"-i")])
        inner=Process(id=key+"-split",name="Synthetic inner separation",
                      productivity=[q(58,"kg/h")],costs=[CostEntry("fixed",amount=q(0.1,"EUR/execution"))],
                      energy=[q(0.002,"kWh")],mass_losses=[],
                      analysis=AnalysisParameters(setup=q(0,"s"),batch_constrained=False,energy_carrier="electricity",cost_breakdown_complete=True),
                      instructions=[Instruction(id=key+"-split-i",text="Synthetic separate inner PVC and copper")])
        inner.timing.waiting=q(0,"s")
        tree.processes.append(inner)
        tree.connections.extend([TreeConnection(key+"-inner",inner.id,id="e-"+key+"-split"),
                                 TreeConnection(inner.id,key+"-copper",id="e-"+key+"-cu"),
                                 TreeConnection(inner.id,key+"-pvc",id="e-"+key+"-pvc")])
    tree.pathways=[PathwaySelection(id="synthetic-"+key,name="Synthetic "+key,choices={"root":key}) for key in ("manual","motor")]
    return tree

