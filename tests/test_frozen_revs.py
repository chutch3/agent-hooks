from pathlib import Path

import pytest

from agent_hooks.frozen_revs import main, unfrozen_revs

SHA = "cef0300fd0fc4d2a87a85fa2093c6b283ea36f4b"


def write(tmp_path: Path, body: str) -> str:
    path = tmp_path / ".pre-commit-config.yaml"
    path.write_text(body)
    return str(path)


def test_frozen_config_passes(tmp_path: Path) -> None:
    body = f"""repos:
    - repo: https://github.com/pre-commit/pre-commit-hooks
      rev: {SHA}  # frozen: v6.0.0
      hooks:
          - id: trailing-whitespace
    - repo: https://github.com/astral-sh/ruff-pre-commit
      rev: '{SHA}'
      hooks:
          - id: ruff-check
    - repo: local
      hooks:
          - id: ty
            name: ty
            entry: uv run ty check
            language: system
    - repo: meta
      hooks:
          - id: check-hooks-apply
"""
    assert unfrozen_revs(write(tmp_path, body)) == []


@pytest.mark.parametrize(
    "rev",
    ["v6.0.0", "'v0.17.8'", '"0.13.13"', "main", SHA[:12], SHA.upper(), SHA + "0"],
)
def test_tags_branches_and_short_shas_fail(tmp_path: Path, rev: str) -> None:
    body = f"repos:\n    - repo: https://example.com/hooks\n      rev: {rev}\n"
    assert unfrozen_revs(write(tmp_path, body)) == [(3, rev.strip("'\""))]


def test_rev_as_first_key_of_a_list_item(tmp_path: Path) -> None:
    body = "repos:\n    - rev: v1.0.0\n      repo: https://example.com/hooks\n"
    assert unfrozen_revs(write(tmp_path, body)) == [(2, "v1.0.0")]


def test_main_reports_and_exits(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good = write(tmp_path, f"repos:\n    - repo: x\n      rev: {SHA}\n")
    assert main([good]) == 0

    bad = tmp_path / "other.yaml"
    bad.write_text("repos:\n    - repo: x\n      rev: v1.2.3\n")
    assert main([good, str(bad)]) == 1
    out = capsys.readouterr().out
    assert f"{bad}:3: rev 'v1.2.3' is not a commit SHA" in out
    assert "pre-commit autoupdate --freeze" in out
