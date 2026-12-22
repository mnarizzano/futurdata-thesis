"""Canonical export orchestration; each recovered format keeps its own presentation."""

import os
import tempfile
from dataclasses import replace
from html import escape
from pathlib import Path

from .html import html_guide
from .office import docx_guide, pptx_guide
from .options import GuideOptions
from .text import comparison_text, image_name, text_guide

FORMATS = {
    "html": ".html",
    "pptx": ".pptx",
    "docx": ".docx",
    "md": ".md",
    "txt": ".txt",
}


def html_comparison(report, options):
    from ..services.html_exporter.styles import get_styles

    g = report.guide
    cards = []
    for route in g.routes:
        rows = "".join(
            "<tr><td>" + escape(k) + "</td><td>" + escape(v) + "</td></tr>"
            for k, v in route.indicators
        )
        cards.append(
            "<section class='engineering-panel'><h2>"
            + escape(route.name)
            + "</h2><p>"
            + (
                "Choices resolved within modeled boundary"
                if route.complete
                else "Incomplete choices"
            )
            + "</p><table class='summary-table'><tr><th>Indicator</th><th>Value</th></tr>"
            + rows
            + "</table>"
            + "".join("<p>" + escape(n) + "</p>" for n in route.notes)
            + "</section>"
        )
    notes = (
        "".join("<p>" + escape(w) + "</p>" for w in g.warnings)
        if options.include_warnings
        else ""
    )
    return (
        "<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>"
        + escape(g.title)
        + " — Engineering comparison</title><style>"
        + get_styles()
        + ".engineering-panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:24px;margin:20px 0;overflow:auto}.summary-table{min-width:0}td{overflow-wrap:anywhere}body{padding:24px}</style><main class='content'><div class='step-kicker'>ENGINEERING COMPARISON — SEPARATE REPORT MODE</div><h1>"
        + escape(g.title)
        + "</h1><p>"
        + escape(g.scope_note)
        + "</p>"
        + "".join(cards)
        + "<section class='engineering-panel'><h2>Assumptions and limitations</h2>"
        + notes
        + "</section></main></html>"
    )


def html_report(report, options=None):
    options = options or GuideOptions()
    return (
        html_comparison(report, options)
        if report.mode == "comparison"
        else html_guide(report, options)
    )


def text_report(report, markdown=False, assets="assets", options=None):
    options = options or GuideOptions()
    return (
        comparison_text(report, options, markdown)
        if report.mode == "comparison"
        else text_guide(report, options, markdown, assets)
    )


def docx_report(report, path, options=None):
    return docx_guide(report, path, options or GuideOptions())


def pptx_report(report, path, options=None):
    return pptx_guide(report, path, options or GuideOptions())


def report_images(report):
    g = report.guide
    images = [im for a in g.artifacts for im in a.images]
    images.extend(im for p in g.procedures for im in (*p.images, *p.diagrams))
    images.extend(im for p in g.procedures for i in p.instructions for im in i.images)
    return {image_name(im): im for im in images}


def excerpt(report, options):
    g = report.guide
    if (
        options.start_process is None
        and options.end_process is None
        and options.max_processes is None
    ):
        return report
    if report.mode != "pathway":
        raise ValueError("Process ranges apply only to selected-pathway excerpts")
    selected = tuple(
        p
        for p in g.procedures
        if (options.start_process is None or p.index >= options.start_process)
        and (options.end_process is None or p.index <= options.end_process)
    )
    if options.max_processes is not None:
        selected = selected[: options.max_processes]
    if not selected:
        raise ValueError("The export range contains no Processes")
    note = "Excerpt only: some Processes are omitted. Engineering summary describes the complete selected pathway, not this excerpt."
    identifiers = {p.id for p in selected}
    branches = tuple(
        replace(
            b,
            alternatives=tuple(
                pair for pair in b.alternatives if pair[0] in identifiers
            ),
        )
        for b in g.branches
        if any(pair[0] in identifiers for pair in b.alternatives)
    )
    return replace(
        report,
        guide=replace(
            g,
            procedures=selected,
            branches=branches,
            scope_note=g.scope_note + " " + note,
            warnings=(*g.warnings, note),
            valid_for_execution=False,
        ),
    )


class TreeDocumentExportService:
    """Prepare an isolated report and dispatch it to a format renderer. Format options affect presentation; they never alter pathway or project state."""

    FORMATS = FORMATS

    def prepare(self, tree, **options):
        from .preparation import build_tree_report

        return build_tree_report(tree, **options)

    def export(self, tree, output_path, format_id, options=None, **preparation):
        presentation = {
            key: preparation.pop(key)
            for key in list(preparation)
            if key in GuideOptions.__dataclass_fields__
        }
        if options is not None and presentation:
            raise ValueError("Use either options or presentation keywords")
        options = options or GuideOptions(**presentation)
        return self.write(
            self.prepare(tree, **preparation), output_path, format_id, options
        )

    def write(self, report, output_path, format_id, options=None):
        options = options or GuideOptions()
        report = excerpt(report, options)
        fmt = format_id.lower()
        if fmt not in FORMATS:
            raise ValueError("Unsupported export format")
        destination = Path(output_path).expanduser().with_suffix(FORMATS[fmt])
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            suffix=FORMATS[fmt], dir=destination.parent
        )
        os.close(descriptor)
        try:
            if fmt in ("html", "md", "txt"):
                assets = destination.stem + "-assets"
                if fmt == "md" and options.include_images:
                    images = report_images(report)
                    if images:
                        directory = destination.parent / assets
                        directory.mkdir(exist_ok=True)
                        for name, image in images.items():
                            (directory / name).write_bytes(image.content)
                content = (
                    html_report(report, options)
                    if fmt == "html"
                    else text_report(report, fmt == "md", assets, options)
                )
                if (
                    fmt == "md"
                    and options.processes_per_page
                    and report.mode != "comparison"
                ):
                    procedures = report.guide.procedures
                    groups = [
                        procedures[i : i + options.processes_per_page]
                        for i in range(0, len(procedures), options.processes_per_page)
                    ] or [()]
                    names = [destination.name] + [
                        destination.stem + f"-{i + 1}.md" for i in range(1, len(groups))
                    ]
                    links = {
                        p.id: names[i] + "#process-" + str(p.index)
                        for i, group in enumerate(groups)
                        for p in group
                    }
                    for i, group in enumerate(groups):
                        navigation = []
                        if i:
                            navigation.append(f"[← Previous page]({names[i - 1]})")
                        if i + 1 < len(groups):
                            navigation.append(f"[Next page →]({names[i + 1]})")
                        page = text_guide(
                            report,
                            options,
                            True,
                            assets,
                            group,
                            navigation,
                            i == 0,
                            i == len(groups) - 1,
                            links,
                        )
                        if i == 0:
                            content = page
                        else:
                            (destination.parent / names[i]).write_text(
                                page, encoding="utf-8"
                            )
                Path(temporary).write_text(content, encoding="utf-8")
            elif fmt == "docx":
                docx_report(report, temporary, options)
            else:
                pptx_report(report, temporary, options)
            os.replace(temporary, destination)
        finally:
            if Path(temporary).exists():
                Path(temporary).unlink()
        return str(destination.resolve())
