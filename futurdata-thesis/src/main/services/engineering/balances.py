"""Artifact composition, transformation balance and terminal recovery."""

from dataclasses import dataclass

from .core import (
    Balance,
    Result,
    balance,
    measured,
    product,
    replace,
    scale,
    total,
    unknown,
)


@dataclass(frozen=True)
class ArtifactAnalysis:
    artifact_id: str
    mass: Result
    identified: Result
    unidentified: Result
    balance: Balance


def artifact_balance(artifact):
    mass = measured(artifact.mass, "g", artifact.name + ": total mass")
    portions = [
        measured(m.mass, "g", artifact.name + ": " + m.name + " mass")
        for m in artifact.materials
    ]
    identified = total(portions, "g", "No identified material masses recorded")
    unidentified = measured(
        artifact.unidentified_material_mass, "g", artifact.name + ": unidentified mass"
    )
    accounted = total((identified, unidentified), "g")
    percentages = []
    for material, portion in zip(artifact.materials, portions):
        percent = scale(product(portion, mass, "%", divisor=True), 100)
        # A partial composition must never look like a complete composition.
        if not accounted.complete:
            percent = replace(
                percent,
                complete=False,
                missing=tuple(dict.fromkeys((*percent.missing, *accounted.missing))),
            )
        percentages.append((material.name, percent))
    return ArtifactAnalysis(
        artifact.id,
        mass,
        identified,
        unidentified,
        balance(mass, accounted, percentages),
    )


def process_losses(process, output_ids=()):
    if process.mass_losses is None:
        return unknown("g", process.name + ": material losses not recorded")
    items = []
    for loss in process.mass_losses:
        if loss.output_artifact_id is not None:
            if loss.output_artifact_id in output_ids:
                continue
            items.append(
                unknown("g", "Loss refers to an Artifact that is not an output")
            )
        else:
            items.append(measured(loss.mass, "g", process.name + ": loss " + loss.name))
    return total(items, "g")


def process_balance(process, input_artifact, outputs):
    if input_artifact is None:
        return balance(
            unknown("g", "Input Artifact missing"),
            unknown("g", "Cannot evaluate outputs"),
        )
    inputs = [measured(input_artifact.mass, "g", input_artifact.name + ": input mass")]
    for resource in process.resources:
        if resource.kind == "incorporated_material":
            if resource.quantity is None:
                inputs.append(unknown("g", "Incorporated material mass missing"))
            else:
                try:
                    inputs.append(
                        measured(resource.quantity, "g", "Incorporated material mass")
                    )
                except ValueError:
                    inputs.append(
                        unknown("g", "Incorporated material requires mass units")
                    )
    outputs = tuple(outputs)
    accounted = [measured(a.mass, "g", a.name + ": output mass") for a in outputs]
    accounted.append(process_losses(process, {a.id for a in outputs}))
    return balance(total(inputs, "g"), total(accounted, "g"))


@dataclass(frozen=True)
class MaterialRecovery:
    material: str
    recovered: Result
    initial: Result
    yield_percent: Result
    purity: tuple[tuple[str, Result], ...]


@dataclass(frozen=True)
class RecoveryAnalysis:
    terminal_mass: Result
    unidentified: Result
    waste: Result
    materials: tuple[MaterialRecovery, ...]
    classifications: tuple[tuple[str, str], ...]
    warnings: tuple[str, ...]


def recovery_analysis(root, terminals):
    terminals = tuple(terminals)
    warnings = []
    recovered = {}
    initial = {}
    purity = {}
    for material in root.materials:
        initial.setdefault(material.material_type or material.name, []).append(
            measured(material.mass, "g", "Initial " + material.name)
        )
    unclassified = False
    waste = []
    for artifact in terminals:
        classification = artifact.recovery_classification
        if classification not in (
            "recovered_material",
            "reusable_component",
            "mixed_fraction",
            "waste",
            "unprocessed",
        ):
            unclassified = True
            warnings.append(
                artifact.name + ": terminal classification unknown; no recovery claim"
            )
        if classification == "waste":
            waste.append(measured(artifact.mass, "g", artifact.name + ": waste mass"))
        if classification != "recovered_material":
            continue
        composition = artifact_balance(artifact)
        for material in artifact.materials:
            key = material.material_type or material.name
            portion = measured(material.mass, "g", "Recovered " + material.name)
            recovered.setdefault(key, []).append(portion)
            percent = scale(product(portion, composition.mass, "%", divisor=True), 100)
            if (
                not composition.balance.accounted.complete
                or composition.balance.status == "Mass discrepancy"
            ):
                percent = replace(
                    percent,
                    complete=False,
                    missing=(*percent.missing, "Incomplete fraction composition"),
                )
            purity.setdefault(key, []).append((artifact.name, percent))
    entries = []
    for key in sorted(set(initial) | set(recovered)):
        amount = (
            total(recovered.get(key, []), "g")
            if not unclassified
            else total(
                (
                    *recovered.get(key, []),
                    unknown("g", "Some terminal classifications are unknown"),
                ),
                "g",
            )
        )
        baseline = total(initial.get(key, []), "g", "Initial material mass unknown")
        yield_result = scale(product(amount, baseline, "%", divisor=True), 100)
        if artifact_balance(root).balance.status == "Mass discrepancy":
            yield_result = replace(
                yield_result,
                complete=False,
                missing=(
                    *yield_result.missing,
                    "Initial composition has a mass discrepancy",
                ),
            )
        if yield_result.value is not None and yield_result.value > 100 + 1e-8:
            warnings.append(
                key
                + ": recovery yield exceeds 100%; inspect mass data and system boundary"
            )
        entries.append(
            MaterialRecovery(
                key, amount, baseline, yield_result, tuple(purity.get(key, []))
            )
        )
    waste_total = total(waste, "g")
    if unclassified:
        waste_total = replace(
            waste_total,
            complete=False,
            missing=(*waste_total.missing, "Unclassified terminals may include waste"),
        )
    return RecoveryAnalysis(
        total(
            [measured(a.mass, "g", a.name + ": terminal mass") for a in terminals],
            "g",
            "No terminal Artifacts",
        ),
        total(
            [
                measured(
                    a.unidentified_material_mass, "g", a.name + ": unidentified mass"
                )
                for a in terminals
            ],
            "g",
        ),
        waste_total,
        tuple(entries),
        tuple((a.id, a.recovery_classification or "unclassified") for a in terminals),
        tuple(warnings),
    )
