"""Duplicate detection: size -> partial hash -> full hash. Pure stdlib."""
from __future__ import annotations

import fnmatch
import hashlib
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

PARTIAL = 64 * 1024
CHUNK = 1024 * 1024
KEEP_POLICIES = ("oldest", "newest", "shortest", "first")


@dataclass
class Group:
    size: int
    digest: str
    files: list[Path] = field(default_factory=list)

    @property
    def wasted(self) -> int:
        """Bytes freed if only one copy is kept."""
        return self.size * (len(self.files) - 1)


def human(n: int) -> str:
    x = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if x < 1024 or unit == "GB":
            return f"{int(x)} B" if unit == "B" else f"{x:.1f} {unit}"
        x /= 1024
    return f"{n} B"


def iter_files(roots: Iterable[Path], min_size: int = 1, include_hidden: bool = False,
               exclude: Iterable[str] = ()) -> Iterator[Path]:
    """Yield regular files (symlinks skipped) under roots, deduplicated by real inode."""
    exclude = list(exclude)
    seen: set[tuple[int, int]] = set()
    for root in roots:
        root = Path(root)
        if root.is_file():
            candidates = [(root.parent, [], [root.name])]
        else:
            candidates = os.walk(root)
        for dirpath, dirnames, filenames in candidates:
            if not include_hidden:
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                filenames = [f for f in filenames if not f.startswith(".")]
            dirnames[:] = sorted(d for d in dirnames if not any(fnmatch.fnmatch(d, p) for p in exclude))
            for name in sorted(filenames):
                if any(fnmatch.fnmatch(name, p) for p in exclude):
                    continue
                path = Path(dirpath) / name
                try:
                    if path.is_symlink():
                        continue
                    st = path.stat()
                except OSError:
                    continue
                if st.st_size < min_size:
                    continue
                key = (st.st_dev, st.st_ino)
                if st.st_ino and key in seen:  # hard link to a file we already have
                    continue
                seen.add(key)
                yield path


def _hash(path: Path, limit: int | None = None) -> str | None:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            if limit is not None:
                h.update(f.read(limit))
            else:
                while chunk := f.read(CHUNK):
                    h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def find_duplicates(paths: Iterable[Path]) -> list[Group]:
    """Group byte-identical files. Biggest wasted space first."""
    by_size: dict[int, list[Path]] = {}
    for p in paths:
        by_size.setdefault(p.stat().st_size, []).append(p)
    groups: list[Group] = []
    for size, same in by_size.items():
        if len(same) < 2:
            continue
        partial: dict[str, list[Path]] = {}
        for p in same:
            d = _hash(p, PARTIAL)
            if d:
                partial.setdefault(d, []).append(p)
        for cand in partial.values():
            if len(cand) < 2:
                continue
            if size <= PARTIAL:  # partial hash already covered the whole file
                full = {_hash(p, PARTIAL) or "": cand}
            else:
                full = {}
                for p in cand:
                    d = _hash(p)
                    if d:
                        full.setdefault(d, []).append(p)
            for digest, files in full.items():
                if len(files) > 1:
                    groups.append(Group(size, digest, sorted(files)))
    groups.sort(key=lambda g: (-g.wasted, str(g.files[0])))
    return groups


def choose_keeper(files: list[Path], policy: str = "oldest") -> Path:
    if policy not in KEEP_POLICIES:
        raise ValueError(f"unknown keep policy: {policy}")
    if policy == "first":
        return sorted(files)[0]
    if policy == "shortest":
        return min(files, key=lambda p: (len(str(p)), str(p)))
    mt = lambda p: (p.stat().st_mtime, str(p))
    return min(files, key=mt) if policy == "oldest" else max(files, key=mt)


def plan_removal(groups: list[Group], policy: str = "oldest") -> list[tuple[Path, Path]]:
    """[(file_to_remove, kept_file)] for every group."""
    out = []
    for g in groups:
        keep = choose_keeper(g.files, policy)
        out += [(p, keep) for p in g.files if p != keep]
    return out


def apply_removal(plan: list[tuple[Path, Path]], move_to: Path | None = None) -> int:
    """Delete (or move into move_to) each planned file. Returns bytes freed.

    Refuses to touch a file unless its keeper still exists and has the same size.
    """
    freed = 0
    for victim, keeper in plan:
        if not keeper.exists() or keeper.stat().st_size != victim.stat().st_size:
            raise RuntimeError(f"refusing to remove {victim}: keeper {keeper} changed")
        size = victim.stat().st_size
        if move_to is None:
            victim.unlink()
        else:
            move_to.mkdir(parents=True, exist_ok=True)
            dest = move_to / victim.name
            n = 1
            while dest.exists():
                dest = move_to / f"{victim.stem}.{n}{victim.suffix}"
                n += 1
            shutil.move(str(victim), dest)
        freed += size
    return freed
