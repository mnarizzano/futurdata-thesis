"""Adapt historical Office presentation code, retaining native editable documents."""

from dataclasses import replace
from io import BytesIO

from pptx import Presentation
from pptx.util import Inches

from ..services.pptx_converter.pptx_core.exporters.pptx_exporter import (
    PPTXExporter as HistoricalPPTX,
)
from ..services.pptx_converter.pptx_core.options import (
    ExportOptions as HistoricalOptions,
)
from ..utils.text_layout import office_lines
from .model import image_uri, visible_indicators


class ProcedurePPTX(HistoricalPPTX):
    """Reuse the original theme, dimensions, typography, drawing and image-fit helpers."""

    def __init__(self):
        self.continuation_texts = []

    def _layout_text(self, slide, value, width, height, size, bold):
        text, fitted = super()._layout_text(slide, value, width, height, size, bold)
        floor = min(size, 12 if size >= 12 else size)
        if fitted >= floor:
            return text, fitted
        original = str(value)
        if original not in self.continuation_texts:
            self.continuation_texts.append(original)
        low, high = 0, len(original)
        while low < high:
            middle = (low + high + 1) // 2
            rows = office_lines(original[:middle] + "…", width * 72, floor, bold)
            if len(rows) * floor * 1.25 <= height * 72:
                low = middle
            else:
                high = middle - 1
        return chr(10).join(
            office_lines(original[:low] + "…", width * 72, floor, bold)
        ), floor

    def _bom_slides(self, prs, document, options):
        start = len(prs.slides)
        super()._bom_slides(prs, document, options)
        for slide in list(prs.slides)[start:]:
            for shape in slide.shapes:
                if shape.has_table:
                    for cell in shape.table.rows[0].cells:
                        if cell.text in ("Component", "ID"):
                            # Keep original cell formatting while changing the presentation label.
                            cell.text_frame.paragraphs[0].runs[0].text = (
                                "Artifact" if cell.text == "Component" else "No."
                            )

    def _picture(self, slide, value, source_dir, x, y, w, h):
        if not getattr(self, "include_images", True):
            return False
        return super()._picture(slide, value, source_dir, x, y, w, h)

    def _text(self, slide, text, *args, **kwargs):
        replacements = {
            "PRODUCT ID": "STARTING ARTIFACT",
            "Disassembly Guide": "Separation Guide",
            "Starting assembly:": "Starting Artifact:",
            "action group(s)": "Process(es)",
            "ACTION GROUPS": "PROCESSES",
            "BOM COMPONENTS": "OUTPUT ARTIFACTS",
            "Bill of Materials": "Output Artifact inventory",
            "Recovered components": "Terminal Artifacts (branch-specific)",
            "Action groups": "Processes",
            "action groups": "Processes",
            "Disassembly sequence": "Process overview",
            "Parent operation and atomic actions stay grouped.": "Processes and their internal instructions stay grouped.",
            "Output components and remaining assembly are shown.": "All AND outputs and continuing branches are shown.",
            "Source JSON is opened read-only and never modified.": "The active project is never modified during export.",
            "component information": "Artifact information",
        }
        text = str(text)
        for old, new in replacements.items():
            if text == old or old in (
                "action group(s)",
                "action groups",
                "Recovered components",
                "Action groups",
                "Parent operation and atomic actions stay grouped.",
                "Output components and remaining assembly are shown.",
                "Source JSON is opened read-only and never modified.",
                "component information",
            ):
                text = text.replace(old, new)
        if getattr(self, "mode", None) == "comparison" and text == "Separation Guide":
            text = "Engineering Comparison"
        return super()._text(slide, text, *args, **kwargs)

    def title_slide(self, prs, guide, options):
        historical = HistoricalOptions()
        super()._title_slide(prs, guide, list(guide.procedures), historical)
        slide = prs.slides[-1]
        if not options.include_images or not guide.product or not guide.product.images:
            for shape in list(slide.shapes):
                if shape.left >= Inches(8.9):
                    shape._element.getparent().remove(shape._element)
        self._text(slide, guide.scope_note, 0.85, 4.55, 11.5, 0.55, 13, False, "C7D4E3")

    def paragraphs(self, prs, kicker, title, paragraphs):
        lines = [
            line
            for text in paragraphs
            for line in (office_lines(str(text), 11.4 * 72 - 5, 17) or [""])
        ]
        for start in range(0, max(1, len(lines)), 12):
            slide = self._blank(prs)
            self._section_title(
                slide, kicker, title + (" — continued" if start else "")
            )
            self._rect(slide, 0.65, 1.8, 12, 4.9, self.WHITE, self.LINE)
            self._text(
                slide,
                "\n".join(lines[start : start + 12]),
                0.95,
                2.1,
                11.4,
                4.25,
                17,
                False,
                self.INK,
            )

    def preparation(self, prs, guide, options):
        tools = (
            [
                line
                for text in guide.tools_summary
                for line in office_lines("• " + text, 5.05 * 72 - 5, 14)
            ]
            if options.include_tools_summary
            else []
        )
        safety = (
            [
                line
                for text in guide.safety_summary
                for line in office_lines("• " + text, 5.05 * 72 - 5, 14)
            ]
            if options.include_safety_summary
            else []
        )
        pages = max(1, (max(len(tools), len(safety)) + 11) // 12)
        for page in range(pages):
            slide = self._blank(prs)
            self._section_title(
                slide,
                "Preparation",
                "Tools and safety notices" + (" — continued" if page else ""),
            )
            for x, label, rows, accent in (
                (0.65, "TOOLS REQUIRED", tools, self.TEAL),
                (6.8, "SAFETY NOTICES", safety, self.WARNING),
            ):
                self._rect(slide, x, 1.9, 5.85, 4.85, self.WHITE, self.LINE)
                self._text(slide, label, x + 0.3, 2.2, 5.05, 0.25, 11, True, accent)
                self._text(
                    slide,
                    chr(10).join(rows[page * 12 : (page + 1) * 12])
                    or "No additional records.",
                    x + 0.3,
                    2.65,
                    5.05,
                    3.65,
                    14,
                    False,
                    self.INK,
                )

    def outputs(self, slide, outputs, x=8.35, y=2.4, w=4.3, h=4.35):
        self._rect(slide, x, y, w, h, self.WHITE, self.LINE)
        self._text(
            slide,
            "AND — JOINT OUTPUTS",
            x + 0.22,
            y + 0.18,
            w - 0.44,
            0.28,
            10,
            True,
            self.TEAL,
        )
        cursor = y + 0.65
        for artifact in outputs:
            self._text(
                slide,
                artifact.name,
                x + 0.22,
                cursor,
                w - 0.44,
                0.5,
                14,
                True,
                self.INK,
            )
            role = "Continuing Artifact" if artifact.downstream else "Terminal Artifact"
            self._text(
                slide,
                role
                + (
                    " · " + artifact.weight_label
                    if artifact.mass is not None
                    and getattr(self, "component_details", True)
                    else ""
                ),
                x + 0.22,
                cursor + 0.5,
                w - 0.44,
                0.28,
                10,
                False,
                self.MUTED,
            )
            cursor += 0.92

    def procedure(self, prs, guide, p, options):
        scope = (
            "OR alternative at " + p.input.name
            if guide.mode == "tree" and p.input
            else "Selected separation Process"
        )
        if options.include_images and p.input and p.input.images:
            slide = self._blank(prs)
            self._section_title(
                slide,
                f"Process {p.index}",
                p.name,
                "Starting Artifact: " + p.input.name,
            )
            self._picture(slide, image_uri(p.input.images[0]), None, 0.7, 1.8, 7.2, 4.9)
            self.outputs(slide, p.outputs[:4], 8.3, 1.8, 4.3, 4.9)
        rows = []
        for number, instruction in enumerate(p.instructions, 1):
            instruction_text = instruction.text + (
                " | " + "; ".join(instruction.details) if instruction.details else ""
            )
            lines = office_lines(instruction_text, 6.2 * 72 - 5, 14) or [""]
            for offset in range(0, len(lines), 3):
                rows.append(
                    (
                        str(number) if not offset else str(number) + "…",
                        "\n".join(lines[offset : offset + 3]),
                    )
                )
        if not rows:
            rows = [
                ("", p.description or "Instruction details have not been recorded.")
            ]
        for start in range(0, len(rows), 3):
            slide = self._blank(prs)
            self._section_title(
                slide,
                f"Process {p.index}",
                p.name + (" — continued" if start else ""),
                scope,
            )
            self._rect(slide, 0.65, 1.7, 12, 0.48, self.SKY, self.SKY)
            self._text(
                slide,
                "Starting Artifact: " + (p.input.name if p.input else "Not recorded"),
                0.9,
                1.81,
                11.5,
                0.26,
                11,
                True,
                self.INK,
            )
            self._rect(slide, 0.65, 2.4, 7.45, 4.35, self.WHITE, self.LINE)
            self._text(
                slide,
                "ORDERED INSTRUCTIONS",
                0.95,
                2.66,
                6.8,
                0.26,
                10,
                True,
                self.TEAL,
            )
            y = 3.12
            for number, text in rows[start : start + 3]:
                self._rect(slide, 0.95, y, 0.4, 0.4, self.TEAL, self.TEAL)
                self._text(
                    slide, number, 0.98, y + 0.04, 0.35, 0.28, 11, True, self.WHITE
                )
                self._text(slide, text, 1.5, y, 6.2, 0.88, 14, False, self.INK)
                y += 1.02
            self.outputs(slide, p.outputs[:4])
        for offset in range(4, len(p.outputs), 4):
            slide = self._blank(prs)
            self._section_title(
                slide, f"Process {p.index}", p.name, "AND outputs — continued"
            )
            self.outputs(slide, p.outputs[offset : offset + 4], 0.7, 1.8, 11.9, 4.9)
        if p.tools:
            self.paragraphs(
                prs,
                f"Process {p.index} — preparation",
                p.name,
                ["Tools and resources: " + ", ".join(p.tools)],
            )
        if options.include_images:
            pictures = [
                (image_uri(im), "Instruction " + str(n) + ": " + i.text[:100])
                for n, i in enumerate(p.instructions, 1)
                for im in i.images
            ]
            pictures += (
                [
                    (
                        image_uri(im),
                        "Additional starting Artifact view: " + p.input.name,
                    )
                    for im in p.input.images[1:]
                ]
                if p.input
                else []
            )
            pictures += [
                (image_uri(im), "Process illustration: " + p.name) for im in p.images
            ]
            pictures += [
                (image_uri(im), "AND output: " + a.name)
                for a in p.outputs
                for im in a.images
            ]
            for offset in range(0, len(pictures), 3):
                slide = self._blank(prs)
                self._section_title(
                    slide,
                    f"Process {p.index}",
                    p.name,
                    "Instruction and output illustrations",
                )
                self._image_gallery(
                    slide, pictures[offset : offset + 3], None, 0.7, 1.8, 11.9, 4.9
                )
        if options.include_engineering and options.include_component_details:
            artifact_rows = [
                a.name + " — " + label + ": " + value
                for a in ((p.input,) if p.input else ()) + p.outputs
                for label, value in a.facts
            ]
            if artifact_rows:
                self.paragraphs(
                    prs, f"Process {p.index} — Artifact data", p.name, artifact_rows
                )
        if options.include_engineering:
            self.paragraphs(
                prs,
                f"Process {p.index} — engineering",
                p.name,
                [k + ": " + v for k, v in (*p.indicators, *p.details)],
            )
        if p.safety:
            self.paragraphs(prs, f"Process {p.index} — safety", p.name, list(p.safety))


def pptx_guide(report, path, options):
    guide = report.guide
    renderer = ProcedurePPTX()
    renderer.mode = guide.mode
    renderer.include_images = options.include_images
    renderer.component_details = options.include_component_details
    prs = Presentation()
    prs.slide_width = Inches(renderer.WIDTH)
    prs.slide_height = Inches(renderer.HEIGHT)
    if options.include_title and guide.product:
        renderer.title_slide(prs, guide, options)
    if options.include_overview and guide.product:
        renderer._overview_slide(
            prs,
            replace(guide, product=replace(guide.product, display_id="Root"))
            if guide.product
            else guide,
            list(guide.procedures),
        )
    if (
        options.include_tools_summary or options.include_safety_summary
    ) and guide.mode != "comparison":
        renderer.preparation(prs, guide, options)
    if options.include_overview and guide.mode == "tree":
        renderer.paragraphs(
            prs,
            "AND-OR overview",
            guide.title,
            [guide.scope_note]
            + [
                b.name
                + " — "
                + ("OR alternatives: " if len(b.alternatives) > 1 else "Process: ")
                + ", ".join(name for _, name in b.alternatives)
                for b in guide.branches
            ],
        )
    if guide.mode == "tree" and options.include_overview and options.include_images:
        for p in guide.procedures:
            for picture in p.diagrams:
                slide = renderer._blank(prs)
                renderer._section_title(slide, "AND-OR branch overview", p.name)
                renderer._picture(slide, image_uri(picture), None, 0.7, 1.8, 11.9, 4.9)
    if guide.mode == "comparison":
        for route in guide.routes:
            renderer.paragraphs(
                prs,
                "Pathway comparison",
                route.name,
                [k + ": " + v for k, v in route.indicators] + list(route.notes),
            )
    else:
        if options.groups_per_slide > 1:
            for start in range(0, len(guide.procedures), options.groups_per_slide):
                batch = guide.procedures[start : start + options.groups_per_slide]
                renderer._grouped_step_slide(
                    prs,
                    guide,
                    list(batch),
                    HistoricalOptions(groups_per_slide=options.groups_per_slide),
                )
        for procedure in guide.procedures:
            renderer.procedure(prs, guide, procedure, options)
    if options.include_summary and guide.product:
        renderer._bom_slides(
            prs, guide, HistoricalOptions(bom_rows_per_slide=options.bom_rows_per_slide)
        )
    if (
        options.include_summary
        and guide.mode == "pathway"
        and guide.routes
        and options.include_engineering
    ):
        renderer.paragraphs(
            prs,
            "Pathway engineering summary",
            guide.routes[0].name,
            [k + ": " + v for k, v in visible_indicators(guide.routes[0].indicators)],
        )
    if options.include_warnings and guide.warnings:
        renderer.paragraphs(
            prs, "Validation and scope", guide.title, list(guide.warnings)
        )
    if not prs.slides:
        renderer.paragraphs(prs, "Separation guide", guide.title, [guide.scope_note])
    for text in tuple(renderer.continuation_texts):
        renderer.paragraphs(
            prs, "Continued source text", "Full recorded wording", [text]
        )
    if options.include_summary and guide.product:
        renderer._closing_slide(prs, guide, list(guide.procedures))
    for n, slide in enumerate(prs.slides, 1):
        renderer._footer(slide, guide.title, n, len(prs.slides))
    prs.save(path)


def docx_guide(report, path, options):
    """Preserve historical Word defaults/headings/images, adding numbered procedures."""
    from docx import Document
    from docx.shared import Inches as WordInches
    from PIL import Image

    doc = Document()
    g = report.guide
    doc.add_heading(
        ("Engineering comparison: " if g.mode == "comparison" else "Separation guide: ")
        + g.title,
        0,
    )
    doc.add_paragraph(g.scope_note)

    def image(picture, width=5.5):
        if not options.include_images:
            return
        with Image.open(BytesIO(picture.content)) as loaded:
            w, h = loaded.size
        factor = min(width / w, 5.7 / h)
        doc.add_picture(
            BytesIO(picture.content),
            width=WordInches(w * factor),
            height=WordInches(h * factor),
        )
        if picture.caption:
            doc.paragraphs[-1].paragraph_format.keep_with_next = True
            caption = doc.add_paragraph(picture.caption, style="Caption")
            caption.paragraph_format.keep_together = True

    if g.product:
        doc.add_heading("Starting Artifact", 1)
        doc.add_paragraph(g.product.name)
        for im in g.product.images:
            image(im)
        for label, value in g.product.facts:
            doc.add_paragraph(label + ": " + value)
    if options.include_overview:
        doc.add_heading("AND-OR separation tree overview", 1)
        for branch in g.branches:
            doc.add_paragraph(
                branch.name
                + " — "
                + ("OR alternatives" if len(branch.alternatives) > 1 else "Process"),
                style="Heading 2",
            )
            for key, name in branch.alternatives:
                p = next(p for p in g.procedures if p.id == key)
                doc.add_paragraph(
                    name + " → AND: " + ", ".join(a.name for a in p.outputs),
                    style="List Bullet",
                )
    if g.mode == "comparison":
        for route in g.routes:
            doc.add_heading(route.name, 1)
            table = doc.add_table(rows=1, cols=2)
            table.style = "Table Grid"
            table.rows[0].cells[0].text = "Indicator"
            table.rows[0].cells[1].text = "Value"
            for label, value in route.indicators:
                row = table.add_row().cells
                row[0].text = label
                row[1].text = value
            for note in route.notes:
                doc.add_paragraph(note)
    else:
        for p in g.procedures:
            if g.mode == "tree" and p.index > 1 and len(p.alternatives) > 1:
                doc.add_page_break()
            doc.add_heading(f"Process {p.index}: {p.name}", 1)
            if g.mode == "tree":
                doc.add_paragraph(
                    "OR alternative at "
                    + (p.input.name if p.input else "input")
                    + "; mutually exclusive with its sibling Processes."
                )
            doc.add_paragraph(
                "Input Artifact: " + (p.input.name if p.input else "Not recorded")
            )
            if p.input:
                for im in p.input.images:
                    image(im)
            if p.description:
                doc.add_paragraph(p.description)
            if p.tools:
                doc.add_paragraph("Tools required: " + ", ".join(p.tools))
            doc.add_heading("Ordered instructions", 2)
            for n, instruction in enumerate(p.instructions, 1):
                paragraph = doc.add_paragraph(f"{n}. {instruction.text}")
                paragraph.paragraph_format.keep_together = True
                for detail in instruction.details:
                    doc.add_paragraph(detail)
                for im in instruction.images:
                    image(im, 4.5)
            for im in p.images:
                doc.add_paragraph("Process illustration")
                image(im, 4.5)
            doc.add_heading("AND — jointly produced output Artifacts", 2)
            for output in p.outputs:
                paragraph = doc.add_paragraph(output.name, style="Heading 3")
                paragraph.paragraph_format.keep_with_next = True
                doc.add_paragraph(
                    ("Intermediate / continuing" if output.downstream else "Terminal")
                    + " Artifact"
                    + (" · " + output.weight_label if output.mass is not None else "")
                )
                if output.material:
                    doc.add_paragraph("Materials: " + output.material)
                for im in output.images:
                    image(im, 4.5)
            if g.mode == "tree" and options.include_overview:
                for im in p.diagrams:
                    image(im, 6)
            if options.include_engineering:
                doc.add_heading("Engineering information", 2)
                for label, value in (*p.indicators, *p.details):
                    doc.add_paragraph(label + ": " + value)
            if p.safety:
                doc.add_heading("Safety and preconditions", 2)
                for notice in p.safety:
                    doc.add_paragraph(notice, style="List Bullet")
    if options.include_summary:
        doc.add_heading("Terminal Artifact summary", 1)
        doc.add_paragraph("Terminal status does not establish recovery.")
        for a in g.bill_of_materials:
            doc.add_paragraph(
                a.name + (" · " + a.weight_label if a.mass is not None else ""),
                style="List Bullet",
            )
        if g.mode == "pathway" and g.routes and options.include_engineering:
            for label, value in visible_indicators(g.routes[0].indicators):
                doc.add_paragraph(label + ": " + value)
    if options.include_warnings and g.warnings:
        doc.add_heading("Validation and scope", 1)
        for warning in g.warnings:
            doc.add_paragraph(warning)
    doc.save(path)
