"""Named-pathway widgets consuming controller-prepared state. User callbacks send selections to the controller; this View does not traverse or mutate the graph."""

import tkinter as tk
from tkinter import simpledialog, ttk

from .tree_forms import ScrollFrame


class PathwayPanel(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=6)
        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True)
        parent = scroll.body
        self.controller = controller
        self.names, self.artifacts, self.alternatives = {}, {}, {}
        self.last_canvas_selection = None
        self.pathway = tk.StringVar(self)
        self.mode = tk.StringVar(self, "Complete tree")
        ttk.Label(parent, text="Display").pack(anchor="w")
        mode = ttk.Combobox(
            parent,
            textvariable=self.mode,
            state="readonly",
            values=("Complete tree", "Selected pathway"),
            width=18,
        )
        mode.pack(fill="x", pady=3)
        mode.bind(
            "<<ComboboxSelected>>",
            lambda e: controller.set_display_mode(
                "selected" if self.mode.get() == "Selected pathway" else "complete"
            ),
        )
        mode.bind("<MouseWheel>", lambda e: "break")
        ttk.Label(parent, text="Named pathway").pack(anchor="w", pady=(8, 0))
        self.pathway_combo = ttk.Combobox(
            parent, textvariable=self.pathway, state="readonly", width=18
        )
        self.pathway_combo.pack(fill="x", pady=3)
        self.pathway_combo.bind(
            "<<ComboboxSelected>>",
            lambda e: controller.activate_pathway(self.names.get(self.pathway.get())),
        )
        self.pathway_combo.bind("<MouseWheel>", lambda e: "break")
        controls = ttk.Frame(parent)
        controls.pack(fill="x")
        for index, (name, callback) in enumerate(
            (
                ("New", self.create),
                ("Rename", self.rename),
                ("Duplicate", self.duplicate),
                ("Delete", controller.delete_pathway),
                ("Clear choices", controller.clear_pathway),
            )
        ):
            ttk.Button(controls, text=name, command=callback, width=9).grid(
                row=index // 2, column=index % 2, sticky="ew", padx=1, pady=2
            )
        ttk.Separator(self).pack(fill="x", pady=8)
        ttk.Label(parent, text="Artifact with alternatives").pack(anchor="w")
        self.artifact = tk.StringVar(self)
        self.artifact_combo = ttk.Combobox(
            parent, textvariable=self.artifact, state="readonly", width=18
        )
        self.artifact_combo.pack(fill="x", pady=3)
        self.artifact_combo.bind(
            "<<ComboboxSelected>>", lambda e: self.refresh_options()
        )
        self.artifact_combo.bind("<MouseWheel>", lambda e: "break")
        self.alternative = tk.StringVar(self)
        self.alternative_combo = ttk.Combobox(
            parent, textvariable=self.alternative, state="readonly", width=18
        )
        self.alternative_combo.pack(fill="x", pady=3)
        self.alternative_combo.bind("<<ComboboxSelected>>", lambda e: self.choose())
        self.alternative_combo.bind("<MouseWheel>", lambda e: "break")
        self.summary = ttk.Label(
            parent,
            text="Create or select a named pathway.",
            wraplength=195,
            justify="left",
        )
        self.summary.pack(fill="x", pady=10)
        ttk.Label(
            parent,
            text="Green: included\nGray: excluded\nAll AND outputs are included.",
            wraplength=195,
            foreground="#526170",
        ).pack(anchor="w")

    def create(self):
        name = simpledialog.askstring(
            "New pathway", "Pathway name:", parent=self.winfo_toplevel()
        )
        if name is not None:
            self.controller.create_pathway(name)

    def rename(self):
        active = self.controller.active_pathway()
        if active:
            name = simpledialog.askstring(
                "Rename pathway",
                "Pathway name:",
                initialvalue=active.name,
                parent=self.winfo_toplevel(),
            )
            if name is not None:
                self.controller.rename_pathway(name)

    def duplicate(self):
        active = self.controller.active_pathway()
        if active:
            name = simpledialog.askstring(
                "Duplicate pathway",
                "Name of copy:",
                initialvalue=active.name + " copy",
                parent=self.winfo_toplevel(),
            )
            if name is not None:
                self.controller.duplicate_pathway(name)

    def refresh(self):
        state = self.controller.pathway_panel_state(
            self.artifacts.get(self.artifact.get()), self.last_canvas_selection
        )
        self.names = state["names"]
        self.pathway_combo.configure(values=list(self.names))
        self.pathway.set(state["active_name"])
        self.mode.set(state["mode"])
        self.artifacts = state["artifacts"]
        self.artifact_combo.configure(values=list(self.artifacts))
        self.last_canvas_selection = state["selection"]
        self.artifact.set(state["target_name"])
        self.refresh_options()
        self.summary.configure(text=state["summary"])

    def refresh_options(self):
        key = self.artifacts.get(self.artifact.get())
        self.alternatives, chosen = self.controller.pathway_options(key)
        self.alternative_combo.configure(
            values=["Choose an alternative...", *self.alternatives]
        )
        self.alternative.set(chosen)

    def choose(self):
        artifact = self.artifacts.get(self.artifact.get())
        process = self.alternatives.get(self.alternative.get())
        if artifact and process:
            self.controller.choose_pathway_process(artifact, process)
