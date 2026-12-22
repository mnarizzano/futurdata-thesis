"""Analysis orchestration reuses Phase 7 membership and canonical topology."""

from dataclasses import dataclass, replace

from ...domain.graph import Topology
from ..pathways import evaluate_pathway
from .balances import process_balance, process_losses, recovery_analysis
from .core import Result, measured, noted, product, total, unknown
from .process import (
    environmental_analysis,
    process_cost,
    process_energy,
    processing_time,
)


@dataclass(frozen=True)
class ProcessAnalysis:
    process_id: str
    input_id: str | None
    output_ids: tuple[str, ...]
    balance: object
    time: object
    cost: object
    energy: Result
    environment: object
    losses: Result
    reported: tuple[tuple[str, str], ...] = ()


def source_values(process):
    rows = []

    def add(label, q):
        value = "Unknown" if q.value is None else f"{q.value:.6g}"
        text = f"{value} {q.unit} ({q.origin.value}; {q.status.value})"
        if q.uncertainty is not None:
            text += f" +/- {q.uncertainty:g} {q.unit}"
        if q.source:
            text += "; source: " + q.source
        rows.append((label, text))

    for q in process.productivity:
        add("Reported productivity", q)
    for entry in process.costs:
        add("Reported cost: " + entry.category, entry.amount)
    for q in process.energy:
        add("Reported energy", q)
    add("Reported total duration", process.timing.total)
    if process.extensions.get("source_discrepancies"):
        rows.append(
            ("Source discrepancy", str(process.extensions["source_discrepancies"]))
        )
    return tuple(rows)


def analyze_process(process, input_artifact, outputs):
    outputs = tuple(outputs)
    mass = (
        measured(input_artifact.mass, "g", "Actual input Artifact mass")
        if input_artifact
        else unknown("g", "Input Artifact missing")
    )
    time = processing_time(process, mass)
    operating = measured(process.timing.effective, "s", "Effective operating time")
    if operating.value is None:
        operating = (
            time.processing if time.processing.value is not None else time.duration
        )
    energy = process_energy(process, mass, operating)
    return ProcessAnalysis(
        process.id,
        input_artifact.id if input_artifact else None,
        tuple(a.id for a in outputs),
        process_balance(process, input_artifact, outputs),
        time,
        process_cost(process, mass, time.duration),
        energy,
        environmental_analysis(process, mass, energy),
        process_losses(process, {a.id for a in outputs}),
        source_values(process),
    )


@dataclass(frozen=True)
class PathwayAnalysis:
    pathway_id: str | None
    name: str
    membership: object
    processes: tuple[ProcessAnalysis, ...]
    duration: Result
    cost: Result
    energy: Result
    losses: Result
    direct_emissions: Result
    electricity_emissions: Result
    recovery: object | None
    warnings: tuple[str, ...]

    @property
    def operational_complete(self):
        return self.membership.complete and all(
            r.complete for r in (self.duration, self.cost, self.energy, self.losses)
        )

    @property
    def complete(self):
        return (
            self.operational_complete
            and self.direct_emissions.complete
            and self.electricity_emissions.complete
            and self.recovery is not None
            and self.recovery.terminal_mass.complete
            and self.recovery.unidentified.complete
            and self.recovery.waste.complete
            and all(m.yield_percent.complete for m in self.recovery.materials)
            and all(
                p.balance.status in ("Balanced", "Within documented uncertainty")
                for p in self.processes
            )
        )


def analyze_pathway(tree, pathway=None):
    membership = evaluate_pathway(tree, pathway)
    graph = Topology(tree)
    results = []
    for process_id in membership.process_ids:
        process = graph.nodes[process_id]
        inputs = graph.incoming[process_id]
        input_artifact = graph.nodes[inputs[0].source] if len(inputs) == 1 else None
        outputs = [graph.nodes[e.target] for e in graph.outgoing[process_id]]
        results.append(analyze_process(process, input_artifact, outputs))

    def aggregate(getter, unit):
        result = total([getter(r) for r in results], unit)
        if not membership.complete:
            result = replace(
                result,
                complete=False,
                missing=(
                    *result.missing,
                    "Pathway has unresolved choices or structural issues",
                ),
            )
        return result

    recovery = (
        recovery_analysis(
            graph.nodes[membership.root_id],
            [graph.nodes[k] for k in membership.terminal_ids],
        )
        if membership.root_id
        else None
    )
    if recovery is not None:
        waste_records = []
        for process_id in membership.process_ids:
            for waste in graph.nodes[process_id].environment.waste:
                if waste.output_artifact_id is not None:
                    if waste.output_artifact_id not in membership.artifact_ids:
                        waste_records.append(
                            unknown(
                                "g",
                                "Waste refers to an excluded or nonexistent Artifact",
                            )
                        )
                    continue  # Output Artifact is accounted once via explicit terminal classification.
                waste_records.append(
                    measured(
                        waste.mass, "g", "Recorded non-Artifact waste: " + waste.name
                    )
                )
        if waste_records:
            recovery = replace(
                recovery, waste=total((recovery.waste, *waste_records), "g")
            )
    warnings = list(membership.issues) + [
        f"Unresolved OR choice: {graph.nodes[k].name}"
        for k in membership.unresolved_ids
    ]
    warnings += list(recovery.warnings) if recovery else []
    warnings += [
        "Duration is cumulative, not elapsed time; no parallel scheduling is assumed."
    ]
    return PathwayAnalysis(
        pathway.id if pathway else None,
        pathway.name if pathway else "Unconfigured pathway",
        membership,
        tuple(results),
        noted(
            aggregate(lambda r: r.time.duration, "s"),
            "Cumulative duration; no parallel scheduling assumed",
        ),
        aggregate(lambda r: r.cost.total, "EUR"),
        aggregate(lambda r: r.energy, "kWh"),
        aggregate(lambda r: r.losses, "g"),
        aggregate(lambda r: r.environment.direct, "kg CO2e"),
        aggregate(lambda r: r.environment.electricity_related, "kg CO2e"),
        recovery,
        tuple(warnings),
    )


@dataclass(frozen=True)
class Comparison:
    pathways: tuple[PathwayAnalysis, ...]
    basis: str
    comparable: bool
    warnings: tuple[str, ...]


def compare_pathways(tree, pathways):
    pathways = tuple(pathways)
    if len(pathways) < 2 or len({p.id for p in pathways}) != len(pathways):
        raise ValueError("Select at least two distinct named pathways")
    results = tuple(analyze_pathway(tree, p) for p in pathways)
    graph = Topology(tree)
    signatures = []
    for result in results:
        signatures.append(
            frozenset(
                (
                    graph.nodes[k].artifact_type_id or graph.nodes[k].name,
                    graph.nodes[k].recovery_classification,
                )
                for k in result.membership.terminal_ids
            )
        )
    warnings = []
    comparable = True
    if any(not r.membership.complete for r in results):
        comparable = False
        warnings.append("Some pathway choices or structures are incomplete.")
    if any(not r.complete for r in results):
        warnings.append(
            "Engineering data are incomplete; partial subtotals are not complete totals."
        )
    if len(set(signatures)) > 1:
        comparable = False
        warnings.append(
            "Terminal outputs/system boundaries differ; these pathways are not directly equivalent."
        )
    if any(
        graph.nodes[r.membership.root_id].mass.value is None
        for r in results
        if r.membership.root_id
    ):
        comparable = False
        warnings.append(
            "Stored starting mass is unknown; no normalized cross-pathway totals can be established."
        )
    return Comparison(
        results,
        "Stored actual input Artifact masses; no reference scaling. Common root, distinct selected transformations.",
        comparable,
        tuple(warnings) + ("No ranking or weighted sustainability score is produced.",),
    )


def normalized_initial(process, reference_mass):
    """Explicit reference exercise only; never scales a whole tree or changes masses."""
    if process.analysis.batch_constrained is True:
        return (
            unknown(
                "s",
                "Initial linear reference normalization unavailable for a batch-constrained Process",
            ),
            unknown(
                "EUR",
                "Initial linear reference normalization unavailable for a batch-constrained Process",
            ),
        )
    mass = measured(reference_mass, "g", "Assumed reference input mass")
    productivity = [q for q in process.productivity if q.value is not None]
    duration = (
        product(
            mass, measured(productivity[0], "g/s", "Productivity"), "s", divisor=True
        )
        if len(productivity) == 1
        else unknown("s", "Ambiguous productivity")
    )
    note = "Theoretical linear mass-based initial Process normalization only; excludes setup/minimum batches, not isolated industrial batch execution time."
    return noted(duration, note), noted(
        process_cost(process, mass, duration).total, note
    )


@dataclass(frozen=True)
class ProjectAnalysis:
    names: tuple[tuple[str, str], ...]
    artifacts: tuple[object, ...]
    processes: tuple[ProcessAnalysis, ...]
    pathway: PathwayAnalysis


def analyze_project(tree, pathway=None):
    """One indexed batch for the Analysis interface; no traversal in widgets."""
    from .balances import artifact_balance

    graph = Topology(tree)
    results = []
    for process in tree.processes:
        inputs = graph.incoming[process.id]
        results.append(
            analyze_process(
                process,
                graph.nodes[inputs[0].source] if len(inputs) == 1 else None,
                [graph.nodes[e.target] for e in graph.outgoing[process.id]],
            )
        )
    return ProjectAnalysis(
        tuple((key, node.name) for key, node in graph.nodes.items()),
        tuple(artifact_balance(a) for a in tree.artifacts),
        tuple(results),
        analyze_pathway(tree, pathway),
    )
