from pathlib import Path

import pytest

from agent_hooks.comments import main, untagged_comments


def write(tmp_path: Path, source: str) -> str:
    path = tmp_path / "sample.py"
    path.write_text(source)
    return str(path)


@pytest.mark.parametrize(
    "comment",
    [
        "# important: the printer reports false runouts mid-print",
        "# note: units are mm/s",
        "# Hack: vendor API returns strings",
        "# WARNING: blocks the event loop",
        "# todo: drop once upstream fixes #12",
        "# TODO(alice): handle IPv6",
        "# FIXME(#42): off by one",
    ],
)
def test_tagged_comments_pass(tmp_path: Path, comment: str) -> None:
    assert untagged_comments(write(tmp_path, f"x = 1  {comment}\n")) == []


@pytest.mark.parametrize(
    "comment",
    [
        "# noqa: E501",
        "# type: ignore[attr-defined]",
        "# ty: ignore[unresolved-import]",
        "# pyright: ignore",
        "# fmt: off",
        "# pragma: no cover",
        "# ruff: noqa: F401",
        "# isort: skip",
    ],
)
def test_pragmas_pass(tmp_path: Path, comment: str) -> None:
    assert untagged_comments(write(tmp_path, f"x = 1  {comment}\n")) == []


def test_shebang_and_coding_pass(tmp_path: Path) -> None:
    source = "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\nx = 1\n"
    assert untagged_comments(write(tmp_path, source)) == []


@pytest.mark.parametrize(
    "comment",
    [
        "# loop over the items",
        "# ---------- helpers ----------",
        "# importantly, this is fine",
        "# note that this is narration",
        "# TODO handle errors",
        "#",
    ],
)
def test_untagged_comments_fail(tmp_path: Path, comment: str) -> None:
    path = write(tmp_path, f"x = 1\n{comment}\ny = 2\n")
    assert untagged_comments(path) == [(2, comment)]


def test_tagged_comment_may_wrap(tmp_path: Path) -> None:
    source = "def f():\n    # important: first line\n    # continues here\n    #   and here\n    return 1\n"
    assert untagged_comments(write(tmp_path, source)) == []


def test_wrap_needs_adjacent_aligned_lines(tmp_path: Path) -> None:
    source = (
        "# important: tagged\n"
        "\n"
        "# after a blank line\n"
        "x = 1\n"
        "    # note: tagged, indented\n"
        "# different column\n"
        "y = 2  # note: trailing\n"
        "# below a trailing comment\n"
    )
    assert untagged_comments(write(tmp_path, source)) == [
        (3, "# after a blank line"),
        (6, "# different column"),
        (8, "# below a trailing comment"),
    ]


def test_hash_inside_strings_is_ignored(tmp_path: Path) -> None:
    source = "colour = '#FC9DA9'\nurl = \"http://host/#anchor\"\n"
    assert untagged_comments(write(tmp_path, source)) == []


def test_custom_tags(tmp_path: Path) -> None:
    path = write(tmp_path, "x = 1  # why: needed for the API\ny = 2  # note: not allowed now\n")
    assert untagged_comments(path, ("why",)) == [(2, "# note: not allowed now")]


def test_main_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good = tmp_path / "good.py"
    good.write_text("x = 1  # important: keep\n")
    bad = tmp_path / "bad.py"
    bad.write_text("x = 1  # set x\n")

    assert main([str(good)]) == 0
    assert main([str(good), str(bad)]) == 1
    out = capsys.readouterr().out
    assert f"{bad}:1: untagged comment '# set x'" in out
    assert main(["--tags", "set x", str(bad)]) == 1


def test_untokenizable_file_fails(tmp_path: Path) -> None:
    bad = tmp_path / "broken.py"
    bad.write_text('x = """unterminated\n')
    assert main([str(bad)]) == 1
