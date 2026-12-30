# Combined command-line wheel preview

This [5.3.5 experiment](execplans/roadmap-5.3.5.md) measured one unpublished
wheel on CPython 3.14.7, Linux x86-64, glibc 2.39. The audit command was absent
from help. No scanner, feed, hosted gate, consumer shadow run or release was
qualified. Keep every existing consumer check. A zero discovery status still
reports unverified coverage. The complete operating guide and support matrix
remain open.

## Candidate reconstruction

The preview combined the following independently reviewed inputs outside the
evidence branch. These are candidate revisions, not approvals.

| Role                                     | Git commit                                 |
| ---------------------------------------- | ------------------------------------------ |
| Starting tree from PR 85                 | `ea7599cf2cc55f5aed4435a1aad344d608ea546f` |
| Merge without committing from PR 65      | `64d0d8ba795407aa0e140c1ceb4f960fdcac16d3` |
| Apply indexed three-way delta from PR 82 | `5348f3b3952db34e090db9ef737c7feacf8faa11` |

1. Start a detached checkout of the first commit. Run
   `git merge --no-ff --no-commit 64d0d8b`. With Weave 0.7.1, the conflicting
   paths were `jobsworth/cli.py` and `tests/test_policy_documents.py`. Keep the
   policy file reader from PR 65, registrations and dispatch from PR 85, and
   the wrapped application mock with the exact category assertions. On public
   unexpected errors, emit the first matching built-in category from
   ValueError, OSError and Exception. Keep private errors generic. Stage both
   resolutions. Review the merged entry-point tests and bounded runtime
   dependencies.
2. Apply the binary full-index diff from the merge base of PRs 85 and 82
   to the pinned PR 82 with `git apply --index --3way`. Append both sides of
   each documentation conflict, retaining the developer guide, user guide and
   design additions in that order within each side. In the CLI, register
   discovery and route its argument vector separately with parser diagnostics
   disabled. Emit discovery-specific failures for invalid requests and
   unexpected errors. Preserve explicit argument injection in the entry point.
   Stage all resolutions and check for conflict markers.
3. Save `git diff --binary --full-index --cached HEAD` outside the checkout.
   Applying the patch with `git apply --index` to an independent clean checkout
   of PR 85 reproduced the exact index tree. The replay had no unstaged or
   extra untracked inputs. The patch and conflict-stage records are local to
   the leased wheel535 area. Exact patch replay depends on retaining those
   files. This note describes the resolution semantics and records comparison
   digests, without distributing a runtime patch.

| Object                         | Identity                                                           |
| ------------------------------ | ------------------------------------------------------------------ |
| Combined Git tree              | `a70c28ab829c65b36d919e4dd14ba7704be3ea7c`                         |
| Resolved CLI blob              | `0aef961d240c9b777038567d66d69580235104fb`                         |
| Resolved diagnostic tests blob | `13bc653f5b8ff9a8117a5e4ff3fb702afc8afc6a`                         |
| Patch SHA-256                  | `2b4d5d8c0c410f937e42615ee955c445c7d6b1f7fee4a8c26ee52f1609a2ea29` |
| Lock SHA-256                   | `1ea0394e71a36c8eb4422cc7b925354e7141f838ac5c1399002bc12ba36f7af3` |
| Wheel SHA-256                  | `62dc3298a0d4e4b305de4d53d52b517316baf7e0ddada195c49facc30cb62060` |

## Install and exercise

Run `uv sync --offline --frozen` and `make build-release` on the preview. The
build used Hatchling 1.33.0. The entry-point, policy document and discovery
test modules passed 148 tests including one snapshot. This is a targeted run.
It does not establish a full combined gate result.

Export the runtime lock with
`uv export --offline --frozen --no-dev --no-emit-project`. Install that export
into a fresh environment with `uv pip install --offline --require-hashes`, then
install the wheel with `--offline --no-deps`. The package check passed. The
console script selected the isolated interpreter, and all 39 Python modules
matched across the tree, wheel and installation. This single build establishes
no repeat-build claim.

Run outside the checkout with PYTHONPATH unset. Use the policy configuration
fixture and the document field of the ledger fixture as exceptions.toml. The
outer fixture table itself failed admission. Select root `.`, profile
`cargo-locked-v1` and instant `2026-12-29T10:00:00Z`. The draft was ineligible.
For discovery, use the discovery-cargo fixture with empty Cargo.toml and
Cargo.lock files. For recorded decisions, use the entry-point test's recorded
decision, identifier and report. Check the returned occurrence and acceptance
independently.

| Input                   | SHA-256                                                            |
| ----------------------- | ------------------------------------------------------------------ |
| Policy configuration    | `ba8364f6d619cb02a1dd1c7fe21142c30b4c825e0ae34aa7814f25661637d0f4` |
| Extracted ledger        | `b0921479ce9a3eeb792bc0176d6b5be246b4bb58dac3233052a78810ca7456ea` |
| Discovery configuration | `196adc61b3e91f44318baaeeb5900a9f101342d0d1073745a4e3797df37ec545` |
| Decision                | `b957e5db90bfd0e49cb861e5611dbb66c96c36dc850b786c9cae7676be6a40cb` |
| Report                  | `8c5ae63fa417942190ec4d9bcb553fbe60adcdb653cfc4b5b423e7b17b3dd843` |

Missing report bytes produced status 2. Missing policy input, an invalid
instant and an unknown discovery option produced 3. In the installed
dispatcher, three injected private subclasses produced 4 with the exact
internal error envelope and only their built-in category on standard error.

## Process costs

On an AMD Ryzen 9 3900 with initial one-minute load 29.08, measure from before
process launch through exit and output capture with a monotonic timer. Discard
one warmup per command and time ten fresh processes with warm filesystem
caches. Every sample returned zero, empty standard error and byte-identical
output within its group. The shared host and small synthetic inputs limit
comparisons. These measurements include interpreter startup and exclude
scanning, storage retention, and hosted overhead.

| Probe             | Median milliseconds | Range in milliseconds |
| ----------------- | ------------------: | --------------------: |
| python -I -c pass | 14.85               | 14.06–20.31           |
| jobsworth --help  | 300.04              | 217.80–400.68         |
| policy check      | 174.00              | 146.19–202.80         |
| policy explain    | 175.84              | 153.60–219.48         |
| explain           | 151.66              | 142.08–193.21         |
| discover          | 183.05              | 163.74–220.81         |
