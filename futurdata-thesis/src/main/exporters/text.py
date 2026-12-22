"""Recovered Markdown organization and TXT conventions, with canonical terminology."""

import hashlib

from ..services.md_exporter import md_utils as md
from .model import visible_indicators


def image_name(image):
    return hashlib.sha256(image.content).hexdigest() + ".png"


def text_guide(
    report,
    options,
    markdown=False,
    assets="assets",
    page_procedures=None,
    page_navigation=(),
    first_page=True,
    last_page=True,
    process_links=None,
):
    guide = report.guide
    procedures = guide.procedures if page_procedures is None else page_procedures
    lines = []

    def heading(level, text):
        if markdown:
            lines.extend([md.heading(level, text), ""])
        else:
            lines.extend(
                [
                    text.upper() if level < 3 else text,
                    ("=" if level == 1 else "-") * 70,
                    "",
                ]
            )

    def paragraph(text):
        lines.extend([text, ""])

    def visuals(images, name):
        if options.include_images and markdown:
            for im in images:
                lines.extend([md.image(name, assets + "/" + image_name(im)), ""])

    def bullet(text):
        lines.append("- " + text if markdown else "  - " + text)

    if not markdown:
        lines.append("=" * 70)
    heading(
        1,
        ("Separation Guide — " if markdown else "")
        + guide.title
        + ("" if markdown else " — SEPARATION WIZARD"),
    )
    paragraph(guide.scope_note)
    if page_navigation:
        paragraph(" | ".join(page_navigation))
    if guide.product and first_page:
        heading(2, "Starting Artifact")
        paragraph(
            ("**" if markdown else "") + guide.product.name + ("**" if markdown else "")
        )
        for label, value in guide.product.facts:
            bullet(f"{label}: {value}")
        lines.append("")
        visuals(guide.product.images, guide.product.name)
    if guide.mode == "tree" and options.include_overview and first_page:
        heading(2, "AND-OR tree overview")
        for branch in guide.branches:
            paragraph(
                (
                    "OR alternatives at "
                    if len(branch.alternatives) > 1
                    else "Process at "
                )
                + branch.name
            )
            for key, name in branch.alternatives:
                p = next(p for p in guide.procedures if p.id == key)
                label = (
                    f"[{name}]({(process_links or {}).get(p.id, '#process-' + str(p.index))})"
                    if markdown
                    else name
                )
                bullet(label + " → AND: " + ", ".join(a.name for a in p.outputs))
            lines.append("")
    if markdown and first_page and options.include_summary and guide.terminals:
        heading(2, "Output Artifact inventory")
        rows = [
            [
                a.name,
                a.weight_label if a.mass is not None else "—",
                a.material or "—",
                a.role,
            ]
            for a in guide.bill_of_materials
        ]
        lines.extend(md.table(["Artifact", "Mass", "Material", "Role"], rows))
        lines.append("")
    if options.include_toc:
        heading(2, "Contents")
        for p in procedures:
            bullet(
                f"[Process {p.index} — {p.name}](#process-{p.index})"
                if markdown
                else f"Process {p.index}: {p.name}"
            )
        lines.append("")
    for p in procedures:
        if markdown:
            lines.extend([f'<a id="process-{p.index}"></a>', ""])
        heading(2, f"Process {p.index} — {p.name}")
        if guide.mode == "tree":
            paragraph(
                "OR alternative at "
                + (p.input.name if p.input else "unrecorded input")
                + "; not a consecutive operation after other alternatives."
            )
        paragraph("Input Artifact: " + (p.input.name if p.input else "Not recorded"))
        if p.input:
            visuals(p.input.images, p.input.name)
        if p.description:
            paragraph(p.description)
        if p.tools:
            paragraph("Tools required: " + ", ".join(p.tools))
        heading(3, "Ordered instructions")
        for n, i in enumerate(p.instructions, 1):
            lines.append(f"{n}. {i.text}" if markdown else f"  {n}. {i.text}")
            for detail in i.details:
                lines.append("   " + detail)
            if i.tools:
                lines.append("   Tools: " + ", ".join(i.tools))
            if options.include_images and markdown:
                lines.extend(
                    "   " + md.image(i.text, assets + "/" + image_name(im))
                    for im in i.images
                )
        if not p.instructions:
            paragraph("Instruction details have not been recorded.")
        lines.append("")
        if p.images:
            heading(3, "Process illustrations")
            visuals(p.images, p.name)
        heading(3, "AND — jointly produced output Artifacts")
        for output in p.outputs:
            description = (
                output.name
                + " — "
                + ("Intermediate / continuing" if output.downstream else "Terminal")
            )
            if output.mass is not None:
                description += "; " + output.weight_label
            if output.material:
                description += "; " + output.material
            bullet(description)
            visuals(output.images, output.name)
            if output.downstream:
                targets = [
                    candidate
                    for candidate in guide.procedures
                    if candidate.id in output.downstream
                ]
                lines.append(
                    "  Continue with: "
                    + ", ".join(
                        f"[{t.name}]({(process_links or {}).get(t.id, '#process-' + str(t.index))})"
                        if markdown
                        else t.name
                        for t in targets
                    )
                )
        lines.append("")
        if guide.mode == "tree" and options.include_overview:
            visuals(p.diagrams, "AND-OR branch overview")
        if options.include_engineering:
            heading(3, "Engineering information")
            for label, value in (*p.indicators, *p.details):
                bullet(f"{label}: {value}")
        if p.safety:
            heading(3, "Safety and preconditions")
            for notice in p.safety:
                bullet(notice)
            lines.append("")
    if options.include_summary and last_page:
        heading(2, "Terminal Artifact summary")
        paragraph(
            "Terminal status alone does not establish recovery. All selected AND branches are included."
        )
        for artifact in () if markdown else guide.bill_of_materials:
            bullet(
                artifact.name
                + (" — " + artifact.weight_label if artifact.mass is not None else "")
                + (
                    "; " + artifact.classification
                    if artifact.classification
                    else "; recovery not classified"
                )
            )
        lines.append("")
        if guide.mode == "pathway" and guide.routes and options.include_engineering:
            heading(3, "Selected pathway engineering summary")
            for label, value in visible_indicators(guide.routes[0].indicators):
                bullet(f"{label}: {value}")
            for note in guide.routes[0].notes:
                bullet("Note: " + note)
    if options.include_warnings and guide.warnings and first_page:
        heading(2, "Validation and scope")
        for warning in guide.warnings:
            bullet(warning)
    if page_navigation:
        paragraph(" | ".join(page_navigation))
    return "\n".join(lines).rstrip() + "\n"


def comparison_text(report, options, markdown=False):
    guide = report.guide
    lines = [
        ("# " if markdown else "") + "Engineering comparison — " + guide.title,
        "",
        guide.scope_note,
        "",
    ]
    if not markdown:
        lines.insert(1, "=" * 70)
    for route in guide.routes:
        lines.extend(
            [
                ("## " if markdown else "") + route.name,
                "-" * 70 if not markdown else "",
                "",
            ]
        )
        lines.append(
            "Choices: "
            + (
                "Complete within the modeled boundary"
                if route.complete
                else "Incomplete"
            )
        )
        lines.extend(f"- {label}: {value}" for label, value in route.indicators)
        lines.extend("- Note: " + note for note in route.notes)
        lines.append("")
    lines.extend(["Limitations", *("- " + warning for warning in guide.warnings)])
    return "\n".join(lines).rstrip() + "\n"
