"""Versioned JSON/ZIP persistence, portable assets and gated legacy migration."""

import hashlib
import json
import os
import stat
import tempfile
import zipfile
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..domain import MaterialEntry, SeparationTree
from ..services.tree_migration import migrate_legacy
from ..services.tree_validation import validate_tree
from .tree_snapshot import TreeSnapshotService


def visual_references(tree):
    for node in (*tree.artifacts, *tree.processes):
        yield from node.visuals
        for instruction in getattr(node, "instructions", []):
            yield from instruction.visuals


def catalog_references(tree):
    for artifact in tree.artifacts:
        if artifact.color:
            yield "colors", artifact.color
        for material in artifact.materials:
            yield "materials", material
    for process in tree.processes:
        for resource in (*process.resources, *process.environment.consumables):
            yield "tools", resource.reference
        for instruction in process.instructions:
            for tool in instruction.tools:
                yield "tools", tool


def portable_catalogs(tree, provider=None):
    """Project-scoped IDs prevent foreign references binding to local records."""
    result = deepcopy(tree)
    definitions = deepcopy(result.catalogs)
    sources, assigned = {}, {}
    for kind in ("materials", "tools", "colors"):
        sources[kind] = {str(row.get("id")): row for row in definitions.get(kind, [])}
        if provider is not None:
            for row in getattr(provider, "get_all_" + kind)():
                sources[kind].setdefault(str(row["id"]), row)
    for kind, reference in catalog_references(result):
        if reference.catalog_id is None:
            continue
        old_id = str(reference.catalog_id)
        if old_id.startswith("project:"):
            new_id = old_id
        elif (kind, old_id) in assigned:
            new_id = assigned[(kind, old_id)]
        else:
            base = f"project:{kind}:{old_id}"
            existing = {str(item.get("id")) for item in definitions.get(kind, [])}
            new_id, suffix = base, 2
            while new_id in existing:
                new_id = f"{base}:{suffix}"
                suffix += 1
            assigned[(kind, old_id)] = new_id
        row = deepcopy(sources[kind].get(old_id, {}))
        row["id"], row["name"] = new_id, row.get("name") or reference.name
        sources[kind].setdefault(old_id, deepcopy(row))
        if not reference.name and row["name"]:
            reference.name = row["name"]
        if isinstance(reference, MaterialEntry):
            row.update(
                category_name=reference.category or row.get("category_name"),
                subcategory_name=reference.subcategory or row.get("subcategory_name"),
                type_name=reference.material_type or row.get("type_name"),
            )
        rows = definitions.setdefault(kind, [])
        rows[:] = [item for item in rows if str(item.get("id")) not in (old_id, new_id)]
        rows.append(row)
        reference.catalog_id = new_id
    result.catalogs = definitions
    return result


@dataclass
class ProjectLoad:
    tree: SeparationTree
    asset_root: Path
    warnings: tuple[str, ...] = ()
    migration: object = None

    @property
    def requires_review(self):
        return bool(self.migration and self.migration.requires_review)


def safe_member(name):
    name = name.replace("\\", "/")
    path = PurePosixPath(name)
    if (
        path.is_absolute()
        or ".." in path.parts
        or any(":" in part for part in path.parts)
    ):
        raise ValueError("Unsafe project archive member")
    return str(path)


class TreeProjectRepository:
    """Persist versioned projects, portable assets and project-scoped catalogs. Legacy migration is gated and cannot overwrite the original source by implication."""

    def __init__(self, cache_root=None, catalog_provider=None):
        self.cache_root = Path(
            cache_root or Path.home() / ".disassembly_diagram" / "projects"
        )
        self.catalog_provider = catalog_provider
        self.last_warnings = ()

    @staticmethod
    def _read_json(content):
        def reject(value):
            raise ValueError("Non-finite JSON numbers are not supported")

        data = json.loads(content, parse_constant=reject)
        if not isinstance(data, dict):
            raise ValueError("Project JSON must be an object")
        return data

    @staticmethod
    def _atomic(path, write):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        os.close(descriptor)
        try:
            write(Path(temporary))
            with open(temporary, "r+b") as handle:
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def save(self, tree, path, *, asset_root=None):
        path = Path(path)
        candidate = portable_catalogs(tree, self.catalog_provider)
        from ..services.pathways import validate_configuration_ids

        validate_configuration_ids(candidate.pathways)
        from ..services.tree_schema import validate_project_payload

        validate_project_payload(candidate.to_dict())
        result = validate_tree(candidate)
        if not result.valid:
            raise ValueError("; ".join(issue.message for issue in result.errors))
        if path.suffix.lower() == ".json":
            TreeSnapshotService().save(candidate, path, asset_root=asset_root)
            self.last_warnings = ()
            return
        if path.suffix.lower() != ".zip":
            raise ValueError("Choose a .json or .zip project")
        if path.exists():
            with zipfile.ZipFile(path) as archive:
                previous = self._read_json(
                    archive.read("diagram.json").decode("utf-8-sig")
                )
            if (
                previous.get("format") != "ariadne.separation-tree"
                or previous.get("schema_version") != "3.0"
            ):
                raise ValueError(
                    "An original legacy/unknown project cannot be overwritten"
                )
        assets, warnings = {}, []
        base = Path(asset_root or Path.cwd())
        from ..utils.image_handler import get_image_handler

        for visual in visual_references(candidate):
            original = visual.path
            if original.startswith(("https://", "http://", "data:")):
                warnings.append("External visual reference not embedded: " + original)
                continue
            reference = Path(original)
            options = (
                [reference]
                if reference.is_absolute()
                else [
                    base / reference,
                    Path(get_image_handler().get_full_path(original)),
                ]
            )
            found = next((option for option in options if option.is_file()), None)
            if found is None:
                visual.path = (
                    original
                    if original.startswith("assets/missing-")
                    else (
                        "assets/missing-"
                        + hashlib.sha256(original.encode()).hexdigest()[:20]
                        + reference.suffix
                    )
                )
                unresolved = candidate.provenance.setdefault("unresolved_assets", {})
                unresolved.setdefault(visual.path, original)
                warnings.append(
                    "Missing visual retained as unresolved reference: "
                    + unresolved[visual.path]
                )
                continue
            content = found.read_bytes()
            visual.path = (
                f"assets/{hashlib.sha256(content).hexdigest()}{found.suffix.lower()}"
            )
            assets[visual.path] = content
        candidate.metadata.pop("asset_base_directory", None)
        payload = json.dumps(
            candidate.to_dict(), ensure_ascii=False, indent=2, allow_nan=False
        )

        def write(temporary):
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("diagram.json", payload.encode("utf-8"))
                archive.writestr(
                    "manifest.json",
                    json.dumps(
                        {
                            "format": "ariadne.project",
                            "version": "3.0",
                            "assets": sorted(assets),
                            "warnings": warnings,
                        },
                        ensure_ascii=False,
                    ).encode("utf-8"),
                )
                for name, content in assets.items():
                    archive.writestr(name, content)

        self._atomic(path, write)
        self.last_warnings = tuple(warnings)

    def load(self, path, *, approve_or=False):
        path = Path(path)
        archive, members = None, {}
        try:
            if path.suffix.lower() == ".zip":
                archive = zipfile.ZipFile(path)
                infos = archive.infolist()
                if (
                    len(infos) > 10000
                    or sum(item.file_size for item in infos) > 1024**3
                ):
                    raise ValueError("Project archive exceeds supported size")
                for info in infos:
                    name = safe_member(info.filename)
                    if stat.S_ISLNK(info.external_attr >> 16):
                        raise ValueError(
                            "Project archives cannot contain symbolic links"
                        )
                    if name in members:
                        raise ValueError("Duplicate project archive member")
                    members[name] = info
                if "diagram.json" not in members:
                    raise ValueError("Project archive has no diagram.json")
                payload = self._read_json(
                    archive.read(members["diagram.json"]).decode("utf-8-sig")
                )
                root = (
                    self.cache_root / hashlib.sha256(path.read_bytes()).hexdigest()
                ).resolve()
            elif path.suffix.lower() == ".json":
                payload = self._read_json(path.read_text(encoding="utf-8-sig"))
                metadata = payload.get("metadata") or {}
                if not isinstance(metadata, dict):
                    raise ValueError("Project metadata must be an object")
                base = metadata.get("asset_base_directory")
                if base is not None and not isinstance(base, str):
                    raise ValueError("Invalid asset base directory")
                root = Path(base or path.parent).resolve()
            else:
                raise ValueError("Choose a JSON or ZIP project")
            migration = None
            if payload.get("format") == "ariadne.separation-tree":
                from ..services.tree_schema import validate_project_payload

                validate_project_payload(payload)
                tree = SeparationTree.from_dict(payload)
                result = validate_tree(tree)
                if not result.valid:
                    raise ValueError(
                        "; ".join(issue.message for issue in result.errors)
                    )
            elif "schema_version" in payload or "format" in payload:
                raise ValueError("Unsupported project schema version")
            else:
                migration = migrate_legacy(
                    payload, source=str(path), approve_or=approve_or
                )
                tree = migration.tree
            warnings = []
            if archive is not None:
                for visual in visual_references(tree):
                    if visual.path.startswith(("http://", "https://", "data:")):
                        continue
                    try:
                        name = safe_member(visual.path)
                    except ValueError:
                        warnings.append(
                            "Unsafe legacy visual reference was not extracted"
                        )
                        continue
                    if name not in members:
                        warnings.append("Missing project asset: " + name)
                        continue
                    destination = (root / name).resolve()
                    if not destination.is_relative_to(root):
                        raise ValueError("Asset escapes the project cache")
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(archive.read(members[name]))
                if "manifest.json" in members:
                    manifest = self._read_json(
                        archive.read(members["manifest.json"]).decode("utf-8")
                    )
                    warnings.extend(str(item) for item in manifest.get("warnings", []))
            if migration is not None:
                tree = portable_catalogs(tree)
                migration.tree = tree
            from ..services.pathways import choice_problems, validate_configuration_ids

            validate_configuration_ids(tree.pathways)
            for pathway in tree.pathways:
                warnings.extend(
                    pathway.name + ": " + issue
                    for issue in choice_problems(tree, pathway).values()
                )
                warnings.extend(
                    pathway.name + ": " + issue
                    for issue in pathway.invalidations.values()
                )
            return ProjectLoad(tree, root, tuple(warnings), migration)
        except (zipfile.BadZipFile, KeyError) as error:
            raise ValueError("Invalid project archive: " + str(error)) from error
        finally:
            if archive is not None:
                archive.close()
