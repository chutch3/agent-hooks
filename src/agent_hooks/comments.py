"""no-untagged-comments: reject Python line comments that don't announce why they exist.

Agents narrate: section banners, "loop over the items", restated code. Explanations belong
in names and docstrings. A comment is only allowed when it says something the code can't,
and it has to start with an intent tag:

    # important: ...   # note: ...   # hack: ...   # warning: ...   # todo: ...   # fixme: ...

A tagged comment may wrap onto following comment lines in the same column. An optional
owner/issue in parentheses is accepted (``# TODO(alice): ...``), which keeps
the hook compatible with ruff's flake8-todos (TD) rules. Tool pragmas (``noqa``,
``type:``, ``ty:``, ``pyright:``, ``mypy:``, ``fmt:``, ``pragma``, ``ruff:``, ``isort:``)
always pass, as does a shebang or encoding line at the top of the file.
"""

import argparse
import re
import sys
import tokenize
from collections.abc import Sequence

DEFAULT_TAGS = ("important", "note", "hack", "warning", "todo", "fixme")
PRAGMA = re.compile(r"#\s*(noqa\b|type:|ty:|pyright:|mypy:|fmt:|pragma\b|ruff:|isort:)", re.IGNORECASE)
CODING = re.compile(r"#.*coding[:=]")


def tag_pattern(tags: Sequence[str]) -> re.Pattern[str]:
    names = "|".join(re.escape(t) for t in tags)
    return re.compile(rf"#\s*({names})(\([^)]*\))?:", re.IGNORECASE)


def untagged_comments(path: str, tags: Sequence[str] = DEFAULT_TAGS) -> list[tuple[int, str]]:
    """Return (line, comment) for every comment in `path` that isn't tagged or a pragma."""
    allowed = tag_pattern(tags)
    found = []
    block_end: tuple[int, int] | None = None
    with open(path, "rb") as fh:
        for tok in tokenize.tokenize(fh.readline):
            if tok.type != tokenize.COMMENT:
                continue
            text, (line, col) = tok.string, tok.start
            own_line = tok.line[:col].strip() == ""
            if block_end and own_line and block_end == (line - 1, col):
                block_end = (line, col)
                continue
            block_end = None
            if line <= 2 and (text.startswith("#!") or CODING.match(text)):
                continue
            if allowed.match(text):
                block_end = (line, col) if own_line else None
                continue
            if PRAGMA.match(text):
                continue
            found.append((line, text))
    return found


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="no-untagged-comments",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("files", nargs="*")
    parser.add_argument(
        "--tags",
        default=",".join(DEFAULT_TAGS),
        help="comma-separated tags a comment may start with (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    tags = tuple(t.strip() for t in args.tags.split(",") if t.strip())

    failed = False
    for path in args.files:
        try:
            problems = untagged_comments(path, tags)
        except (tokenize.TokenError, SyntaxError, UnicodeDecodeError) as exc:
            print(f"{path}: could not tokenize ({exc})")
            failed = True
            continue
        for line, text in problems:
            print(f"{path}:{line}: untagged comment {text!r}")
            failed = True
    if failed:
        print(
            "\nDelete it, move it into a name or docstring, or tag why it matters "
            f"({', '.join(t + ':' for t in tags)})."
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
