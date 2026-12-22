"""Explicit legacy semantic review; never edits source files or domain records."""

import tkinter as tk
from tkinter import ttk

from .dialog_layout import center_on_workspace


class MigrationReviewDialog(tk.Toplevel):
    def __init__(self, parent, migration):
        super().__init__(parent)
        self.title("Legacy migration review")
        self.result = False
        self.transient(parent.winfo_toplevel())
        self.geometry("650x470")
        ttk.Label(
            self, text="The original project will remain unchanged.", padding=8
        ).pack(anchor="w")
        text = tk.Text(self, height=15, wrap="word")
        text.pack(fill="both", expand=True, padx=8)
        names = {
            node.id: node.name
            for node in (*migration.tree.artifacts, *migration.tree.processes)
        }
        for issue in migration.issues:
            related = ", ".join(names.get(key, key) for key in issue.node_ids)
            text.insert("end", f"{issue.code}: {issue.message}\n{related}\n\n")
        text.configure(state="disabled")
        blocking = [issue for issue in migration.issues if issue.blocking]
        can_review = bool(blocking) and all(
            issue.code == "ambiguous_or" for issue in blocking
        )
        confirmation = tk.BooleanVar(self, False)
        if can_review:
            ttk.Checkbutton(
                self,
                text="I confirm these sibling operations are OR alternatives, not cumulative steps.",
                variable=confirmation,
            ).pack(anchor="w", padx=8, pady=5)
        else:
            ttk.Label(
                self,
                text="Unresolved structure/order requires correction in the original editor.",
                padding=8,
                wraplength=620,
            ).pack(anchor="w")
        controls = ttk.Frame(self, padding=8)
        controls.pack(fill="x")

        def accept():
            if can_review and confirmation.get():
                self.result = True
                self.destroy()

        if can_review:
            ttk.Button(
                controls, text="Confirm alternatives and import", command=accept
            ).pack(side="right")
        ttk.Button(controls, text="Cancel / keep original", command=self.destroy).pack(
            side="right", padx=5
        )
        self.update_idletasks()
        center_on_workspace(self, parent)
        self.grab_set()
        self.wait_window()
