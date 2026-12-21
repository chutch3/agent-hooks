# agent-hooks

Pre-commit hooks and presets for repositories where AI agents write much of the code.

Most of what agents get wrong is already caught by mature tools if you turn the right
rules on. This repo is mostly that wiring (presets), plus a hook for the one habit nothing
else catches: narrating code with comments.

## Hooks

| id | language | what it does |
|---|---|---|
| `no-untagged-comments` | Python | Fails any comment that doesn't start with an intent tag: `important:`, `note:`, `hack:`, `warning:`, `todo:`, `fixme:` (an owner/issue is allowed: `TODO(alice):`). Tool pragmas (`noqa`, `type:`, `ty:`, `fmt:`, ...) and shebang/encoding lines pass. Change the tags with `args: [--tags=important,note]`. |
| `require-frozen-revs` | any | Fails any `rev:` in `.pre-commit-config.yaml` that isn't a full commit SHA. Tags can be moved to point at different code; SHAs can't. Fix with `pre-commit autoupdate --freeze`. |

```yaml
- repo: https://github.com/chutch3/agent-hooks
  rev: <commit sha>  # frozen: v0.2.0
  hooks:
      - id: no-untagged-comments
      - id: require-frozen-revs
```

## Presets

Copy what you need from `presets/`:

| file | language | covers |
|---|---|---|
| `pre-commit-config.yaml` | mixed (each hook marked) | the full set below, wired together |
| `ruff.toml` | Python | commented-out code (`ERA`), swallowed errors (`S110`, `S112`, `BLE`, `E722`), leftover `print` (`T20`), blanket `noqa` (`PGH`), ownerless TODOs (`TD`), async pitfalls, bugbear, and more |
| `gitleaks.toml` | any | default secret rules + private IPv4 addresses + absolute home-directory paths |

The `no-chat-artifacts` hook in the pre-commit preset is a `pygrep` pattern (no install)
that catches pasted chat text such as "Here's the updated code" in any text file.

### Which tool catches what

| agent habit | caught by |
|---|---|
| commented-out code | ruff `ERA001` |
| `except: pass` / swallowed errors | ruff `S110`, `S112`, `BLE001`, `E722` |
| debugging `print()` left in | ruff `T201` |
| blanket `# noqa` / `# type: ignore` | ruff `PGH` |
| secrets, private IPs, home paths | gitleaks + `gitleaks.toml` |
| chat text pasted into files | `no-chat-artifacts` (pygrep) |
| narration comments | **`no-untagged-comments`** (this repo) |
| pre-commit hooks pinned to movable tags | **`require-frozen-revs`** (this repo) |
| GitHub Actions pinned to movable tags, broad token permissions | zizmor (`unpinned-uses`, `excessive-permissions`); pinact rewrites tags to SHAs |
| Python dependencies swapped or tampered with | `uv.lock` (exact versions + sha256 per file) with `uv sync --locked` |
| freshly published malicious releases | uv `exclude-newer` cooldown (below) |
| dependencies with known vulnerabilities | `uv audit` (`uv-audit` hook in the preset) |

### Dependency cooldown (uv)

Most malicious package releases are caught and pulled within days. Have uv only resolve
releases that are at least a week old:

```toml
[tool.uv]
exclude-newer = "7 days"
```

The lockfile records the rolling window, not a date, so it doesn't go stale. Keep version
floors loose (`ruff>=0.17`, not `>=0.17.8`) so there is always something old enough.

Personal details (your email, your name) differ per person, so add them as your own
gitleaks rules locally rather than in a shared preset.

## Language support

Python today. The secret and chat-artifact checks already work on any file. Comments in
other languages (shell, YAML, JS/TS, Go, Rust) are next; the plan is a tree-sitter backend
so comments are found reliably, without being fooled by `#` or `//` inside strings.

## Development

```sh
uv sync
uv run pytest
uv run pre-commit install
```

### Releasing

Releases are automated with [python-semantic-release](https://python-semantic-release.readthedocs.io)
from conventional commits. Pull requests are squash-merged, so the PR title becomes the commit
on `main` and decides the bump: `feat:` is a minor release, `fix:` and `perf:` a patch, and
`ci:`, `chore:`, `docs:`, `test:` don't release.

- **Stable:** every Monday at 13:00 UTC, or on demand, the Release workflow runs every check,
  then bumps the version, updates `CHANGELOG.md` and `uv.lock`, commits `chore: release X.Y.Z`,
  tags it and publishes the GitHub release.
- **Alpha / beta:** run the Release workflow on any branch, a PR's included, with channel
  `alpha` or `beta`. It tags the branch's current commit (`v0.3.0-alpha.1`) and publishes a
  GitHub prerelease without committing anything to the branch.

```sh
gh workflow run release.yml                                  # stable, from main
gh workflow run release.yml --ref my-branch -f channel=alpha # prerelease from a branch
```

CI runs every pre-commit hook on pushes to `main` and on pull requests.

## License

MIT
