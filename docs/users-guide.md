# jobsworth Users' Guide

## Quality Gates

Before the first quality-gate run, initialize Git at the generated project root
with `git init`. Python source discovery and Markdown table formatting use Git
repository metadata.

Generated projects use `make all` as the standard local quality gate. It runs
these targets in order:

- `build`: create the local virtual environment and install development
  dependencies with `uv sync --group dev`.
- `check-fmt`: check Ruff formatting for Python sources and, when Rust is
  enabled, `cargo fmt` for the Rust extension.
- `lint`: run `lint-python` and, when Rust is enabled, `lint-rust`.
- `typecheck`: run `ty check`.
- `test`: run pytest and, when Rust is enabled, Rust tests.
- `spelling`: regenerate `typos.toml` and check repository-wide spelling.

Run `make markdownlint` separately to lint Markdown and run the same spelling
gate. Run `make audit` separately to check dependencies with `pip-audit` and,
when Rust is enabled, `cargo audit`.

The Python baseline is `3.14` (minimum: 3.12). The `.python-version` file
selects Python 3.14 for local uv commands.

Git discovers Python sources from tracked and untracked files, including hidden
action directories. `lint-python` runs Ruff 0.17.8 and Interrogate for 100%
docstring coverage, followed by the pinned base Pylint (`PYLINT_VERSION`). It
uses the interpreter selected for the baseline:

uv-managed CPython 3.14 (`PYLINT_PYTHON`)

The base sweep keeps `syntax-error` enabled, so a module that the interpreter
cannot parse fails linting rather than being skipped.

The DF12 Python Lints v0.4.0 Pylint plugin adds its configured project rules.
DF12 Pylint, Ambrleaks, Skylos, Vulture, and the duplication detector run as
isolated tools on Python 3.14. Ambrleaks checks `tests/`; Skylos checks the
repository, and Vulture checks test helpers. The duplication gate installs its
pinned Nose detector with the shared verified installer before checking
duplication families. `make lint-actions` validates GitHub Actions sources with
actionlint, action-validator, yamllint, and shellcheck.

Ruff and `ty` run as isolated tools on Python 3.14; `ty` is pinned to 0.0.56.
The Makefile pins mdtablefix to 0.6.1 for Markdown table formatting. CI
installs these CLI tools and runs `make markdownlint`.

The spelling target regenerates `typos.toml` from the live shared dictionary
and the `typos.local.toml` overlay on every run, so `typos.toml` is never drift
checked in continuous integration. Run `make spelling` directly when updating
documentation; commit the regenerated `typos.toml`. An ignored local cache
remains usable when the shared source is temporarily offline.

Pytest discovery is limited to the top-level `tests/` tree. Keep generated
project unit tests there rather than in package module directories or
`unittests/` subdirectories, because CI coverage runs through xdist-backed
SlipCover support.

When the Rust extension is enabled, `lint-rust` runs:

- `cargo doc` with warnings denied;
- `cargo clippy` with the generated Clippy configuration; and
- Whitaker with `whitaker --all`.

The generated Makefile never installs Whitaker; it fails with a clear error
when the wrapper is missing. Install it yourself with `whitaker-installer` (see
<https://github.com/leynos/whitaker>) before running local Rust linting.

## Dependency Auditing

Run `make audit` to check generated project dependencies for known
vulnerabilities. All generated projects run `pip-audit` against the Python
environment created by `uv sync --group dev`. CI skips `make audit` for
Dependabot pull requests; a weekly scheduled audit on the default branch is the
compensating control. Rust-enabled projects also run `cargo audit` from the
`rust_extension` crate directory.

## Scheduled Mutation Testing

The `.github/workflows/mutation-testing.yml` workflow runs mutation testing
daily at 09:30 UTC and can also be started manually from GitHub Actions. Adjust
the generated cron schedule to stagger it against other repositories.

For projects whose minimum Python version is 3.13 or newer, the workflow runs
mutmut against `jobsworth/`. The Python mutation job is omitted for older
baselines because the shared workflow helpers require Python 3.13 or newer.

## Rust Test Behaviour

Rust-enabled projects use `cargo nextest run` when `cargo-nextest` is
available. If `cargo-nextest` is not installed, the generated `test` target
falls back to `cargo test`. Rust documentation tests still run through
`cargo test --doc`.

If cargo is missing from the local environment, generated Rust test targets
fail early with a clear error instead of falling through to an unusable `cargo`
invocation.

## Local GitHub Actions Validation

The generated Makefile supports optional local workflow validation using
[`act`](https://github.com/nektos/act). When `act` is installed and Docker is
available, pass `WITH_ACT=1` to the `test` target:

```bash
make test WITH_ACT=1
```

This sets `RUN_ACT_VALIDATION=1` for the pytest invocation, enabling the
act-based integration tests that run the generated CI workflow locally. Omitting
`WITH_ACT` (or setting it to `0`) skips act validation; the rest of the test
suite runs unchanged.

## Refreshing shared documentation

Preview updates to existing reference documents with:

```bash
uv run --script scripts/docs_refresh.py --dry-run
```

Omit `--dry-run` to replace matching documents with the latest versions from
`leynos/agent-helper-scripts` on `main`. This overwrites local edits to shared
documents; review the resulting Git diff. Project-specific documents are left
untouched. See the
[developer guide](developers-guide.md#refreshing-shared-documentation) for
matching rules and directory options.

## Cleaning Local State

Run `make clean` to remove local build and cache outputs, including `.venv`,
`.uv-cache`, `.uv-tools`, Python cache directories, coverage outputs, and Rust
`target` output when the Rust extension is enabled.

## Check supplied Cargo identities

The library accepts a bounded version 4 Cargo lock inventory. A lock records
possible package identities. It cannot establish which roots, features or
platform were selected. The caller must supply those facts independently with a
matching metadata capture.

A selected result identifies one exact package within that capture. A lock-only
result means the named external source is present in the lock but absent from
the selected package set. Unknown means the supplied evidence cannot establish
either outcome. For example, a missing Git revision or an ambiguous local
manifest cannot identify a selected package. Unknown results cannot authorize
exceptions. The library does not run Cargo or perform an audit.

Unused Cargo patches are separate inventory entries. They never establish
selection or lock-only status. Invalid semantic versions, malformed HTTPS
authorities and contradictory active and unused rows invalidate the whole
inventory. If two selected local packages share a manifest, binding remains
unknown even when their names differ.

Package names must begin with a Unicode identifier start or underscore. Later
positions also allow hyphens and Unicode join controls. Names retain their
exact spelling. A malformed name in any row invalidates admission. Use only
metadata receipts from a trusted caller. Digest equality alone cannot identify
the producer of a receipt.

Call `jobsworth.cargo_lock.inventory` on the original lock bytes to inspect the
inventory. For binding, supply a package reference, an independently chosen
`CargoSelection` and authenticated `Evidence` containing the lock, metadata and
capture receipt. For example, with those inputs already in hand:

```python
from jobsworth.cargo_lock import bind_reference, inventory

lock = inventory(evidence.lock)
binding = bind_reference(reference, selection, evidence)
```

If `lock` is `None`, binding returns `UNKNOWN`. Only `SELECTED` supplies an
identifier. Keep it with the capture that established it. A different feature
switch can invalidate that capture even when the bytes are unchanged.
