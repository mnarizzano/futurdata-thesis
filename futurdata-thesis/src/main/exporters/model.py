"""Immutable presentation records prepared from the canonical tree, never a graph model."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ReportImage:
    content: bytes
    extension: str
    caption: str
    owner_id: str


@dataclass(frozen=True)
class ReportTable:
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class ReportSection:
    title: str
    paragraphs: tuple[str, ...] = ()
    tables: tuple[ReportTable, ...] = ()
    images: tuple[ReportImage, ...] = ()
    level: int = 1
    diagram: str = ""


@dataclass(frozen=True)
class TreeReport:
    title: str
    mode: str
    project_json: str
    artifact_ids: tuple[str, ...]
    process_ids: tuple[str, ...]
    connection_ids: tuple[str, ...]
    sections: tuple[ReportSection, ...]
    calculations: tuple[object, ...]
    warnings: tuple[str, ...]
    grading_artifacts: tuple[tuple[str, str], ...]
    comparable: bool = False
    guide: object | None = None


@dataclass(frozen=True)
class ArtifactCard:
    """Immutable output-facing Artifact data, with historical template aliases."""

    id: str
    name: str
    mass: float | None
    unit: str
    material: str
    role: str
    classification: str | None
    images: tuple[ReportImage, ...]
    downstream: tuple[str, ...]
    facts: tuple[tuple[str, str], ...] = ()
    color: str | None = None
    display_id: str | None = None

    @property
    def node_id(self):
        return self.display_id or self.id

    @property
    def weight(self):
        return self.mass

    @property
    def weight_unit(self):
        return self.unit

    @property
    def weight_label(self):
        return f"{self.mass:g} {self.unit}" if self.mass is not None else "Not recorded"

    @property
    def image(self):
        return image_uri(self.images[0]) if self.images else None

    @property
    def quality(self):
        return None

    @property
    def destination(self):
        return self.classification

    @property
    def measured_weight_label(self):
        return "Not recorded"

    @property
    def kept_whole(self):
        return self.classification == "reusable_component"


@dataclass(frozen=True)
class InstructionCard:
    id: str
    text: str
    tools: tuple[str, ...]
    images: tuple[ReportImage, ...]
    details: tuple[str, ...]

    @property
    def image(self):
        return image_uri(self.images[0]) if self.images else None


@dataclass(frozen=True)
class ProcedureCard:
    """Prepared Process information shared by every format-specific renderer."""

    id: str
    index: int
    name: str
    input: ArtifactCard | None
    instructions: tuple[InstructionCard, ...]
    outputs: tuple[ArtifactCard, ...]
    tools: tuple[str, ...]
    safety: tuple[str, ...]
    description: str
    purpose: str
    images: tuple[ReportImage, ...]
    indicators: tuple[tuple[str, str], ...]
    details: tuple[tuple[str, str], ...]
    alternatives: tuple[str, ...]
    diagrams: tuple[ReportImage, ...] = ()

    @property
    def source(self):
        return self.input

    @property
    def operation(self):
        return self.name

    @property
    def actions(self):
        return self.instructions

    @property
    def tools_required(self):
        return self.tools

    @property
    def all_tools(self):
        return self.tools

    @property
    def all_safety_notices(self):
        return self.safety

    @property
    def continues_as(self):
        return tuple(a for a in self.outputs if a.downstream)

    @property
    def image(self):
        return image_uri(self.images[0]) if self.images else None


@dataclass(frozen=True)
class BranchCard:
    artifact_id: str
    name: str
    alternatives: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class RouteCard:
    id: str
    name: str
    choices: tuple[tuple[str, str], ...]
    process_ids: tuple[str, ...]
    terminal_ids: tuple[str, ...]
    complete: bool
    indicators: tuple[tuple[str, str], ...]
    notes: tuple[str, ...]


@dataclass(frozen=True)
class ProcedureGuide:
    """Read-only export representation, not a second editable domain model.

    Legacy-named properties adapt restored templates without introducing old
    Component/Step/Action entities into the canonical project.
    """

    title: str
    mode: str
    product: ArtifactCard | None
    artifacts: tuple[ArtifactCard, ...]
    procedures: tuple[ProcedureCard, ...]
    branches: tuple[BranchCard, ...]
    routes: tuple[RouteCard, ...]
    selected_choices: tuple[tuple[str, str], ...]
    terminals: tuple[ArtifactCard, ...]
    warnings: tuple[str, ...]
    scope_note: str
    overview_svg: str
    root_ids: tuple[str, ...]
    valid_for_execution: bool

    @property
    def steps(self):
        return self.procedures

    @property
    def depth_mode(self):
        return (
            "complete AND-OR tree"
            if self.mode == "tree"
            else "named pathway comparison"
            if self.mode == "comparison"
            else "selected pathway"
        )

    @property
    def schema_version(self):
        return "3.0"

    @property
    def bill_of_materials(self):
        if self.mode != "tree":
            return tuple(
                replace(a, display_id=str(i)) for i, a in enumerate(self.terminals, 1)
            )
        parents = {a.id: p.name for p in self.procedures for a in p.outputs}
        return tuple(
            replace(
                a, name=parents.get(a.id, "Root") + " → " + a.name, display_id=str(i)
            )
            for i, a in enumerate(self.terminals, 1)
        )

    @property
    def keep_whole_ids(self):
        return tuple(a.id for a in self.terminals if a.kept_whole)

    @property
    def validation_issues(self):
        return ()

    def position_of(self, procedure):
        return self.procedures.index(procedure)

    def source_for_step(self, position):
        source = self.procedures[position].input
        return source, "explicit" if source is not None else "unspecified_branch"

    @property
    def source_dir(self):
        return None

    @property
    def tools_summary(self):
        return tuple(dict.fromkeys(t for p in self.procedures for t in p.tools))

    @property
    def safety_summary(self):
        return tuple(dict.fromkeys(t for p in self.procedures for t in p.safety))

    @staticmethod
    def lookup_label(kind, value):
        return str(value) if value else "Not recorded"


def image_uri(image):
    import base64

    return "data:image/png;base64," + base64.b64encode(image.content).decode("ascii")


def quantity_text(q):
    if q.value is None:
        return None
    text = f"{q.value:g} {q.unit} ({q.status.value})"
    if q.uncertainty is not None:
        text += f" ± {q.uncertainty:g} {q.unit}"
    return text


def visible_indicators(rows):
    """Suppress repetitive unavailable totals in guides; comparisons retain missing-data cells."""
    return tuple(
        (label, value) for label, value in rows if not value.startswith("Unknown")
    )
