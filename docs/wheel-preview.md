# Combined command-line wheel preview

This [5.3.5 experiment](execplans/roadmap-5.3.5.md) covers four unpublished
wheel previews on CPython 3.14.7, Linux x86-64, glibc 2.39. All four lack a
registered audit command. The fourth returned root help for audit help, so a
successful help status alone cannot establish support. No scanner, feed, hosted
gate, consumer shadow run or release was qualified. Keep every existing
consumer check. A zero discovery status still reports unverified coverage. The
complete operating guide and support matrix remain open.

The first build excluded PR 83. The [second build](#second-build-with-pr-83)
includes it. The [third preview](#selection-and-publication-preview) exercises
selection and publication without discovery. The
[fourth preview](#fourth-preview-with-inventory-and-selected-policy) combines
inventory and selected policy. Each receipt applies only to its own inputs.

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
test modules passed 148 tests including one snapshot in a checkout run. The
retained summary does not prove imports came from the measured wheel. Installed
command checks below ran separately.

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

## Second build with PR 83

The
[assessment](https://github.com/leynos/jobsworth/pull/93#issuecomment-8210144228)
identified the missing base and unclear installed test coverage. On
30 December 2026 a second disposable checkout used these Git commits in order.

| Operation      | Revision                                   |
| -------------- | ------------------------------------------ |
| Start at PR 85 | `0966f05754b578c5858a81c026f4a8538d2c0fd9` |
| Merge PR 83    | `034da306b26bb67124b220516f48a4e7b604871f` |
| Apply PR 65    | `d3444d94285492bbc60808161877a4c9d9b8875a` |
| Apply PR 82    | `c903cf0274bba679885ee8aeaa64e81a735ac250` |

### Reconstruct the second tree

1. Run `git merge --no-ff --no-commit 034da30` from the detached first
   revision. The index tree was `de69bb9050cff99377ad51601590b3261a4ceb49`. For
   each remaining revision, set `rev` to the full commit and run the following
   pipeline.

   ```sh
   base=$(git merge-base HEAD "$rev")
   git diff --binary --full-index "$base" "$rev" | git apply --index --3way
   ```

   Capture `git ls-files -u` before resolving and staging each set of
   conflicts. HEAD remains the PR 85 pin throughout.
2. With Weave 0.7.1, PR 65 conflicted in the CLI and policy document tests.
   Retain the combined file reader and PR 85 main function. Pass caught errors
   to the internal error handler. Emit the public category using the first
   matching built-in type as in the original preview. Retain the private
   command dispatch. Use PR 65 document tests with the PR 85 parser mock and
   exit helper, preserving the category assertion. The intermediate tree was
   `bd1803f708d7428b9c7f5bbc184120d3855ec3c3`.
3. PR 82 conflicted in the same three guides as before and the CLI.
   Use `git merge-file --union -p` on stage two, one and three copies in that
   order for each guide. Register discovery on the combined parser. Route
   discovery parser and internal failures to its own envelope. Accept an
   explicit argument vector in main. Review the automatically combined
   entry-point tests against their installed command cases.
4. Save and replay the indexed patch as above against a clean PR 85
   checkout. Both trees matched with no additional build inputs. The patch,
   stages and logs are leased locally under `wheel535/r2`. The recipe and
   identifiers allow comparison after expiry. Exact patch replay still requires
   those leased bytes.

| Object                     | Identity                                                           |
| -------------------------- | ------------------------------------------------------------------ |
| Second tree                | `2d0bee44cad5a8f1ead50a4520b8ff6c84e062c7`                         |
| CLI blob                   | `f5e9723e7b6ba9dcf34f9a93420bc6699fcf06f3`                         |
| Policy document tests blob | `3f3b5de73bcf8114d4ad5bcb07ed76421b5d3936`                         |
| Patch SHA-256              | `ad7b583f9aa47d1e53df14e76dd8cbedfed0b00dac6f359dfd5cf531d1ce47c7` |
| Wheel SHA-256              | `15ebaead56710bd884e3b634734317bba4089be264d5cc7e304f8626dbd9cba5` |

The following Git blobs identify the base, current and incoming versions for
each conflict.

| PR  | Path                             | Stage one                                  | Stage two                                  | Stage three                                |
| --- | -------------------------------- | ------------------------------------------ | ------------------------------------------ | ------------------------------------------ |
| 65  | `jobsworth/cli.py`               | `1116cc5445cd87f91d81852127412f505ebf571c` | `1640c5f0d854178a8c5ba07b1901b71762663158` | `12a4d4da9367579c9fadcf4d3c9589f5d0a10c2e` |
| 65  | `tests/test_policy_documents.py` | `492fde7971b627fb1e17865e078a4d2fec759d43` | `24f384c75401aaa2f38d5b1d58efb084ab8a0d98` | `1d6aac55efd5c3bfdc8324f665118aec8a008252` |
| 82  | `docs/developers-guide.md`       | `516bafbda6377bd2508063c2f4877d7e8478af02` | `99d5766d18492dfce9150d7c74bc315e6aa5b6b9` | `aa7c8a479421b67b48936a0b00ff3d7ae5c7bb84` |
| 82  | `docs/jobsworth-design.md`       | `eb9c5b023b373da3fb32f2cad0ec8201fe8c46fa` | `551a75e414be6c7e52f61d35a187d46ff52c2210` | `dd2eaff2d9ed65d776beb969ec7596a85638211e` |
| 82  | `docs/users-guide.md`            | `44c5b43c9d9ad7e6465e522ba776eee4ca8b60b2` | `493cd9c59c939116bc6fab0fc5f44e54e10f3395` | `baf39e2250ad133392daabb68249e20017fcbb81` |
| 82  | `jobsworth/cli.py`               | `1116cc5445cd87f91d81852127412f505ebf571c` | `8438df4a265a59fc1947e7b8c13e67cb9a8e7b96` | `957acda0d6024e957ef1f644555fff74946914a3` |

### Separate the verification environments

The lock and five input digests matched the first build. Use the same build and
offline runtime installation commands. Both `outcomes.py` and
`package_outcomes.py` matched PR 83 byte for byte. All 45 Python module paths
and bytes matched across checkout, wheel and runtime installation. The isolated
console interpreter and both package checks passed.

Run the following targeted selection from the checkout after frozen sync.

```sh
.venv/bin/python -m pytest -o addopts= -v tests/test_policy_entrypoint.py \
  tests/test_policy_documents.py tests/test_discovery.py tests/test_outcomes.py \
  tests/test_package_matrix.py tests/test_package_outcomes.py
```

All 317 tests passed with one snapshot. Repeat with the same wheel in a second
offline environment using the hashed export including development dependencies.
From outside the checkout, use `python -I -B` and import Jobsworth before
calling `pytest.main` with the same options and absolute test paths. Initially
four modules failed collection because `tests` was unavailable. Append a
directory containing only a `tests` symlink to the checkout tests to
`sys.path`. All 317 passed with one snapshot. All 40 loaded Jobsworth modules
resolved inside the installed package after pytest returned. Twelve entry-point
cases and one standalone import test shared a fixture that built its own wheel.
Those subprocesses cannot attest to the recorded digest of the local build.

### Installed assertions and timing

Use the runtime-only installation for the timed commands. Require zero, empty
standard error and identical output bytes for every invocation, including
warmup. The predeclared checks for standard output were as follows.

- The bare interpreter emits nothing. Help lists discover, policy and
  explain. The absent audit command remains a release blocker.
- Policy check returns schema version one, valid true and empty diagnostics.
  Policy explain reports the first grant as ineligible.
- Explain reports acceptance and the supplied occurrence identifier.
  Discovery reports unverified coverage and observes exactly Cargo.lock and
  Cargo.toml in that order.

A missing report returned 2 and an invalid instant returned 3, with empty
standard output and respectively `incomplete_evidence` and `invalid_request` on
standard error. A missing policy document returned 3 with a single
`unreadable_document` diagnostic at document zero and path `/`. An invalid
discovery option returned 3 with unverified coverage and `invalid_request` at
an empty path. Both JSON failures had empty standard error. Injecting private
subclasses of Exception, ValueError and OSError into parser dispatch returned
4, valid false, schema version one and a single `internal_error` diagnostic at
document zero and path `/`. Only the respective built-in class name appeared on
standard error.

Use the same timing boundary, interpreter, platform and ten fresh processes per
probe after warmup. The initial one-minute load was 39.03. Output digests
matched the first run. Host contention prevents attributing timing changes to
the code. No scanner or hosted work was timed.

| Probe             | Median milliseconds | Range in milliseconds |
| ----------------- | ------------------: | --------------------: |
| python -I -c pass | 23.74               | 13.22–41.52           |
| jobsworth --help  | 884.24              | 405.18–1394.73        |
| policy check      | 429.88              | 353.83–647.39         |
| policy explain    | 466.06              | 316.74–955.82         |
| explain           | 402.98              | 308.12–621.19         |
| discover          | 672.49              | 323.50–1175.25        |

### Direct replay of the measured wheel

The
[renewed assessment](https://github.com/leynos/jobsworth/pull/93#issuecomment-8210808711)
prompted a separate run against the retained second wheel. Reapplying the
leased patch in a clean checkout reproduced the second tree. A second checkout
repeated the ordered integration. All eighteen conflict stage entries matched.
Restoring just the conflicted paths from the recorded intermediate and final
trees reproduced both tree IDs and the entire patch byte for byte. This checks
automatic merges and saved resolutions. It does not independently establish the
correctness of the manual decisions.

Use the second wheel SHA-256 from the table above. In a fresh offline CPython
3.14.7 runtime, supply its absolute wheel path followed by
`--hash=sha256:<digest>` in a one-line requirements file. Install that file and
the hashed runtime export together using
`uv pip install --offline --require-hashes`. The package check passed. The
entry-point test module SHA-256 was
`51fc919352c0121f30722ee7b1b13db1b3f6c83e5171cf8f6947bf55c004451c`.

From the separate test environment above, let `script` be the absolute Path to
the new runtime's installed console script. Supply the following plugin to
`pytest.main` to replace only the build fixture's provisioning.

```python
def retained_script():
    yield script


class RetainedWheel:
    @pytest.hookimpl(tryfirst=True)
    def pytest_fixture_setup(self, fixturedef, request):
        if fixturedef.argname == "installed_jobsworth":
            fixturedef.func = retained_script
```

Select `tests/test_policy_entrypoint.py` with
`-k 'test_installed_ or test_standalone_discovery_domain'`. Selecting by
fixture name alone yielded zero cases and failed the count check. Require
thirteen selected cases, each requesting the fixture. Record each real
subprocess invocation and reject any executable except the installed script or
its sibling interpreter with `-I -c`. Check the script interpreter, test
module, wheel digest and all 45 package module bytes before and after.

| Cases in collection order                                                | Observed exit statuses |
| ------------------------------------------------------------------------ | ---------------------- |
| Help, valid policy, invalid policy                                       | 0, 0, 3                |
| Discovery, extra input, invalid configuration, injected failure          | 0, 2, 3, 4             |
| Explanation, changed report, wrong ID, missing arguments, unknown option | 0, 2, 2, 3, 3          |
| Standalone discovery import                                              | 0                      |

All thirteen passed with fifteen unrelated tests deselected. Eleven calls used
the console script. The discovery failure injection and standalone import used
its interpreter. No wheel was rebuilt. Exact repetition depends on retaining
the wheel and replay materials. Audit remains absent.

## Selection and publication preview

This separate CPython 3.14.7 preview checks that policy selection, package
decisions, retained reports and offline explanation coexist. It excludes
discovery. The selected evaluator and the publisher still have separate entry
points. No consumer ran this wheel as a required gate.

Reconstruct the tree in a private Git index. Start with the clean result of
`git merge-tree --write-tree 292917e 62f5e97` (#100 and #85), tree
`c3bd90a3a242f180329938475314dcd7e786e6be`. Apply binary full-index diffs
restricted to jobsworth and tests, in order.

- Apply 7224d5b to 650f6fa (#102) with `git apply --cached --3way`.
  Weave 0.7.1 combined both changes to package_evaluation.py.
- Apply 8bebe5b to fcdb064 (#70) and 5664cf9 to 034da30 (#83) with
  `git apply --cached`.

The resulting tree was `ad01436368ac5715f28ac075166a62f4c55002d0`. Replaying
the full binary diff from 62f5e97 in another index produced the same tree. The
leased patch SHA-256 was
`2840115631baeb723024d585f23194c81d32e85a529c597a89c9317faf0bfcf8`.

Build the archived tree offline. Install the hashed development export and then
the wheel without dependency resolution. The wheel SHA-256 was
`634d7643e0591d853005240f45a49f0fa838c381bbf8a35f25801bab384ba3a0`. All 49
installed module hashes matched the archive. From source and then from isolated
Python with the archived tests, 693 cases and one snapshot passed in each run.
Selection included the selected policy, package, report, retained record,
outcome, explanation and policy interaction suites. These are targeted tests.
No hosted matrix, release or scanner result follows from this preview.

### Independent checks of the third preview

The installed help listed only explain and policy. Missing audit and discovery
mean this preview fails complete command qualification. The policy selection
tests and the publication tests do not establish publication directly from a
selected decision.

For the exact selection, run the following in Bash from the archive and from
the isolated test directory with the corresponding Python interpreter. In the
installed run use isolated mode, import jobsworth before adding the test
directory to sys.path, and call pytest.main with these same arguments.

```bash
python -m pytest -q tests/test_{selected,package,policy_explain}*.py \
  tests/test_policy_{projection,file_boundary}.py tests/test_{report,retained,outcome}*.py \
  tests/test_{record_publication,explain,explanation_boundaries,policy_documents}.py \
  tests/test_policy_{interactions,interaction_behaviour,evidence_failures,probe_mutations}.py
```

All 49 Python member hashes inside the retained wheel matched the source
archive. Repeating the 693 installed cases with a Python audit hook for process
launch recorded 1,182 Git invocations and no other launches. Installed module
hashes matched before and after the replay. The recorded events cover Python
subprocess, spawn, exec and system calls in the test interpreter.

The automatic merge relocated definitions in package_evaluation.py. Direct
patch hashes therefore differ. Compare parsed top-level statements by name,
using the syntax tree itself as the key for unnamed statements. Reject
duplicate keys. From 7224d5b apply both sets of additions, changes and
deletions from c4fe996 and 650f6fa, rejecting incompatible changes. All 27
resulting statements matched the preview syntax trees without location
attributes. This check is insensitive to ordering. Import and behavioural
checks cover the resulting order separately.

## Fourth preview with inventory and selected policy

This preview puts discovery and retained explanations in the same installed
package. It still fails full command qualification. In particular,
`jobsworth audit --help` exited zero but printed the top-level help byte for
byte. Require command-specific usage and registration before counting a command
as present. No audit was run.

### Reconstruct the measured inputs

Merge #107 at `d6c5125da6dadb70bd53987106ffac289a63446d` into #106 at
`0728fdba3fc429cfe2acb44f86b70290caf8f2df`. GitHub's merge commit
`d166a5d3234f7fd3b6645d1920ae90743d386257` reported the same tree as the local
automatic merge. Export the patch with `git diff --binary --full-index` from
the base to that tree. Applying it with `git apply --cached` to a separate
index loaded from the base reproduced the tree. Unset the alternate index
before starting any Git fixtures.

| Input                               | Digest                                                             |
| ----------------------------------- | ------------------------------------------------------------------ |
| Merge tree                          | `9f6a62524dac7cde74cc817a70a4accc6801c08c`                         |
| Patch SHA-256                       | `60c4c3a4cd72864dc5704c557d1e7e45093bf10f611010d197f30ece62116c41` |
| Wheel SHA-256                       | `2e8a7f9ba97582c562c47c3d613472fa0bdc1e85aa5fdc83a4b595d58f49f3f2` |
| Policy entry-point tests SHA-256    | `bbab4c52d5c838645b98973cecd68674d99d2058ba3db306b54020d3a8a15a44` |
| Discovery entry-point tests SHA-256 | `68035fad2126af6fe3515d8308424b514c8d4a890a78aa6e53aab3d721a43775` |

The wheel came from the earlier #107 integration. The lock digest matches the
first preview. Use the retained wheel by digest and the offline runtime export
as in the second replay. No repeat-build claim follows from module equality.
The CPython 3.14.7 runtime passed the package check with 12 distributions. All
54 Python modules matched the merge, archive and runtime before and after the
command tests.

### Separate library and command results

From the merge tree export only the tests. In the installed test environment,
repeat the third preview selection with the inventory outcome, discovery,
discovery files, discovery properties and discovery failures test modules. The
merge already includes the outcome property tests. It excludes the additional
package matrix from #93. This selection passed 720 tests with one snapshot. The
833 cases reported separately on #107 include the extra matrix and must not be
attributed to this merge.

For the runtime checks, reuse the second preview's provisioning plugin. Select
items requesting `installed_jobsworth` from both entry-point modules using
`item.fixturenames` during collection. All 14 passed. The Python subprocess
audit hook saw twelve installed command invocations and two isolated
interpreter invocations. These include the command failure cases. Separately,
an invalid policy instant, missing policy file and unknown discovery option
each returned three. A valid discovery reported both Cargo files and unverified
coverage. The historical explanation returned the accepted decision. The policy
explanation used local-only mode.

### Fresh process costs

Repeat the first preview timing method and inputs on the same host, with
initial one-minute load 7.85. Check both configuration and extracted ledger in
one policy check. Each group had ten successful runs after warmup, no standard
error and identical output within the group. This comparison cannot isolate the
effect of code changes from host contention.

| Probe             | Median milliseconds | Range in milliseconds |
| ----------------- | ------------------: | --------------------: |
| python -I -c pass | 10.30               | 9.67–10.97            |
| jobsworth --help  | 200.57              | 195.23–222.46         |
| policy check      | 141.49              | 133.42–150.96         |
| policy explain    | 140.94              | 133.56–171.93         |
| explain           | 147.94              | 134.22–221.65         |
| discover          | 134.68              | 130.20–141.12         |
