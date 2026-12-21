"""require-frozen-revs: every pre-commit hook repo must be pinned to a full commit SHA.

A tag like ``rev: v6.0.0`` can be moved to point at different code; a 40-character commit
SHA can't. Hooks run with your permissions locally and in CI, so a moved tag is a
supply-chain attack. ``pre-commit autoupdate --freeze`` pins every repo to a SHA and
keeps the version readable in a trailing ``# frozen: v6.0.0`` comment.

``repo: local`` and ``repo: meta`` have no ``rev`` and are ignored.
"""

import argparse
import re
import sys
from collections.abc import Sequence

REV = re.compile(r"""^\s*-?\s*rev:\s*['"]?([^\s'"#]*)['"]?""")
SHA = re.compile(r"[0-9a-f]{40}")


def unfrozen_revs(path: str) -> list[tuple[int, str]]:
    """Return (line, rev) for every `rev:` in `path` that isn't a full commit SHA."""
    found = []
    with open(path, encoding="utf-8") as fh:
        for number, line in enumerate(fh, start=1):
            match = REV.match(line)
            if match and not SHA.fullmatch(match.group(1)):
                found.append((number, match.group(1)))
    return found


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="require-frozen-revs",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("files", nargs="*")
    args = parser.parse_args(argv)

    failed = False
    for path in args.files:
        for line, rev in unfrozen_revs(path):
            print(f"{path}:{line}: rev {rev!r} is not a commit SHA")
            failed = True
    if failed:
        print("\nPin every repo to a commit SHA: pre-commit autoupdate --freeze")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
