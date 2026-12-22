"""Atomic schema-3 JSON snapshots.

The project repository adds portable catalogs, ZIP assets and migration policy;
this repository owns exact JSON snapshot I/O and legacy-overwrite protection.
"""

import json
import os
import tempfile
from pathlib import Path

from ..domain import SeparationTree
from ..services.tree_validation import validate_tree


class TreeSnapshotService:
    def save(self, tree, path, *, asset_root=None):
        result = validate_tree(tree)
        if not result.valid:
            raise ValueError("; ".join(issue.message for issue in result.errors))
        payload = tree.to_dict()
        if asset_root is not None:
            payload["metadata"]["asset_base_directory"] = str(
                Path(asset_root).resolve()
            )
        data = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
        path = Path(path)
        # Only explicitly selected JSON snapshots; do not overwrite a ZIP document.
        if path.suffix.lower() != ".json":
            raise ValueError("Choose a .json snapshot file")
        if path.exists():
            with path.open(encoding="utf-8") as existing:
                previous = json.load(existing)
            if (
                not isinstance(previous, dict)
                or previous.get("format") != "ariadne.separation-tree"
                or previous.get("schema_version") != "3.0"
            ):
                raise ValueError(
                    "An existing legacy or unknown document cannot be overwritten"
                )
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent, delete=False
            ) as handle:
                temporary = handle.name
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def load(self, path):
        with Path(path).open(encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise ValueError("Expected a version-3 separation-tree object")
        tree = SeparationTree.from_dict(payload)
        base = tree.metadata.get("asset_base_directory")
        if base is not None and not isinstance(base, str):
            raise ValueError("Invalid asset base directory")
        result = validate_tree(tree)
        if not result.valid:
            raise ValueError("; ".join(issue.message for issue in result.errors))
        return tree
