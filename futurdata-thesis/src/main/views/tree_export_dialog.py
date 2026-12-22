"""Export choices only; the controller owns execution and validation."""

import tkinter as tk
from tkinter import filedialog, ttk

from .dialog_layout import center_on_workspace
from .tree_forms import ScrollFrame


class TreeExportDialog(tk.Toplevel):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.title("Export separation documentation")
        self.controller = controller
        self.mode = tk.StringVar(self, "Selected pathway guide")
        self.format = tk.StringVar(self, "html")
        self.names = {p.name: p.id for p in controller.tree.pathways}
        self.pathway = tk.StringVar(
            self,
            controller.active_pathway().name if controller.active_pathway() else "",
        )
        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True)
        frame = ttk.Frame(scroll.body, padding=15)
        frame.pack(fill="both", expand=True)
        footer = ttk.Frame(self, padding=12)
        footer.pack(fill="x")
        for label, var, values in (
            (
                "Mode",
                self.mode,
                (
                    "Complete separation tree",
                    "Selected pathway guide",
                    "Engineering comparison",
                ),
            ),
            ("Format", self.format, ("html", "pptx", "docx", "md", "txt")),
            ("Named pathway for guide", self.pathway, tuple(self.names)),
        ):
            ttk.Label(frame, text=label).pack(anchor="w", pady=(8, 0))
            widget = ttk.Combobox(
                frame, textvariable=var, values=values, state="readonly", width=45
            )
            widget.pack(fill="x")
            widget.bind("<MouseWheel>", lambda e: "break")
        ttk.Label(
            frame, text="Comparison pathways (Ctrl/Shift to select at least two)"
        ).pack(anchor="w", pady=(10, 0))
        self.paths = tk.Listbox(
            frame, selectmode="extended", height=6, exportselection=False
        )
        self.paths.pack(fill="x")
        for name in self.names:
            self.paths.insert("end", name)
        ttk.Label(
            frame,
            text="Unresolved pathways cannot be exported as executable guides.\nEngineering data may be partial and will be labelled.",
            wraplength=390,
        ).pack(pady=12)
        self.engineering = tk.BooleanVar(self, True)
        self.images = tk.BooleanVar(self, True)
        self.overview = tk.BooleanVar(self, True)
        self.warnings = tk.BooleanVar(self, True)
        for text, variable in (
            ("Supplementary engineering details", self.engineering),
            ("Include images", self.images),
            ("Include AND-OR overview", self.overview),
            ("Include validation and scope notes", self.warnings),
        ):
            ttk.Checkbutton(frame, text=text, variable=variable).pack(
                anchor="w", pady=2
            )
        advanced = ttk.LabelFrame(
            frame, text="Advanced presentation options", padding=8
        )
        self.title_slide = tk.BooleanVar(self, True)
        self.summary = tk.BooleanVar(self, True)
        self.toc = tk.BooleanVar(self, True)
        self.tools_summary = tk.BooleanVar(self, True)
        self.safety_summary = tk.BooleanVar(self, True)
        self.component_details = tk.BooleanVar(self, True)
        for text, variable in (
            ("PPTX: title slide", self.title_slide),
            ("Office/MD/TXT: terminal summary", self.summary),
            ("Markdown/TXT: contents", self.toc),
            ("PPTX: tools overview", self.tools_summary),
            ("PPTX: safety overview", self.safety_summary),
            ("PPTX: Artifact detail supplements", self.component_details),
        ):
            ttk.Checkbutton(advanced, text=text, variable=variable).pack(anchor="w")
        self.number_options = {}
        for key, label, default in (
            ("groups_per_slide", "PPTX Processes per overview slide (1–4)", "1"),
            ("bom_rows_per_slide", "PPTX inventory rows per slide (5–12)", "9"),
            ("start_process", "Selected pathway excerpt: first Process", ""),
            ("end_process", "Selected pathway excerpt: last Process", ""),
            ("max_processes", "Selected pathway excerpt: maximum Processes", ""),
            (
                "processes_per_page",
                "Markdown: Processes per file (empty = one file)",
                "",
            ),
        ):
            row = ttk.Frame(advanced)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label, wraplength=330).pack(side="left")
            value = tk.StringVar(self, default)
            self.number_options[key] = value
            entry = ttk.Entry(row, textvariable=value, width=6)
            entry.pack(side="right")

        def toggle_advanced():
            if advanced.winfo_manager():
                advanced.pack_forget()
            else:
                advanced.pack(fill="x", pady=8)

        ttk.Button(frame, text="Advanced options", command=toggle_advanced).pack(
            anchor="w", pady=6
        )
        self.geometry("560x720")
        ttk.Button(footer, text="Export...", command=self.export).pack(side="right")
        ttk.Button(footer, text="Cancel", command=self.destroy).pack(
            side="right", padx=5
        )
        self.transient(parent)
        self.update_idletasks()
        center_on_workspace(self, parent)

    def export(self):
        mode = {
            "Complete separation tree": "tree",
            "Selected pathway guide": "pathway",
            "Engineering comparison": "comparison",
        }[self.mode.get()]
        fmt = self.format.get()
        pathway_ids = tuple(
            self.names[self.paths.get(i)] for i in self.paths.curselection()
        )
        if mode == "comparison" and len(pathway_ids) < 2:
            self.controller.status("Select at least two comparison pathways.", "error")
            return
        if mode == "pathway" and not self.pathway.get():
            self.controller.status("Select a named pathway.", "error")
            return
        from ..exporters.options import GuideOptions

        try:
            values = {
                key: int(value.get()) if value.get().strip() else None
                for key, value in self.number_options.items()
            }
            if any(
                values[key] is not None
                for key in ("start_process", "end_process", "max_processes")
            ) and (mode != "pathway" or fmt == "html"):
                raise ValueError(
                    "Process excerpts require a selected pathway and a static document format."
                )
            options = GuideOptions(
                include_engineering=self.engineering.get(),
                include_images=self.images.get(),
                include_overview=self.overview.get(),
                include_warnings=self.warnings.get(),
                include_title=self.title_slide.get(),
                include_summary=self.summary.get(),
                include_toc=self.toc.get(),
                include_tools_summary=self.tools_summary.get(),
                include_safety_summary=self.safety_summary.get(),
                include_component_details=self.component_details.get(),
                **values,
            )
        except (ValueError, TypeError) as error:
            self.controller.status(str(error), "error")
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension="." + fmt,
            filetypes=[(fmt.upper(), "*." + fmt)],
        )
        if path and self.controller.export_document_to(
            path, fmt, mode, self.names.get(self.pathway.get()), pathway_ids, options
        ):
            self.destroy()
