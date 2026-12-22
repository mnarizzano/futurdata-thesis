"""Typed form widgets editing private copies; no domain mutation or persistence."""

from __future__ import annotations

import tkinter as tk
from copy import deepcopy
from dataclasses import fields, is_dataclass
from enum import Enum
from tkinter import filedialog, simpledialog, ttk
from typing import get_args, get_origin, get_type_hints

from PIL import Image, ImageOps, ImageTk

from ..domain import (
    CatalogReference,
    CorrectiveAction,
    CostEntry,
    Instruction,
    MassLoss,
    MaterialEntry,
    Quantity,
    Resource,
    VisualReference,
    Waste,
)
from ..domain.values import new_id
from .dialog_layout import center_on_workspace

UNITS = {
    "mass": ("mg", "g", "kg", "t"),
    "time": ("s", "min", "h"),
    "productivity": ("g/s", "kg/h", "t/h"),
    "energy": ("Wh", "kWh", "MJ", "kWh/kg", "kWh/t"),
    "cost": ("EUR", "EUR/h", "EUR/kg", "EUR/t", "EUR/execution", "EUR/batch"),
    "count": ("1",),
    "power": ("W", "kW"),
    "emissions": ("g CO2e", "kg CO2e", "kg CO2e/kg", "kg CO2e/t"),
    "factor": ("kg CO2e/kWh",),
    "resource": ("1", "g", "kg", "t", "Wh", "kWh"),
}
LABELS = {
    "id": "Identifier",
    "catalog_id": "Catalog reference",
    "mass": "Mass",
    "artifact_type_id": "Reusable type identifier",
    "continue_when": "Continue when",
    "ppe": "Personal protective equipment",
    "material_type": "Type / alloy / grade",
}
MULTILINE = {
    "text",
    "description",
    "purpose",
    "expected_result",
    "notes",
    "characteristics",
    "constituent_components",
    "assembly",
    "connections",
    "problem",
    "correction",
    "recovery",
    "calculation_method",
    "caption",
}
CHOICES = {
    "kind": ("tool", "equipment", "consumable", "personnel", "incorporated_material"),
    "recovery_classification": (
        "recovered_material",
        "reusable_component",
        "mixed_fraction",
        "waste",
        "unprocessed",
    ),
    "energy_method": ("recorded", "range", "power"),
    "energy_carrier": ("electricity", "fuel", "other"),
    "basis": ("fixed", "mass", "hourly", "batch"),
    "category": (
        "labor",
        "operation",
        "consumables",
        "energy",
        "ordinary maintenance",
        "extraordinary maintenance",
        "depreciation",
        "other",
        "total",
    ),
}


def label(name):
    return LABELS.get(name, name.replace("_", " ").capitalize())


def optional_type(hint):
    args = get_args(hint)
    return (
        (next(item for item in args if item is not type(None)), True)
        if type(None) in args
        else (hint, False)
    )


class ScrollFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, width=350, height=430)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=bar.set)
        self.body = ttk.Frame(self.canvas, padding=8)
        self.window = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.window, width=e.width),
        )

    def protect_wheel(self, widget):
        def scroll(event):
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
            return "break"

        widget.bind("<MouseWheel>", scroll)


class QuantityForm(ttk.LabelFrame):
    def __init__(
        self, parent, value, title="Measurement", unit_group=None, optional=False
    ):
        super().__init__(parent, text=title, padding=6)
        self.original = deepcopy(value)
        self.optional = optional
        self.recorded = tk.BooleanVar(self, value is not None)
        value = value or Quantity(
            unit="1" if unit_group in ("count", "resource") else "g"
        )
        if unit_group is None:
            unit_group = (
                "time"
                if value.unit in UNITS["time"]
                else "energy"
                if value.unit in UNITS["energy"]
                else "productivity"
                if value.unit in UNITS["productivity"]
                else "cost"
                if value.unit in UNITS["cost"]
                else "power"
                if value.unit in UNITS["power"]
                else "emissions"
                if value.unit in UNITS["emissions"]
                else "factor"
                if value.unit in UNITS["factor"]
                else "count"
                if value.unit == "1"
                else "mass"
            )
        self.vars = {}
        if optional:
            ttk.Checkbutton(
                self, text="Record measurement", variable=self.recorded
            ).pack(anchor="w")
        for name, choices in (
            ("value", None),
            ("unit", UNITS[unit_group]),
            (
                "status",
                (
                    "unknown",
                    "measured",
                    "estimated",
                    "assumed",
                    "calculated",
                    "not_applicable",
                ),
            ),
            ("uncertainty", None),
            ("method", None),
            ("source", None),
            ("calculation_basis", None),
            ("origin", ("reported", "calculated")),
        ):
            row = ttk.Frame(self)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label(name), width=15).pack(side="left")
            current = getattr(value, name)
            current = current.value if isinstance(current, Enum) else current
            var = tk.StringVar(self, "" if current is None else str(current))
            self.vars[name] = var
            widget = (
                ttk.Combobox(
                    row, textvariable=var, values=choices, state="readonly", width=17
                )
                if choices
                else ttk.Entry(row, textvariable=var, width=19)
            )
            widget.pack(side="left", fill="x", expand=True)
            if choices:
                widget.bind("<MouseWheel>", lambda e: "break")

    def collect(self):
        if self.optional and not self.recorded.get():
            return None
        values = {key: value.get().strip() for key, value in self.vars.items()}
        for key in ("value", "uncertainty"):
            values[key] = float(values[key]) if values[key] else None
        if values["value"] is None and values["status"] != "not_applicable":
            values["status"] = "unknown"
        for key in ("method", "source", "calculation_basis"):
            values[key] = values[key] or None
        return Quantity(**values)


class CatalogPicker(ttk.Frame):
    def __init__(self, parent, value, controller, kind="tool"):
        super().__init__(parent)
        self.controller, self.kind = controller, kind
        self.original = deepcopy(value) if value is not None else CatalogReference()
        self.var = tk.StringVar(self, self.original.name)
        self.rows = []
        self.chosen = False
        self.combo = ttk.Combobox(self, textvariable=self.var, postcommand=self.refresh)
        self.combo.pack(side="left", fill="x", expand=True)
        self.combo.bind("<MouseWheel>", lambda e: "break")
        self.combo.bind("<<ComboboxSelected>>", lambda e: setattr(self, "chosen", True))
        if kind != "color":
            ttk.Button(self, text="+", width=3, command=self.add).pack(side="right")
        self.refresh()

    def refresh(self):
        methods = {
            "tool": "get_all_tools",
            "material": "get_all_materials",
            "color": "get_all_colors",
        }
        self.rows = getattr(self.controller.catalog, methods[self.kind])()
        self.display_rows = {
            (
                row["name"]
                + (" [project]" if str(row["id"]).startswith("project:") else "")
            ): row
            for row in self.rows
        }
        self.combo.configure(values=list(self.display_rows))

    def add(self):
        name = simpledialog.askstring(
            "New " + self.kind, "Name:", parent=self.winfo_toplevel()
        )
        if name:
            try:
                self.controller.create_catalog(self.kind, name)
                self.refresh()
                self.var.set(name)
            except ValueError as error:
                self.controller.status(str(error), "error")

    def collect(self):
        name = self.var.get().strip()
        match = self.display_rows.get(name)
        if match is not None:
            name = match["name"]
        if (
            name == self.original.name
            and self.original.catalog_id is not None
            and not self.chosen
        ):
            return deepcopy(self.original)
        return CatalogReference(
            name=name, catalog_id=str(match["id"]) if match else None
        )


class MaterialForm(ttk.Frame):
    def __init__(self, parent, record, controller):
        super().__init__(parent)
        self.record, self.controller = deepcopy(record), controller
        self.picker = CatalogPicker(
            self,
            CatalogReference(record.name, record.catalog_id),
            controller,
            "material",
        )
        self.picker.pack(fill="x", pady=5)
        ttk.Button(
            self, text="Use selected catalog material", command=self.use_catalog
        ).pack(anchor="w")
        self.vars, self.combos, self.rows = {}, {}, {}
        for key in ("category", "subcategory", "material_type"):
            ttk.Label(self, text=label(key)).pack(anchor="w", pady=(5, 0))
            var = tk.StringVar(self, getattr(record, key) or "")
            combo = ttk.Combobox(self, textvariable=var)
            combo.pack(fill="x")
            ttk.Button(
                self,
                text="New " + label(key),
                command=lambda name=key: self.new_hierarchy(name),
            ).pack(anchor="e")
            combo.bind("<MouseWheel>", lambda e: "break")
            combo.bind(
                "<<ComboboxSelected>>", lambda e, name=key: self.hierarchy_changed(name)
            )
            combo.configure(postcommand=self.refresh_hierarchy)
            self.vars[key], self.combos[key] = var, combo
        self.other = RecordForm(
            self,
            record,
            controller,
            names=("identification_method", "classification_level", "mass"),
        )
        self.other.pack(fill="x")
        self.refresh_hierarchy()

    def refresh_hierarchy(self):
        catalog = self.controller.catalog
        categories = catalog.get_all_material_categories()
        category = next(
            (row for row in categories if row["name"] == self.vars["category"].get()),
            None,
        )
        subs = catalog.get_subcategories_by_category(category["id"]) if category else []
        sub = next(
            (row for row in subs if row["name"] == self.vars["subcategory"].get()), None
        )
        types = (
            catalog.get_types_by_category(category["id"], sub["id"] if sub else None)
            if category
            else []
        )
        self.rows = {
            "category": categories,
            "subcategory": subs,
            "material_type": types,
        }
        for key, rows in self.rows.items():
            self.combos[key].configure(values=[row["name"] for row in rows])

    def new_hierarchy(self, key):
        name = simpledialog.askstring(
            "New " + label(key), "Name:", parent=self.winfo_toplevel()
        )
        if not name:
            return
        try:
            self.refresh_hierarchy()
            category = next(
                (
                    row
                    for row in self.rows["category"]
                    if row["name"] == self.vars["category"].get()
                ),
                None,
            )
            sub = next(
                (
                    row
                    for row in self.rows["subcategory"]
                    if row["name"] == self.vars["subcategory"].get()
                ),
                None,
            )
            values = {}
            kind = (
                "category"
                if key == "category"
                else "subcategory"
                if key == "subcategory"
                else "type"
            )
            if kind != "category":
                values["category_id"] = category["id"] if category else None
            if kind == "type":
                values["subcategory_id"] = sub["id"] if sub else None
            self.controller.create_catalog(kind, name, **values)
            self.vars[key].set(name)
            self.hierarchy_changed(key)
        except ValueError as error:
            self.controller.status(str(error), "error")

    def hierarchy_changed(self, key):
        if key == "category":
            self.vars["subcategory"].set("")
            self.vars["material_type"].set("")
        elif key == "subcategory":
            self.vars["material_type"].set("")
        self.refresh_hierarchy()

    def use_catalog(self):
        reference = self.picker.collect()
        row = next(
            (row for row in self.picker.rows if str(row["id"]) == reference.catalog_id),
            None,
        )
        if row:
            for field, column in (
                ("category", "category_name"),
                ("subcategory", "subcategory_name"),
                ("material_type", "type_name"),
            ):
                self.vars[field].set(row.get(column) or "")
            self.refresh_hierarchy()

    def collect(self):
        record = self.other.collect()
        reference = self.picker.collect()
        record.name, record.catalog_id = reference.name, reference.catalog_id
        for key, var in self.vars.items():
            setattr(record, key, var.get().strip() or None)
        return record


class VisualForm(ttk.Frame):
    def __init__(self, parent, record, controller):
        super().__init__(parent)
        self.controller = controller
        self.record = deepcopy(record)
        self.path = tk.StringVar(self, record.path)
        ttk.Entry(self, textvariable=self.path, state="readonly").pack(fill="x")
        ttk.Button(self, text="Choose / replace image...", command=self.choose).pack(
            anchor="w", pady=5
        )
        self.kind = tk.StringVar(self, record.kind)
        kind = ttk.Combobox(
            self,
            textvariable=self.kind,
            state="readonly",
            values=("photograph", "drawing", "model3d"),
        )
        kind.pack(fill="x")
        kind.bind("<MouseWheel>", lambda e: "break")
        self.caption = tk.Text(self, height=3, wrap="word")
        self.caption.insert("1.0", record.caption or "")
        self.caption.pack(fill="x", pady=5)
        self.preview = ttk.Label(self)
        self.photo = None
        self.show_preview()

    def choose(self):
        path = filedialog.askopenfilename(
            parent=self.winfo_toplevel(),
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.gif")],
        )
        if path:
            try:
                self.path.set(self.controller.prepare_image(path))
                self.show_preview()
            except ValueError as error:
                self.controller.status(str(error), "error")

    def show_preview(self):
        self.preview.pack_forget()
        path = self.controller.image_path(self.path.get())
        try:
            with Image.open(path) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
                image.thumbnail((220, 130))
                self.photo = ImageTk.PhotoImage(image, master=self)
            self.preview.configure(image=self.photo)
            self.preview.pack(pady=5)
        except (OSError, ValueError, Image.DecompressionBombError):
            self.photo = None

    def collect(self):
        if not self.path.get():
            raise ValueError("Choose an image")
        return VisualReference(
            self.path.get(), self.kind.get(), self.caption.get("1.0", "end-1c") or None
        )


class RecordDialog(tk.Toplevel):
    def __init__(self, parent, record, controller, context=""):
        super().__init__(parent)
        self.title("Edit " + type(record).__name__)
        self.result = None
        self.transient(parent.winfo_toplevel())
        self.geometry("520x650")
        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True)
        if isinstance(record, MaterialEntry):
            self.form = MaterialForm(scroll.body, record, controller)
        elif isinstance(record, VisualReference):
            self.form = VisualForm(scroll.body, record, controller)
        elif isinstance(record, CatalogReference):
            self.form = CatalogPicker(
                scroll.body, record, controller, context or "tool"
            )
        elif isinstance(record, Quantity):
            self.form = QuantityForm(scroll.body, record, unit_group=context or None)
        else:
            self.form = RecordForm(scroll.body, record, controller)
        self.form.pack(fill="both", expand=True)
        controls = ttk.Frame(self, padding=6)
        controls.pack(fill="x")

        def accept():
            try:
                self.result = self.form.collect()
            except (ValueError, TypeError) as error:
                controller.status(str(error), "error")
                return
            self.destroy()

        ttk.Button(controls, text="Apply", command=accept).pack(side="right")
        ttk.Button(controls, text="Cancel", command=self.destroy).pack(
            side="right", padx=5
        )
        self.update_idletasks()
        center_on_workspace(self, parent)
        previous_grab = self.grab_current()
        self.grab_set()
        self.wait_window()
        if previous_grab is not None and previous_grab.winfo_exists():
            previous_grab.grab_set()


class RecordsEditor(ttk.LabelFrame):
    def __init__(
        self,
        parent,
        records,
        item_type,
        controller,
        title="",
        context="",
        optional=False,
    ):
        super().__init__(parent, text=title, padding=5)
        self.records, self.item_type = deepcopy(records or []), item_type
        self.controller, self.context = controller, context
        self.on_change = None
        self.optional = optional
        self.known = tk.BooleanVar(self, records is not None)
        if optional:
            ttk.Checkbutton(
                self,
                text="Recorded (uncheck for unknown)",
                variable=self.known,
                command=self.changed,
            ).pack(anchor="w")
        columns = (
            (
                "name",
                "category",
                "subcategory",
                "material_type",
                "mass",
                "unit",
                "status",
                "identification_method",
            )
            if item_type is MaterialEntry
            else ("text", "target", "tools", "duration", "repetitions")
            if item_type is Instruction
            else ("description",)
        )
        self.columns = columns
        self.table = ttk.Treeview(
            self, columns=columns, show="headings", height=5, selectmode="browse"
        )
        for column in columns:
            self.table.heading(column, text=label(column))
            self.table.column(
                column,
                width=300 if column == "text" else 160 if column == "name" else 120,
                minwidth=80,
                stretch=False,
            )
        self.table.pack(fill="x", expand=True)
        bar = ttk.Scrollbar(self, orient="horizontal", command=self.table.xview)
        bar.pack(fill="x")
        self.table.configure(xscrollcommand=bar.set)
        controls = ttk.Frame(self)
        controls.pack(fill="x")
        for index, (text, action) in enumerate(
            (
                ("Add", self.add),
                ("Edit", self.edit),
                ("Remove", self.remove),
                ("Duplicate", self.duplicate),
                ("Up", lambda: self.move(-1)),
                ("Down", lambda: self.move(1)),
            )
        ):
            ttk.Button(controls, text=text, width=9, command=action).grid(
                row=index // 3, column=index % 3, sticky="ew", padx=1, pady=2
            )
        self.table.bind("<Double-1>", lambda e: self.edit())
        self.preview = ttk.Label(self) if item_type is VisualReference else None
        self.photo = None
        self.table.bind("<<TreeviewSelect>>", lambda e: self.show_preview())
        self.render()

    def show_preview(self):
        if self.preview is None:
            return
        self.preview.pack_forget()
        index = self.index()
        index = 0 if index is None else index
        if index >= len(self.records):
            return
        try:
            with Image.open(
                self.controller.image_path(self.records[index].path)
            ) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
                image.thumbnail((220, 110))
                self.photo = ImageTk.PhotoImage(image, master=self)
            self.preview.configure(image=self.photo)
            self.preview.pack(pady=5)
        except (OSError, ValueError, Image.DecompressionBombError):
            self.photo = None

    def render(self):
        self.table.delete(*self.table.get_children())
        for index, record in enumerate(self.records):
            if isinstance(record, MaterialEntry):
                values = (
                    record.name,
                    record.category,
                    record.subcategory,
                    record.material_type,
                    record.mass.value,
                    record.mass.unit,
                    record.mass.status.value,
                    record.identification_method,
                )
            elif isinstance(record, Instruction):
                duration = (
                    ""
                    if record.duration.value is None
                    else f"{record.duration.value} {record.duration.unit}"
                )
                values = (
                    f"{index + 1}. {record.text}",
                    record.target,
                    ", ".join(tool.name for tool in record.tools),
                    duration,
                    record.repetitions,
                )
            else:
                value = (
                    record.path
                    if isinstance(record, VisualReference)
                    else record.name
                    if isinstance(record, CatalogReference)
                    else f"{record.value if record.value is not None else 'Unknown'} {record.unit}"
                    if isinstance(record, Quantity)
                    else f"{record.category}: {record.amount.value if record.amount.value is not None else 'Unknown'} {record.amount.unit} [{record.amount.status.value}]"
                    if isinstance(record, CostEntry)
                    else f"{record.kind}: {record.reference.name}"
                    if isinstance(record, Resource)
                    else f"{record.name}: {record.mass.value if record.mass.value is not None else 'Unknown'} {record.mass.unit}"
                    if isinstance(record, (MassLoss, Waste))
                    else record.problem
                    if isinstance(record, CorrectiveAction)
                    else str(record)
                )
                values = (value,)
            self.table.insert(
                "",
                "end",
                iid=str(index),
                values=tuple("" if item is None else item for item in values),
            )
        self.show_preview()

    def index(self):
        selected = self.table.selection()
        return int(selected[0]) if selected else None

    def changed(self, selection=None):
        self.render()
        if selection is not None:
            self.table.selection_set(str(selection))
        if self.on_change:
            self.on_change()

    def edit_record(self, record):
        return RecordDialog(self, record, self.controller, self.context).result

    def attach_image(self, replace_index=None):
        """Choose an image directly; upload remains a controller responsibility.

        Cancelling the chooser leaves the draft and command history untouched.
        Replacement preserves the existing caption and representation kind.
        """
        path = filedialog.askopenfilename(
            parent=self.winfo_toplevel(),
            title="Choose image",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        try:
            reference = self.controller.prepare_image(path)
        except (OSError, ValueError) as error:
            self.controller.status(str(error), "error")
            return
        if replace_index is None:
            self.records.append(VisualReference(reference))
        else:
            record = deepcopy(self.records[replace_index])
            record.path = reference
            self.records[replace_index] = record
        self.known.set(True)
        self.changed()

    def add(self):
        defaults = {"energy": "kWh", "productivity": "kg/h", "mass": "g"}
        if self.item_type is Quantity:
            record = Quantity(unit=defaults.get(self.context, "g"))
        elif self.item_type is VisualReference:
            record = VisualReference("")
        else:
            record = self.item_type()
        result = self.edit_record(record)
        if result is not None:
            self.records.append(result)
            self.known.set(True)
            self.changed()

    def edit(self):
        index = self.index()
        if index is not None:
            result = self.edit_record(deepcopy(self.records[index]))
            if result is not None:
                self.records[index] = result
                self.changed()

    def remove(self):
        index = self.index()
        if index is not None:
            self.records.pop(index)
            self.changed()

    def duplicate(self):
        index = self.index()
        if index is not None:
            record = deepcopy(self.records[index])
            if hasattr(record, "id"):
                record.id = new_id()
            self.records.insert(index + 1, record)
            self.changed()

    def move(self, offset):
        index = self.index()
        if index is not None and 0 <= index + offset < len(self.records):
            self.records[index], self.records[index + offset] = (
                self.records[index + offset],
                self.records[index],
            )
            self.changed(index + offset)

    def collect(self):
        return deepcopy(self.records) if not self.optional or self.known.get() else None


class RecordForm(ttk.Frame):
    def __init__(self, parent, record, controller, names=None):
        super().__init__(parent)
        self.record, self.controller = deepcopy(record), controller
        self.fields, self.editors = {}, {}
        hints = get_type_hints(type(record))
        for field in fields(record):
            name = field.name
            if (names is not None and name not in names) or name in (
                "extensions",
                "calculated_results",
            ):
                continue
            value = getattr(record, name)
            hint, optional = optional_type(hints[name])
            heading = label(name)
            if name == "id":
                ttk.Label(self, text=heading + ": " + str(value), wraplength=320).pack(
                    anchor="w", pady=4
                )
                continue
            if isinstance(value, Quantity) or hint is Quantity:
                widget = QuantityForm(
                    self,
                    value,
                    heading,
                    unit_group="resource" if name == "quantity" else None,
                    optional=optional,
                )
                getter = widget.collect
            elif name == "color" or hint is CatalogReference:
                ttk.Label(self, text=heading).pack(anchor="w")
                widget = CatalogPicker(
                    self, value, controller, "color" if name == "color" else "tool"
                )
                getter = lambda w=widget, old=value: (
                    (w.collect() if w.var.get().strip() else None)
                    if old is None
                    else w.collect()
                )
            elif get_origin(hint) is list:
                item_type = get_args(hint)[0]
                if item_type is str:
                    ttk.Label(self, text=heading + " (one per line)").pack(anchor="w")
                    widget = tk.Text(self, height=4, wrap="word")
                    widget.insert("1.0", "\n".join(value or []))
                    getter = lambda w=widget: [
                        line.strip()
                        for line in w.get("1.0", "end-1c").splitlines()
                        if line.strip()
                    ]
                else:
                    context = (
                        "energy"
                        if name == "energy"
                        else "productivity"
                        if name == "productivity"
                        else ""
                    )
                    widget = RecordsEditor(
                        self, value, item_type, controller, heading, context, optional
                    )
                    getter = widget.collect
            elif is_dataclass(value) or is_dataclass(hint):
                frame = ttk.LabelFrame(self, text=heading, padding=4)
                frame.pack(fill="x", pady=5)
                recorded = tk.BooleanVar(self, value is not None)
                widget = ttk.Frame(frame)
                holder = {}

                def ensure_editor(w=widget, box=holder, old=value, typ=hint):
                    if "form" not in box:
                        box["form"] = RecordForm(
                            w, old if old is not None else typ(), controller
                        )
                        box["form"].pack(fill="x")
                    return box["form"]

                if optional:
                    ttk.Checkbutton(
                        frame,
                        text="Recorded",
                        variable=recorded,
                        command=lambda v=recorded, ensure=ensure_editor: (
                            ensure() if v.get() else None
                        ),
                    ).pack(anchor="w")
                if value is not None:
                    ensure_editor()
                getter = lambda opt=optional, v=recorded, ensure=ensure_editor: (
                    ensure().collect() if not opt or v.get() else None
                )
            else:
                ttk.Label(self, text=heading).pack(anchor="w")
                if name in MULTILINE:
                    widget = tk.Text(self, height=4, wrap="word")
                    widget.insert("1.0", value or "")
                    getter = lambda w=widget, opt=optional: (
                        w.get("1.0", "end-1c").strip() or (None if opt else "")
                    )
                else:
                    variable = tk.StringVar(self, "" if value is None else str(value))
                    choices = (
                        (("", "True", "False") if optional else ("True", "False"))
                        if hint is bool
                        else (
                            CHOICES.get(name)
                            if not isinstance(record, MaterialEntry)
                            else None
                        )
                    )
                    widget = (
                        ttk.Combobox(self, textvariable=variable, values=choices)
                        if choices
                        else ttk.Entry(self, textvariable=variable)
                    )
                    if choices:
                        widget.bind("<MouseWheel>", lambda e: "break")

                    def getter(var=variable, typ=hint, opt=optional):
                        raw = var.get().strip()
                        if not raw and opt:
                            return None
                        if typ is bool:
                            if raw.casefold() not in ("true", "false"):
                                raise ValueError(
                                    "Boolean fields must be True, False or empty when optional"
                                )
                            return raw.casefold() == "true"
                        return (
                            int(raw)
                            if typ is int
                            else float(raw)
                            if typ is float
                            else raw
                        )

                    self.fields[name] = variable
            widget.pack(fill="x", pady=(2, 6), expand=False)
            self.editors[name] = (widget, getter)

    def collect(self):
        candidate = deepcopy(self.record)
        for key, (widget, getter) in self.editors.items():
            setattr(candidate, key, getter())
        # Reconstruct to run type/value validation at this boundary, too.
        from ..domain.codec import decode, encode

        return decode(type(candidate), encode(candidate))
