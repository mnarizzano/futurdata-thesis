"""Canonical three-pane editor shell with Properties, pathways and analysis."""

import tkinter as tk
from tkinter import ttk

from .main_window import MainWindow
from .navigator import Navigator
from .pathway_panel import PathwayPanel
from .tree_canvas import TreeCanvas
from .tree_properties import TreePropertiesPanel


class TreeWindow(MainWindow):
    def _create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.configure(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=False)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(
            label="New", command=self.controller.new_diagram, accelerator="Ctrl+N"
        )
        file_menu.add_command(
            label="Save", command=self.controller.save_diagram, accelerator="Ctrl+S"
        )
        file_menu.add_command(
            label="Save As...", command=self.controller.save_diagram_as
        )
        file_menu.add_command(
            label="Import Project...", command=self.controller.import_diagram
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Export Project ZIP...", command=self.controller.export_project_zip
        )
        file_menu.add_command(
            label="Export Document...", command=self.controller.export_document
        )
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_exit)
        edit = tk.Menu(menubar, tearoff=False)
        menubar.add_cascade(label="Edit", menu=edit)
        for label, callback in (
            ("Undo", self.controller.undo),
            ("Redo", self.controller.redo),
            ("Delete", self.controller.delete_selected),
            ("Select All", self.controller.select_all),
            ("Clear Canvas", self.controller.clear_canvas),
        ):
            edit.add_command(label=label, command=callback)
        view = tk.Menu(menubar, tearoff=False)
        menubar.add_cascade(label="View", menu=view)
        for label, callback in (
            ("Fit diagram", lambda: self.canvas.fit()),
            ("Fit selected branch", self.controller.fit_branch),
            ("Collapse selected branches", self.controller.collapse_selected),
            ("Expand selected branches", self.controller.expand_selected),
            ("Collapse all branches", self.controller.collapse_all),
            ("Expand all branches", self.controller.expand_all),
            ("Layout top to bottom", self.controller.layout),
            ("Layout left to right", lambda: self.controller.layout("horizontal")),
            ("Validate tree", self.controller.validate),
            ("Pathway analysis", self.controller.show_analysis),
        ):
            view.add_command(label=label, command=callback)
        self.identifiers = tk.BooleanVar(self.root, False)
        view.add_checkbutton(
            label="Occurrence identifiers",
            variable=self.identifiers,
            command=self.toggle_identifiers,
        )

    def _create_toolbar(self):
        toolbar = ttk.Frame(self.root, relief="raised", padding=5)
        toolbar.pack(side="top", fill="x")
        callbacks = [
            ("New", self.controller.new_diagram),
            ("Save", self.controller.save_diagram),
            ("Undo", self.controller.undo),
            ("Redo", self.controller.redo),
            ("Delete", self.controller.delete_selected),
            ("Select", lambda: self.controller.set_mode("select")),
            ("Pan", lambda: self.controller.set_mode("pan")),
            ("Fit", lambda: self.canvas.fit()),
            ("Fit branch", self.controller.fit_branch),
            ("Collapse", self.controller.collapse_selected),
            ("Expand", self.controller.expand_selected),
            ("Collapse all", self.controller.collapse_all),
            ("Expand all", self.controller.expand_all),
            ("Layout", self.controller.layout),
            ("Analysis", self.controller.show_analysis),
            ("Zoom +", lambda: self.canvas.zoom(1.2)),
            ("Zoom -", lambda: self.canvas.zoom(1 / 1.2)),
            ("100%", self.reset_zoom),
            ("Snap: ON", self.controller.toggle_snap),
        ]
        controls = []
        for label, callback in callbacks:
            button = ttk.Button(
                toolbar, text=label, command=callback, width=max(8, len(label) + 1)
            )
            controls.append(button)
            if label == "Undo":
                self.undo_button = button
            elif label == "Redo":
                self.redo_button = button
            elif label == "Snap: ON":
                self.snap_button = button

        def wrap(event):
            used, row = 0, 0
            row_height = max(widget.winfo_reqheight() for widget in controls) + 5
            for widget in controls:
                width = widget.winfo_reqwidth() + 4
                if used and used + width > event.width - 10:
                    used, row = 0, row + 1
                widget.place(x=used + 2, y=row * row_height + 2)
                used += width
            toolbar.configure(height=(row + 1) * row_height + 8)

        toolbar.bind("<Configure>", wrap)

    def _create_main_area(self):
        main = ttk.Frame(self.root)
        main.pack(fill="both", expand=True)
        self.paned_window = ttk.PanedWindow(main, orient="horizontal")
        self.paned_window.pack(fill="both", expand=True, padx=5, pady=5)
        sidebar = ttk.Frame(self.paned_window, width=230)
        sidebar.pack_propagate(False)
        self.sidebar_tabs = ttk.Notebook(sidebar)
        self.sidebar_tabs.pack(fill="both", expand=True)
        self.palette = ttk.Frame(self.sidebar_tabs, padding=8)
        self.sidebar_tabs.add(self.palette, text="Shapes")
        self.creation_buttons = {}
        for label, callback in (
            ("Artifact", lambda: self.controller.add_node("artifact")),
            ("Process", lambda: self.controller.add_node("process")),
            ("Connection", lambda: self.controller.set_mode("connect")),
        ):
            button = ttk.Button(self.palette, text=label, command=callback)
            button.pack(fill="x", pady=3)
            self.creation_buttons[label] = button
        ttk.Separator(self.palette).pack(fill="x", pady=12)
        ttk.Label(self.palette, text="Legend", font=("Arial", 9, "bold")).pack(
            anchor="w"
        )
        legend = tk.Canvas(self.palette, width=145, height=60, highlightthickness=0)
        legend.pack(fill="x", pady=5)
        legend.create_rectangle(2, 4, 28, 20, fill=TreeCanvas.ARTIFACT_FILL)
        legend.create_text(35, 12, text="Artifact", anchor="w")
        legend.create_polygon(
            15, 30, 29, 42, 15, 54, 1, 42, fill=TreeCanvas.PROCESS_FILL, outline="black"
        )
        legend.create_text(35, 42, text="Process", anchor="w")
        ttk.Label(
            self.palette,
            text="OR: alternative processes\nAND: joint outputs",
            wraplength=155,
            justify="left",
        ).pack(anchor="w")
        ttk.Label(
            self.palette,
            text="Shift-click: multi-select\nMiddle-drag: pan\nCtrl-wheel: zoom",
            wraplength=155,
            foreground="#526170",
        ).pack(anchor="w", pady=15)
        self.navigator = Navigator(
            self.sidebar_tabs,
            self.controller.navigate_to_shape,
            on_collapse=self.controller.set_branch_collapsed,
        )
        self.sidebar_tabs.add(self.navigator, text="Navigator")
        self.navigator.tree.tag_configure("included", foreground="#176534")
        self.navigator.tree.tag_configure("excluded", foreground="#a1a8b0")
        self.pathways_panel = PathwayPanel(self.sidebar_tabs, self.controller)
        self.sidebar_tabs.add(self.pathways_panel, text="Pathways")
        self.paned_window.add(sidebar, weight=0)
        canvas_frame = ttk.Frame(self.paned_window)
        self.canvas = TreeCanvas(canvas_frame, width=800, height=600)
        vertical = ttk.Scrollbar(
            canvas_frame, orient="vertical", command=self.canvas.yview
        )
        horizontal = ttk.Scrollbar(
            canvas_frame, orient="horizontal", command=self.canvas.xview
        )
        horizontal.pack(side="bottom", fill="x")
        vertical.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.configure(
            xscrollcommand=horizontal.set, yscrollcommand=vertical.set
        )
        self.paned_window.add(canvas_frame, weight=4)
        self.properties_panel = TreePropertiesPanel(self.paned_window, self.controller)
        self.paned_window.add(self.properties_panel, weight=0)

    def _bind_shortcuts(self):
        def guarded(callback, text_safe=False):
            def handler(event):
                if not text_safe and event.widget.winfo_class() in (
                    "Entry",
                    "TEntry",
                    "Text",
                    "TCombobox",
                ):
                    return None
                callback()
                return "break"

            return handler

        for key, callback, text_safe in (
            ("<Control-n>", self.controller.new_diagram, True),
            ("<Control-s>", self.controller.save_diagram, True),
            ("<Control-Shift-S>", self.controller.save_diagram_as, True),
            ("<Control-z>", self.controller.undo, False),
            ("<Control-y>", self.controller.redo, False),
            ("<Delete>", self.controller.delete_selected, False),
            ("<Control-a>", self.controller.select_all, False),
            ("<Control-plus>", lambda: self.canvas.zoom(1.2), False),
            ("<Control-minus>", lambda: self.canvas.zoom(1 / 1.2), False),
            ("<Control-0>", self.reset_zoom, False),
            ("<Escape>", self.controller.on_escape, True),
        ):
            self.root.bind(key, guarded(callback, text_safe))
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)

    def update_ui_state(self):
        self.undo_button.configure(
            state="normal" if self.controller.session.history.can_undo() else "disabled"
        )
        self.redo_button.configure(
            state="normal" if self.controller.session.history.can_redo() else "disabled"
        )
        tree = self.controller.tree
        hidden = len(self.canvas.visibility.hidden_ids) if self.canvas.visibility else 0
        self.shape_count_label.configure(
            text=f"Artifacts: {len(tree.artifacts)}  Processes: {len(tree.processes)}  Connections: {len(tree.connections)}"
            + (f"  Hidden: {hidden}" if hidden else "")
        )
        dirty = " *" if self.controller.session.modified else ""
        self.root.title("ARIADNE Separation Path Tree Editor" + dirty)

    def show_selection(self, node, edges):
        self.properties_panel.load(node, len(edges))

    def focus_name(self):
        if self.properties_panel.node_id:
            self.properties_panel.entry.update_idletasks()
            self.properties_panel.entry.focus_set()

    def toggle_identifiers(self):
        self.canvas.show_ids = self.identifiers.get()
        self.canvas.redraw()

    def reset_zoom(self):
        self.canvas.zoom(1 / self.canvas.zoom_factor)

    def review_migration(self, migration):
        from .migration_review import MigrationReviewDialog

        return MigrationReviewDialog(self.root, migration).result
