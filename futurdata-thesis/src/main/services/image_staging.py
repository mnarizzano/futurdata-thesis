"""Stage actual referenced bytes without flattening distinct source images."""

import hashlib
from pathlib import Path


def stage_images(snapshot, root, handler, source_dir=None):
    root = Path(root).resolve()
    for shape in snapshot.get("shapes", []):
        ref = shape.get("image_path")
        if not ref or str(ref).startswith(("http://", "https://", "data:")):
            continue
        candidates = image_candidates(
            Path(ref), handler, source_dir if source_dir else None
        )
        source = next((p for p in candidates if p.is_file()), candidates[0])
        if not source.is_file():
            continue
        content = source.read_bytes()
        normalized = str(ref).replace("\\", "/")
        relative = (
            normalized
            if normalized.startswith("images/")
            else f"images/{hashlib.sha256(content).hexdigest()}{source.suffix.lower()}"
        )
        dest = (root / relative).resolve()
        if root not in dest.parents or (dest.exists() and dest.read_bytes() != content):
            relative = (
                f"images/{hashlib.sha256(content).hexdigest()}{source.suffix.lower()}"
            )
            dest = root / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        shape["image_path"] = relative


def image_candidates(path, handler, source_dir=None):
    """List project, managed-storage and working-directory paths in that order.

    This function does not read files or expand a user path. Callers retain their
    existing missing-file, corrupt-image and working-directory fallback policies.
    """
    if path.is_absolute():
        return [path]
    return ([Path(source_dir) / path] if source_dir is not None else []) + [
        Path(handler.get_full_path(str(path))),
        path,
    ]


def resolve_image(reference, handler, source_dir=None):
    """Resolve an existing export asset without writing or changing its reference."""
    if not reference or str(reference).startswith(("http://", "https://", "data:")):
        return None
    candidates = image_candidates(Path(reference).expanduser(), handler, source_dir)
    return next((candidate for candidate in candidates if candidate.is_file()), None)
