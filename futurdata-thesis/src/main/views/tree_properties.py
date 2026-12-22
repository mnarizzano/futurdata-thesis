"""Tabbed structured properties. All widgets edit private copies until commands apply."""

import tkinter as tk
from copy import deepcopy
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk

from ..domain import Artifact
from .tree_forms import RecordForm, RecordsEditor, ScrollFrame


class TreePropertiesPanel(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=8, width=410)
        self.pack_propagate(False)
        self.controller = controller
        self.node_id = None
        self.snapshot = None
        self.summary = ttk.Label(
            self, text="Select an Artifact or Process.", wraplength=380
        )
        self.summary.pack(anchor="w", pady=6)
        self.image_box = ttk.LabelFrame(self, text="Images", padding=6)
        self.image_preview = ttk.Label(self.image_box, text="No image attached")
        self.image_preview.pack(pady=(0, 5))
        controls = ttk.Frame(self.image_box)
        controls.pack(fill="x")
        self.add_image_button = ttk.Button(
            controls, text="Add image...", command=self.add_image
        )
        self.replace_image_button = ttk.Button(
            controls, text="Replace image...", command=self.replace_image
        )
        self.remove_image_button = ttk.Button(
            controls, text="Remove image", command=self.remove_image
        )
        for button in (
            self.add_image_button,
            self.replace_image_button,
            self.remove_image_button,
        ):
            button.pack(side="left", expand=True, fill="x", padx=1)
        self.image_photo = None
        self.visual_editor = None
        self.form = ttk.Frame(self)
        self.tabs = None
        self.sections = {}
        self.name = tk.StringVar(self)
        self.entry = ttk.Entry(self.form, textvariable=self.name)
        self.apply_button = ttk.Button(
            self, text="Apply properties", command=self.apply
        )
        self.forms = []
        self.extra = {}

    def load(self, node=None, edge_count=0):
        self.node_id = node.id if node is not None else None
        if node is None:
            self.snapshot = None
            self.image_box.pack_forget()
            self.visual_editor = None
            self.image_photo = None
            self.form.pack_forget()
            self.apply_button.pack_forget()
            self.summary.configure(
                text=f"{edge_count} connection(s) selected."
                if edge_count
                else "Select an Artifact or Process."
            )
            return
        artifact = isinstance(node, Artifact)
        role = (
            self.controller.tree.artifact_role(node.id).capitalize()
            if artifact
            else "Process"
        )
        self.summary.configure(
            text=f"{'Artifact / ' + role if artifact else 'Process'}\nOccurrence: {node.id}"
        )
        if self.snapshot == node and self.form.winfo_ismapped():
            return
        self.snapshot = deepcopy(node)
        if self.form.winfo_manager():
            self.image_box.pack(fill="x", pady=(0, 6), before=self.form)
        else:
            self.image_box.pack(fill="x", pady=(0, 6))
        self.visual_editor = None
        self.form.pack(fill="both", expand=True)
        for widget in self.form.winfo_children():
            widget.destroy()
        self.tabs = ttk.Notebook(self.form)
        self.tabs.pack(fill="both", expand=True)
        self.forms, self.sections, self.extra = [], {}, {}
        groups = (
            [
                (
                    "General",
                    (
                        "name",
                        "id",
                        "artifact_type_id",
                        "recovery_classification",
                        "quantity",
                        "color",
                        "brand",
                        "model",
                    ),
                ),
                ("Mass", ("mass", "unidentified_material_mass")),
                ("Materials", ("materials",)),
                ("Physical", ("physical",)),
                ("Visual", ("visuals",)),
            ]
            if artifact
            else [
                (
                    "General",
                    (
                        "name",
                        "id",
                        "code",
                        "execution_order",
                        "version",
                        "method",
                        "description",
                        "purpose",
                        "expected_result",
                        "visuals",
                    ),
                ),
                ("Instructions", ("instructions",)),
                ("Resources", ("resources", "energy")),
                ("Analysis", ("analysis",)),
                ("Time", ("timing", "productivity")),
                ("Safety", ("safety",)),
                ("Costs", ("costs",)),
                ("Impact", ("environment", "mass_losses")),
                ("Errors", ("corrective_actions",)),
            ]
        )
        engineering = None
        for title, names in groups:
            target = self.tabs
            if not artifact and title not in ("General", "Instructions"):
                if engineering is None:
                    engineering = ttk.Notebook(self.tabs)
                    self.tabs.add(engineering, text="Engineering")
                target = engineering
            scroll = ScrollFrame(target)
            target.add(scroll, text=title)
            editor = RecordForm(scroll.body, node, self.controller, names=names)
            editor.pack(fill="both", expand=True)
            self.forms.append(editor)
            self.sections[title] = editor
            if "visuals" in editor.editors:
                self.visual_editor = editor.editors["visuals"][0]
            if title == "General":
                self.name = editor.fields["name"]
                self.entry = editor.editors["name"][0]
                self.entry.bind("<Return>", lambda e: self.apply())
            if artifact and title in ("General", "Physical"):
                for key in (
                    ("description", "additional_notes")
                    if title == "General"
                    else ("dimensions",)
                ):
                    ttk.Label(
                        scroll.body, text=key.replace("_", " ").capitalize()
                    ).pack(anchor="w")
                    text = tk.Text(scroll.body, height=3, wrap="word")
                    text.insert("1.0", node.extensions.get(key, ""))
                    text.pack(fill="x", pady=5)
                    self.extra[key] = text
            for descendant in self.descendants(editor):
                if isinstance(descendant, RecordsEditor):
                    # An instruction/material/image operation is itself an undoable edit.
                    descendant.on_change = self.apply
                elif not isinstance(descendant, (tk.Text, ttk.Treeview)):
                    scroll.protect_wheel(descendant)
        self.show_image_preview()
        self.apply_button.pack(fill="x", pady=6)

    def primary_image_index(self):
        """Match the canvas convention: 3D model references are not photographs."""
        if self.visual_editor is not None:
            return next(
                (
                    index
                    for index, visual in enumerate(self.visual_editor.records)
                    if visual.kind not in ("model", "3d", "model3d")
                ),
                None,
            )
        return None

    def show_image_preview(self):
        index = self.primary_image_index()
        self.image_photo = None
        self.image_preview.configure(image="", text="No image attached")
        state = "normal" if index is not None else "disabled"
        self.replace_image_button.configure(state=state)
        self.remove_image_button.configure(state=state)
        if index is None:
            return
        reference = self.visual_editor.records[index]
        try:
            with Image.open(self.controller.image_path(reference.path)) as source:
                image = ImageOps.exif_transpose(source).convert("RGBA")
                image.thumbnail((220, 100), Image.Resampling.LANCZOS)
                self.image_photo = ImageTk.PhotoImage(image, master=self)
            self.image_preview.configure(image=self.image_photo, text="")
        except (OSError, ValueError, Image.DecompressionBombError):
            self.image_preview.configure(
                text="Image unavailable — replace it to choose another file"
            )

    def add_image(self):
        if self.visual_editor is not None:
            self.visual_editor.attach_image()

    def replace_image(self):
        index = self.primary_image_index()
        if index is not None:
            self.visual_editor.attach_image(replace_index=index)

    def remove_image(self):
        index = self.primary_image_index()
        if index is not None:
            self.visual_editor.table.selection_set(str(index))
            self.visual_editor.remove()

    @staticmethod
    def descendants(parent):
        pending = list(parent.winfo_children())
        while pending:
            widget = pending.pop()
            yield widget
            pending.extend(widget.winfo_children())

    def collect(self):
        if self.snapshot is None:
            return None
        candidate = deepcopy(self.snapshot)
        for form in self.forms:
            proposed = form.collect()
            for name in form.editors:
                setattr(candidate, name, deepcopy(getattr(proposed, name)))
        for key, widget in self.extra.items():
            value = widget.get("1.0", "end-1c").strip()
            if value or key in candidate.extensions:
                candidate.extensions[key] = value
        return candidate

    def apply(self):
        if self.node_id is None:
            return
        try:
            candidate = self.collect()
        except (ValueError, TypeError) as error:
            self.controller.status(str(error), "error")
            return
        self.controller.apply_node_properties(self.node_id, candidate)
