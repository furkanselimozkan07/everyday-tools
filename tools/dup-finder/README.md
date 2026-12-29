# dup-finder

Find duplicate files and reclaim disk space — safely. Stdlib-only (Python 3.10+).
Handy for cleaning downloaded lecture slides, photo dumps and repeated PDFs.

```bash
python -m dupfinder ~/Downloads ~/Documents            # report groups + reclaimable space
python -m dupfinder ~/Downloads --min-size 100KB --exclude "*.tmp"
python -m dupfinder ~/Downloads --delete                # DRY RUN: shows what would go
python -m dupfinder ~/Downloads --delete --keep newest --apply
python -m dupfinder ~/Downloads --move-to ~/dup-trash --apply   # move instead of delete
python -m dupfinder ~/Downloads --json                  # machine-readable
```

## How it works
1. Files are grouped by **size**; unique sizes are dropped immediately.
2. Same-size files are compared by a SHA-256 of the **first 64 KB**.
3. Only remaining candidates are fully hashed, so big non-duplicates are rarely read in full.

## Safety
- `--delete` / `--move-to` are a **dry run** until you add `--apply`.
- One copy per group always survives (`--keep oldest|newest|shortest|first`).
- Before removing, the keeper is re-checked to still exist with the same size.
- Symlinks are skipped; hard links to the same inode are counted once. Hidden files are skipped unless `--hidden`.

Inspired by the size → partial hash → full hash approach of [fdupes](https://github.com/adrianlopezroche/fdupes) and [jdupes](https://github.com/jbruchon/jdupes); the code is an independent implementation.

Tests: `python -m pytest`
