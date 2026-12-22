"""Normal canvas renderer for the canonical separation tree.

All item IDs, image references, hit targets, wrapped text and drag previews are
view-owned. Rendering never writes node properties or presentation coordinates.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

from PIL import Image, ImageOps, ImageTk

from ..domain import Artifact, NodePresentation
from ..services.image_staging import image_candidates
from ..services.tree_scene import Box, branch_visibility, connectors
from ..utils.image_handler import get_image_handler
from ..utils.text_layout import wrap_measured


class TreeCanvas(tk.Canvas):
    ARTIFACT_FILL = "#ffe3c2"
    PROCESS_FILL = "#d6ebff"

    def __init__(self, parent, **kwargs):
        super().__init__(parent, background="white", highlightthickness=0, **kwargs)
        self.zoom_factor = 1.0
        self.show_ids = False
        self.included_nodes = None
        self.included_edges = None
        self.asset_root = Path.cwd()
        self.tree_model = None
        self.collapsed_nodes = set()
        self.visibility = None
        self.collapse_items = {}
        self.selected_nodes, self.selected_edges = set(), set()
        self.boxes, self.node_items, self.edge_items = {}, {}, {}
        self.marker_items, self.trunk_items, self.hit_targets = {}, {}, {}
        self._photos = {}
        self.preview_positions = {}
        self.bind("<ButtonPress-2>", lambda e: self.scan_mark(e.x, e.y))
        self.bind("<B2-Motion>", lambda e: self.scan_dragto(e.x, e.y, gain=1))
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Shift-MouseWheel>", self._horizontal_wheel)
        self.bind("<Control-MouseWheel>", self._zoom_wheel)

    def model_point(self, x, y):
        return self.canvasx(x) / self.zoom_factor, self.canvasy(y) / self.zoom_factor

    def viewport_center(self):
        return self.model_point(self.winfo_width() / 2, self.winfo_height() / 2)

    def _wheel(self, event):
        self.yview_scroll(
            -int(event.delta / 120) or (-1 if event.delta > 0 else 1), "units"
        )
        return "break"

    def _horizontal_wheel(self, event):
        self.xview_scroll(
            -int(event.delta / 120) or (-1 if event.delta > 0 else 1), "units"
        )
        return "break"

    def _zoom_wheel(self, event):
        self.zoom(1.15 if event.delta > 0 else 1 / 1.15, event.x, event.y)
        return "break"

    def _image(self, node):
        for visual in node.visuals:
            if visual.kind in ("model", "3d", "model3d"):
                continue
            path = Path(visual.path)
            candidates = image_candidates(path, get_image_handler(), self.asset_root)
            # Canvas historically tries project/global images, without CWD fallback.
            if not path.is_absolute():
                candidates = candidates[:-1]
            for candidate in candidates:
                try:
                    with Image.open(candidate) as source:
                        image = ImageOps.exif_transpose(source).convert("RGBA")
                        image.thumbnail((105, 70), Image.Resampling.LANCZOS)
                        return image
                except (OSError, ValueError, Image.DecompressionBombError):
                    continue
        return None

    def measure(self, tree, *, visible_only=True):
        font = tkfont.Font(self, family="Arial", size=10)
        line_height = font.metrics("linespace")
        measured = {}
        for index, node in enumerate([*tree.artifacts, *tree.processes]):
            if (
                visible_only
                and tree is self.tree_model
                and self.visibility is not None
                and node.id not in self.visibility.visible_ids
            ):
                continue
            position = self.preview_positions.get(
                node.id
            ) or tree.presentation.nodes.get(
                node.id,
                NodePresentation(x=180 + (index % 4) * 280, y=140 + (index // 4) * 260),
            )
            artifact = isinstance(node, Artifact)
            width = max(
                130 if artifact else 180, position.width or (190 if artifact else 220)
            )
            image = self._image(node)
            prefix = []
            if not artifact and node.code:
                prefix.append(node.code)
            if self.show_ids:
                prefix.append(node.id)
            lines = []
            for part in [*prefix, node.name or ("Artifact" if artifact else "Process")]:
                lines.extend(
                    wrap_measured(
                        part, width * (0.9 if artifact else 0.43) - 16, font.measure
                    )
                )
            if not artifact and node.instructions:
                lines.append(f"{len(node.instructions)} instructions")
            content_height = len(lines) * line_height + (
                image.height + 8 if image is not None else 0
            )
            height = max(
                position.height or (75 if artifact else 180),
                content_height + 26 if artifact else (content_height + 20) / 0.43,
            )
            box = Box(position.x, position.y, width, height, not artifact)
            measured[node.id] = (box, "\n".join(lines), image, len(lines) * line_height)
        return measured

    def redraw(self, tree=None, selected_nodes=None, selected_edges=None):
        if tree is not None:
            self.tree_model = tree
        if selected_nodes is not None:
            self.selected_nodes = set(selected_nodes)
        if selected_edges is not None:
            self.selected_edges = set(selected_edges)
        if self.tree_model is None:
            return
        tree = self.tree_model
        self.delete("scene")
        self.delete("preview")
        self.node_items.clear()
        self.edge_items.clear()
        self.marker_items.clear()
        self.trunk_items.clear()
        self.hit_targets.clear()
        self._photos.clear()
        self.visibility = branch_visibility(tree, self.collapsed_nodes)
        self.collapse_items.clear()
        measured = self.measure(tree)
        self.boxes = {key: value[0] for key, value in measured.items()}
        scale = self.zoom_factor
        routes, markers = connectors(tree, self.boxes)
        for marker in markers:
            points = [
                coordinate * scale
                for point in (marker.trunk_start, marker.center)
                for coordinate in point
            ]
            self.trunk_items[marker.source_id] = self.create_line(
                *points,
                fill=self.path_color(marker.source_id),
                width=2,
                tags=("scene", "trunk"),
            )
        for route in routes:
            selected = route.connection_id in self.selected_edges
            item = self.create_line(
                *(
                    coordinate * scale
                    for point in (route.start, route.end)
                    for coordinate in point
                ),
                fill="#216ac2"
                if selected
                else self.path_color(route.connection_id, edge=True),
                width=4 if selected else 2,
                arrow=tk.LAST,
                arrowshape=(9, 11, 4),
                tags=("scene", "connection"),
            )
            self.edge_items[route.connection_id] = item
            self.hit_targets[item] = ("connection", route.connection_id)
        for marker in markers:
            x, y = (coordinate * scale for coordinate in marker.center)
            radius = 23 * scale
            if marker.relationship == "OR":
                item = self.create_oval(
                    x - radius,
                    y - radius * 0.7,
                    x + radius,
                    y + radius * 0.7,
                    fill="white",
                    outline=self.path_color(marker.source_id, node=True),
                    tags=("scene", "marker"),
                )
            else:
                item = self.create_polygon(
                    x,
                    y - radius,
                    x - radius * 1.3,
                    y + radius * 0.8,
                    x + radius * 1.3,
                    y + radius * 0.8,
                    fill="white",
                    outline=self.path_color(marker.source_id, node=True),
                    tags=("scene", "marker"),
                )
            text = self.create_text(
                x,
                y,
                text=marker.relationship,
                fill=self.path_color(marker.source_id, node=True),
                font=("Arial", max(1, round(9 * scale)), "bold"),
                tags=("scene", "marker"),
            )
            self.marker_items[marker.source_id] = (item, text)
        artifact_ids = {node.id for node in tree.artifacts}
        for key, (box, label, image, text_height) in measured.items():
            x, y, width, height = (
                value * scale for value in (box.x, box.y, box.width, box.height)
            )
            dimmed = self.included_nodes is not None and key not in self.included_nodes
            outline = (
                "#216ac2"
                if key in self.selected_nodes
                else self.path_color(key, node=True)
            )
            line_width = 3 if key in self.selected_nodes else 1.5
            if box.diamond:
                body = self.create_polygon(
                    x,
                    y - height / 2,
                    x + width / 2,
                    y,
                    x,
                    y + height / 2,
                    x - width / 2,
                    y,
                    fill="#edf0f3" if dimmed else self.PROCESS_FILL,
                    outline=outline,
                    width=line_width,
                    tags=("scene", "node"),
                )
            else:
                left, top, right, bottom = (
                    x - width / 2,
                    y - height / 2,
                    x + width / 2,
                    y + height / 2,
                )
                r = min(14 * scale, width / 5, height / 5)
                body = self.create_polygon(
                    left + r,
                    top,
                    right - r,
                    top,
                    right,
                    top,
                    right,
                    top + r,
                    right,
                    bottom - r,
                    right,
                    bottom,
                    right - r,
                    bottom,
                    left + r,
                    bottom,
                    left,
                    bottom,
                    left,
                    bottom - r,
                    left,
                    top + r,
                    left,
                    top,
                    smooth=True,
                    splinesteps=20,
                    fill="#f3efeb" if dimmed else self.ARTIFACT_FILL,
                    outline=outline,
                    width=line_width,
                    tags=("scene", "node"),
                )
            items = [body]
            label_y = y
            if image is not None:
                if dimmed:
                    image = Image.blend(
                        image, Image.new("RGBA", image.size, "white"), 0.7
                    )
                photo = ImageTk.PhotoImage(
                    image.resize(
                        (
                            max(1, round(image.width * scale)),
                            max(1, round(image.height * scale)),
                        ),
                        Image.Resampling.LANCZOS,
                    ),
                    master=self,
                )
                self._photos[key] = photo
                combined = (image.height + 8 + text_height) * scale
                items.append(
                    self.create_image(
                        x,
                        y - combined / 2 + image.height * scale / 2,
                        image=photo,
                        tags=("scene", "node-image"),
                    )
                )
                label_y = y + combined / 2 - text_height * scale / 2
            items.append(
                self.create_text(
                    x,
                    label_y,
                    text=label if scale >= 0.15 else "",
                    fill="#a2a7ad" if dimmed else "#172333",
                    font=("Arial", max(1, round(10 * scale))),
                    justify="center",
                    tags=("scene", "node-label"),
                )
            )
            for item in items:
                self.hit_targets[item] = ("node", key)
            if key in self.selected_nodes:
                handle = self.create_rectangle(
                    x + width / 2 - 5,
                    y + height / 2 - 5,
                    x + width / 2 + 5,
                    y + height / 2 + 5,
                    fill="white",
                    outline="#216ac2",
                    tags=("scene", "resize"),
                )
                items.append(handle)
                self.hit_targets[handle] = ("resize", key)
            self.node_items[key] = tuple(items)
            children = self.visibility.child_counts[key]
            if children:
                collapsed = key in self.collapsed_nodes
                if collapsed:
                    kind = ("alternative" if key in artifact_ids else "output") + (
                        "s" if children != 1 else ""
                    )
                    badge = f"+ {children} {kind} · {self.visibility.descendant_counts[key]} hidden"
                    bx, by = x, y + height / 2 + 17 * scale
                else:
                    badge = "−"
                    bx, by = x + width / 2, y - height / 2 if not box.diamond else y
                label_item = self.create_text(
                    bx,
                    by,
                    text=badge,
                    fill="#176d78",
                    font=("Arial", max(8, round(9 * scale)), "bold"),
                    tags=("scene", "collapse-control"),
                )
                bounds = self.bbox(label_item)
                background = self.create_rectangle(
                    bounds[0] - 5,
                    bounds[1] - 3,
                    bounds[2] + 5,
                    bounds[3] + 3,
                    fill="#e4f4f2",
                    outline="#149c98",
                    tags=("scene", "collapse-control"),
                )
                self.tag_raise(label_item)
                self.collapse_items[key] = (background, label_item)
                self.hit_targets[background] = self.hit_targets[label_item] = (
                    "collapse",
                    key,
                )
        self._update_region()

    def _update_region(self):
        bounds = self.bbox("scene")
        if bounds is None:
            bounds = (0, 0, max(800, self.winfo_width()), max(600, self.winfo_height()))
        x1, y1, x2, y2 = bounds
        self.configure(
            scrollregion=(
                x1 - 200,
                y1 - 200,
                max(x2 + 200, x1 + self.winfo_width()),
                max(y2 + 200, y1 + self.winfo_height()),
            )
        )

    def hit(self, x, y):
        cx, cy = self.canvasx(x), self.canvasy(y)
        for item in reversed(self.find_overlapping(cx - 4, cy - 4, cx + 4, cy + 4)):
            if "marker" in self.gettags(item):
                return None
            if item in self.hit_targets:
                return self.hit_targets[item]
        return None

    def preview_connection(self, source_id, target):
        self.delete("preview")
        if source_id not in self.boxes:
            return
        start = self.boxes[source_id].anchor(target)
        self.create_line(
            *(value * self.zoom_factor for point in (start, target) for value in point),
            dash=(5, 4),
            fill="#216ac2",
            arrow=tk.LAST,
            tags="preview",
        )

    def center_at(self, x, y):
        region = tuple(float(value) for value in self.cget("scrollregion").split())
        self.xview_moveto(
            (x * self.zoom_factor - self.winfo_width() / 2 - region[0])
            / (region[2] - region[0])
        )
        self.yview_moveto(
            (y * self.zoom_factor - self.winfo_height() / 2 - region[1])
            / (region[3] - region[1])
        )

    def zoom(self, factor, x=None, y=None):
        x = self.winfo_width() / 2 if x is None else x
        y = self.winfo_height() / 2 if y is None else y
        anchor = self.model_point(x, y)
        self.zoom_factor = min(4.0, max(0.05, self.zoom_factor * factor))
        self.redraw()
        self.center_at(
            anchor[0] + (self.winfo_width() / 2 - x) / self.zoom_factor,
            anchor[1] + (self.winfo_height() / 2 - y) / self.zoom_factor,
        )

    def fit(self, node_ids=None):
        selected = (
            [self.boxes[key] for key in node_ids if key in self.boxes]
            if node_ids
            else list(self.boxes.values())
        )
        if not selected:
            return
        bounds = [box.bounds for box in selected]
        x1, y1 = min(b[0] for b in bounds), min(b[1] for b in bounds)
        x2, y2 = max(b[2] for b in bounds), max(b[3] for b in bounds)
        self.zoom_factor = min(
            1.5,
            max(
                0.05,
                min(
                    max(100, self.winfo_width() - 100) / max(1, x2 - x1),
                    max(100, self.winfo_height() - 100) / max(1, y2 - y1),
                ),
            ),
        )
        self.redraw()
        self.center_at((x1 + x2) / 2, (y1 + y2) / 2)

    def path_color(self, identifier, *, edge=False, node=False):
        included = self.included_edges if edge else self.included_nodes
        if included is None:
            return "#334155" if node else "#526170"
        return "#176534" if identifier in included else "#c4cbd2"
