from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
import tempfile

def slugify(title: str) -> str:
    """Convert an arbitrary note title into a lowercase, hyphen-separated slug.

    Falls back to 'untitled' when no alphanumeric characters remain so
    generated filenames are always non-empty and safe for common filesystems.
    """
    # Collapse runs of non-alphanumeric characters into a single hyphen.
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "untitled"

def resolve_note_path(root: Path, title: str, now: datetime | None = None) -> Path:
    """Build a dated Markdown file path inside ``root`` and block path escapes.

    Uses ``resolve()`` so symlinks and relative segments are normalized before
    checking containment under ``root``.
    """
    root = root.resolve()
    stamp = (now or datetime.now()).strftime("%Y-%m-%d")
    candidate = (root / f"{stamp}-{slugify(title)}.md").resolve()
    # Guard against directory traversal even if slugify is later changed.
    if root not in candidate.parents:
        raise ValueError("Note path escapes note directory")
    return candidate

def atomic_write_text(path: Path, content: str) -> None:
    """Write UTF-8 text atomically using a temp file and POSIX/NTFS replace.

    Creating the temp file in ``path.parent`` keeps both paths on the same
    filesystem, avoiding cross-device rename errors and partial writes during
    crashes or cloud-sync sweeps.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode = "w",
        encoding = "utf-8",
        dir = path.parent,
        prefix = ".tmp-",
        delete = False,
    ) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
    # Atomically swap the completed note into place.
    tmp_path.replace(path)

def format_capture(title: str, body: str, tags: list[str], now: datetime | None = None) -> str:
    """Render a new note with YAML frontmatter, creation timestamp, and tags."""
    ts = (now or datetime.now()).isoformat(timespec="minutes")
    # Strip whitespace and leading '#' so '#work' and ' work ' normalize cleanly.
    clean_tags = [t.strip().lstrip("#") for t in tags]
    frontmatter = ["---", f"title: {title.strip() or 'Untitled'}", f"created: {ts}"]
    if clean_tags:
        frontmatter.append("tags: [" + ", ".join(clean_tags) + "]")
    frontmatter.extend(["---", "", body.rstrip(), ""])
    return "\n".join(frontmatter)  

