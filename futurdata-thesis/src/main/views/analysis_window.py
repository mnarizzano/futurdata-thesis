"""Read-only analysis workspace; tables consume canonical service results."""

import tkinter as tk
from tkinter import ttk


class AnalysisWindow(tk.Toplevel):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.title("Separation pathway analysis")
        self.geometry("1080x760")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.tables = {}
        for title in (
            "Balances",
            "Pathway",
            "Costs and time",
            "Energy and environment",
            "Recovery",
            "Comparison",
            "Validation",
        ):
            frame = ttk.Frame(self.tabs)
            self.tabs.add(frame, text=title)
            columns = ("item", "metric", "value")
            tree = ttk.Treeview(frame, columns=columns, show="headings", height=18)
            for col, width in zip(columns, (250, 220, 560)):
                tree.heading(col, text=col.capitalize())
                tree.column(col, width=width, minwidth=100, stretch=False)
            y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
            x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
            y.pack(side="right", fill="y")
            x.pack(side="bottom", fill="x")
            tree.pack(fill="both", expand=True)
            tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
            self.tables[title] = tree
        compare = self.tabs.nametowidget(self.tabs.tabs()[5])
        self.choices = tk.Listbox(
            compare, selectmode="extended", height=4, exportselection=False
        )
        self.choices.pack(fill="x", before=self.tables["Comparison"])
        ttk.Button(
            compare, text="Compare selected named pathways", command=self.compare
        ).pack(before=self.choices)
        self.chart = tk.Canvas(
            compare, height=145, background="white", highlightthickness=0
        )
        self.chart.pack(fill="x")
        ttk.Label(
            self,
            text="Read-only analysis. Unknown values remain unknown; partial subtotals are labelled. No parallel scheduling or full LCA is assumed.",
        ).pack(fill="x", padx=8, pady=5)
        self.refresh()

    def row(self, tab, item, metric, value):
        self.tables[tab].insert(
            "",
            "end",
            values=(
                item,
                metric,
                value.display if hasattr(value, "display") else str(value),
            ),
        )

    def result(self, tab, item, metric, value):
        self.row(tab, item, metric, value)
        for label, items in (
            ("Missing", value.missing),
            ("Assumption", value.assumptions),
            ("Source", value.sources),
        ):
            for text in items:
                self.row("Validation", item, label, text)
        if value.uncertainty is not None:
            self.row(
                tab,
                item,
                metric + " uncertainty",
                f"+/- {value.uncertainty:.6g} {value.unit} (conservative absolute bound)",
            )

    def refresh(self):
        for tree in self.tables.values():
            tree.delete(*tree.get_children())
        tree = self.controller.tree
        try:
            snapshot = self.controller.project_analysis()
            self.names = dict(snapshot.names)
            for a in snapshot.artifacts:
                artifact_name = self.names[a.artifact_id]
                for label, result in (
                    ("Total mass", a.mass),
                    ("Identified", a.identified),
                    ("Unidentified", a.unidentified),
                    ("Mass discrepancy", a.balance.discrepancy),
                ):
                    self.result("Balances", artifact_name, label, result)
                self.row("Balances", artifact_name, "Balance status", a.balance.status)
                for name, result in a.balance.percentages:
                    self.result(
                        "Balances", artifact_name, name + " composition", result
                    )
            for analysis in snapshot.processes:
                process_name = self.names[analysis.process_id]
                self.row(
                    "Balances", process_name, "Process balance", analysis.balance.status
                )
                self.result(
                    "Balances",
                    process_name,
                    "Process mass discrepancy",
                    analysis.balance.discrepancy,
                )
                for label, result in (
                    ("Total duration", analysis.time.duration),
                    ("Calculated processing", analysis.time.processing),
                    ("Reported duration", analysis.time.reported_total),
                    ("Instruction subtotal", analysis.time.instructions),
                    ("Setup", analysis.time.setup),
                    ("Waiting", analysis.time.waiting),
                    ("Productivity", analysis.time.productivity),
                    ("Cost used", analysis.cost.total),
                    ("Reported cost", analysis.cost.reported),
                    ("Cost breakdown", analysis.cost.breakdown),
                    ("Cost discrepancy", analysis.cost.discrepancy),
                ):
                    self.result("Costs and time", process_name, label, result)
                for label, value in analysis.reported:
                    self.row(
                        "Energy and environment"
                        if "energy" in label.lower()
                        else "Costs and time",
                        process_name,
                        label,
                        value,
                    )
                    if label == "Source discrepancy":
                        self.row("Validation", process_name, label, value)
                for label, result in analysis.cost.entries:
                    self.result(
                        "Costs and time", process_name, "Cost: " + label, result
                    )
                self.result(
                    "Energy and environment", process_name, "Energy", analysis.energy
                )
                self.result(
                    "Energy and environment",
                    process_name,
                    "Direct CO2e",
                    analysis.environment.direct,
                )
                self.result(
                    "Energy and environment",
                    process_name,
                    "Electricity CO2e",
                    analysis.environment.electricity_related,
                )
            pathway = snapshot.pathway
            self.row(
                "Pathway",
                pathway.name,
                "Choices",
                "Complete" if pathway.membership.complete else "Incomplete",
            )
            for label, result in (
                ("Cumulative duration", pathway.duration),
                ("Cost", pathway.cost),
                ("Energy", pathway.energy),
                ("Recorded losses", pathway.losses),
            ):
                self.result("Pathway", pathway.name, label, result)
            for warning in pathway.warnings:
                self.row("Validation", pathway.name, "Warning", warning)
            recovery = pathway.recovery
            if recovery:
                for label, result in (
                    ("Terminal mass", recovery.terminal_mass),
                    ("Unidentified", recovery.unidentified),
                    ("Waste", recovery.waste),
                ):
                    self.result("Recovery", pathway.name, label, result)
                for material in recovery.materials:
                    self.result(
                        "Recovery",
                        material.material,
                        "Recovered mass",
                        material.recovered,
                    )
                    self.result(
                        "Recovery", material.material, "Yield", material.yield_percent
                    )
                    for name, result in material.purity:
                        self.result(
                            "Recovery", name, material.material + " purity", result
                        )
                for key, classification in recovery.classifications:
                    self.row(
                        "Recovery",
                        self.names[key],
                        "Terminal classification",
                        classification,
                    )
            selected = self.choices.curselection()
            self.paths = list(tree.pathways)
            self.choices.delete(0, "end")
            for path in self.paths:
                self.choices.insert("end", path.name)
            for index in selected:
                if index < len(self.paths):
                    self.choices.selection_set(index)
            self.chart.delete("all")
        except ValueError as error:
            self.row("Validation", "Project", "Error", error)

    def compare(self):
        try:
            result = self.controller.compare_analysis(
                [self.paths[i] for i in self.choices.curselection()]
            )
            table = self.tables["Comparison"]
            table.delete(*table.get_children())
            for path in result.pathways:
                for metric, value in (
                    ("Processes", len(path.processes)),
                    ("Duration", path.duration),
                    ("Cost", path.cost),
                    ("Energy", path.energy),
                    ("Losses", path.losses),
                    ("Direct CO2e", path.direct_emissions),
                    ("Electricity CO2e", path.electricity_emissions),
                ):
                    self.row("Comparison", path.name, metric, value)
                if path.recovery:
                    self.row(
                        "Comparison",
                        path.name,
                        "Terminal mass",
                        path.recovery.terminal_mass,
                    )
                    self.row("Comparison", path.name, "Waste", path.recovery.waste)
                    for material in path.recovery.materials:
                        self.row(
                            "Comparison",
                            path.name,
                            material.material + " recovered",
                            material.recovered,
                        )
                        self.row(
                            "Comparison",
                            path.name,
                            material.material + " yield",
                            material.yield_percent,
                        )
                        for name, purity in material.purity:
                            self.row(
                                "Comparison",
                                name,
                                material.material + " purity",
                                purity,
                            )
                self.row(
                    "Comparison",
                    path.name,
                    "Engineering completeness",
                    "Complete" if path.complete else "Partial; inspect missing data",
                )
                self.row(
                    "Comparison",
                    path.name,
                    "Terminal Artifacts",
                    ", ".join(self.names[k] for k in path.membership.terminal_ids),
                )
            self.row("Comparison", "Basis", "Reference", result.basis)
            for warning in result.warnings:
                self.row("Comparison", "Comparison", "Limitation", warning)
            self.chart.delete("all")
            costs = [p.cost for p in result.pathways]
            if result.comparable and all(
                c.complete and c.value is not None for c in costs
            ):
                maximum = max([c.value for c in costs] + [1])
                for i, (path, cost) in enumerate(zip(result.pathways, costs)):
                    y = 15 + i * 28
                    self.chart.create_text(8, y + 8, text=path.name, anchor="w")
                    self.chart.create_rectangle(
                        270, y, 270 + cost.value / maximum * 400, y + 18, fill="#256d85"
                    )
                    self.chart.create_text(
                        680, y + 8, text=f"{cost.value:.6g} EUR", anchor="w"
                    )
            else:
                self.chart.create_text(
                    15,
                    35,
                    text="Chart withheld: incomplete engineering data or non-equivalent outputs. See comparison table.",
                    anchor="w",
                )
        except ValueError as error:
            self.controller.status(str(error), "error")
