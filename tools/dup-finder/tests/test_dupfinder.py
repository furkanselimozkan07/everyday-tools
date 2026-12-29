import io
import json
import os

import pytest

from dupfinder.cli import main, parse_size
from dupfinder.core import (PARTIAL, apply_removal, choose_keeper,
                            find_duplicates, human, iter_files, plan_removal)


def w(p, data, mtime=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    if mtime:
        os.utime(p, (mtime, mtime))
    return p


@pytest.fixture
def tree(tmp_path):
    w(tmp_path / "a/x.txt", b"hello", 1000)
    w(tmp_path / "b/x_copy.txt", b"hello", 2000)
    w(tmp_path / "b/other.txt", b"world")
    w(tmp_path / "c/same_size.txt", b"hellO")
    return tmp_path


def dups(root, **kw):
    return find_duplicates(list(iter_files([root], **kw)))


def test_finds_exact_duplicates_only(tree):
    (g,) = dups(tree)
    assert sorted(f.name for f in g.files) == ["x.txt", "x_copy.txt"]
    assert g.wasted == 5


def test_large_files_differing_after_partial_block(tmp_path):
    base = b"A" * PARTIAL
    w(tmp_path / "1.bin", base + b"1" * 10)
    w(tmp_path / "2.bin", base + b"2" * 10)
    w(tmp_path / "3.bin", base + b"1" * 10)
    (g,) = dups(tmp_path)
    assert sorted(f.name for f in g.files) == ["1.bin", "3.bin"]


def test_hidden_min_size_exclude(tmp_path):
    w(tmp_path / ".h/a", b"data"); w(tmp_path / "b", b"data")
    w(tmp_path / "c.log", b"data")
    assert dups(tmp_path) != [] and len(dups(tmp_path)[0].files) == 2  # b + c.log
    assert len(dups(tmp_path, include_hidden=True)[0].files) == 3
    assert dups(tmp_path, exclude=["*.log"]) == []
    assert dups(tmp_path, min_size=10) == []


def test_symlink_and_hardlink_not_counted(tmp_path):
    a = w(tmp_path / "a", b"zzz")
    os.symlink(a, tmp_path / "link")
    os.link(a, tmp_path / "hard")
    assert dups(tmp_path) == []


def test_keep_policies(tree):
    (g,) = dups(tree)
    assert choose_keeper(g.files, "oldest").name == "x.txt"
    assert choose_keeper(g.files, "newest").name == "x_copy.txt"
    assert choose_keeper(g.files, "first").name == "x.txt"
    assert choose_keeper(g.files, "shortest").name == "x.txt"
    with pytest.raises(ValueError):
        choose_keeper(g.files, "bogus")


def test_apply_delete_and_move(tree, tmp_path_factory):
    (g,) = dups(tree)
    plan = plan_removal([g], "oldest")
    assert [v.name for v, _ in plan] == ["x_copy.txt"]
    trash = tmp_path_factory.mktemp("trash")
    assert apply_removal(plan, trash) == 5
    assert (trash / "x_copy.txt").exists() and (tree / "a/x.txt").exists()
    assert dups(tree) == []


def test_apply_refuses_when_keeper_gone(tree):
    (g,) = dups(tree)
    plan = plan_removal([g])
    plan[0][1].unlink()
    with pytest.raises(RuntimeError):
        apply_removal(plan)
    assert plan[0][0].exists()


def test_cli_report_dry_run_and_apply(tree):
    buf = io.StringIO()
    assert main([str(tree), "--delete"], out=buf) == 0
    assert "Dry run" in buf.getvalue() and (tree / "b/x_copy.txt").exists()
    buf = io.StringIO()
    main([str(tree), "--delete", "--apply"], out=buf)
    assert not (tree / "b/x_copy.txt").exists() and (tree / "a/x.txt").exists()


def test_cli_json_and_errors(tree, capsys):
    buf = io.StringIO()
    main([str(tree), "--json"], out=buf)
    data = json.loads(buf.getvalue())
    assert data["scanned"] == 4 and len(data["groups"]) == 1
    assert main([str(tree / "nope")]) == 2
    assert main([str(tree), "--min-size", "abc"]) == 2


def test_helpers():
    assert parse_size("10KB") == 10240 and parse_size("1.5MB") == 1572864 and parse_size("7") == 7
    assert human(512) == "512 B" and human(2048) == "2.0 KB"
