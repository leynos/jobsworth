"""Exercise the installed policy command.

Supply real files and verified proofs. Check the dispatcher status and both
output streams for local and pinned reviews.
"""

import json
import typing as typ

import pytest
from pytest_bdd import given, scenarios, then, when
from test_authority_modes import Source
from test_policy_file_boundary import run_installed_policy

from jobsworth import policy_explain_command, policy_loader
from jobsworth.cache_files import ProofCache

if typ.TYPE_CHECKING:
    import collections.abc as cabc
    from pathlib import Path

    from syrupy.assertion import SnapshotAssertion

type Invoke = cabc.Callable[..., tuple[int, str, str]]

scenarios("features/policy_explain.feature")

_CONFIG = """schema_version = 1
repository = "github.com/example/product"
local_exceptions = "policy/local.toml"
[authority]
mode = "local-only"
[[targets]]
id = "rust-root"
path = "."
inputs = ["Cargo.toml", "Cargo.lock"]
profile = "cargo-locked-v1"
required_capabilities = ["dependency-vulnerabilities"]
"""
_AUTHORITY = "github.com/example/policy"
_INCOMPLETE = (2, "", "incomplete_evidence\n")
_INVALID = (3, "", "invalid_request\n")
_EXPIRY = "2026-01-02T00:00:00Z"
_BEFORE = "2026-01-01T23:59:59.999999Z"


@pytest.fixture
def config(tmp_path: Path) -> Path:
    """Create one configured local ledger based on the central test witness.

    Returns
    -------
    Path
        Configured policy location.
    """
    file = tmp_path / "jobsworth.toml"
    file.write_text(_CONFIG)
    source = Source()
    payload = source.read_blob(source.proof.commit, "ledger.toml", 1048576).decode()
    local = (
        payload
        .replace("central", "local")
        .replace("global", "local")
        .replace("draft", "active")
    )
    local = local.replace(
        'kind = "local"',
        'kind = "local"\ntarget_paths = ["."]\nprofiles = ["cargo-locked-v1"]',
    )
    (tmp_path / "policy").mkdir()
    (tmp_path / "policy/local.toml").write_text(local)
    return file


@pytest.fixture
def invoke(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], config: Path
) -> Invoke:
    """Capture status and both streams through the installed entry point.

    Returns
    -------
    Invoke
        CLI runner.
    """

    def run(*extra: str, at: str = _BEFORE) -> tuple[int, str, str]:
        """Run the exact configuration at a chosen instant.

        Returns
        -------
        tuple[int, str, str]
            Status and both streams.
        """
        status = run_installed_policy(monkeypatch, config, at, extra)
        streams = capsys.readouterr()
        return status, streams.out, streams.err

    return run


@given("an eligible local grant")
def eligible(invoke: Invoke) -> str:
    """Show positive eligibility immediately before expiry.

    Returns
    -------
    str
        Private review JSON for the active grant.
    """
    status, out, err = invoke()
    assert (status, err) == (0, ""), "A valid explanation must succeed"
    assert json.loads(out)["grants"][0]["eligible"], "Active before expiry"
    return out


@when("policy explain runs at its expiry", target_fixture="expired")
@when("I review both grants at the first expiry", target_fixture="mixed")
def at_expiry(invoke: Invoke) -> tuple[int, str, str]:
    """Evaluate the same policy at the exclusive bound.

    Returns
    -------
    tuple[int, str, str]
        Captured explanation.
    """
    return invoke(at=_EXPIRY)


@then("the command succeeds and the grant is ineligible")
def check_expiry(expired: tuple[int, str, str]) -> None:
    """Distinguish a successful explanation from an eligible record."""
    status, out, err = expired
    assert (status, err) == (0, ""), "Expired policy should remain reviewable"
    grant = json.loads(out)["grants"][0]
    assert grant["timing_reasons"] == ["expired"], "Expiry is exclusive"
    assert not grant["eligible"], "Expired grants must be disabled"


def _pin(config: Path) -> Path:
    """Supply a real verified cache and name the exact central commit.

    Returns
    -------
    Path
        Private cache root.
    """
    source = Source()
    cache = config.parent / "cache"
    ProofCache(cache).store(_AUTHORITY, "index.toml", source.proof)
    authority = f'''mode = "pinned"
repository = "{_AUTHORITY}"
ref = "{source.proof.commit}"
path = "index.toml"'''
    config.write_text(_CONFIG.replace('mode = "local-only"', authority))
    return cache


def test_pinned_explanation(config: Path, invoke: Invoke) -> None:
    """Keep both layers, unmatched withdrawals and independent denials."""
    cache = _pin(config)
    ledger = config.parent / "policy/local.toml"
    ledger.write_text(
        'withdrawals = ["central:DRAFT","central:MISSING"]\n' + ledger.read_text()
    )
    first = invoke("--cache", str(cache))
    assert first == invoke("--cache", str(cache)), "Replay must preserve bytes"
    status, out, err = first
    assert (status, err) == (0, ""), "A pinned explanation must succeed"
    result = json.loads(out)
    authority = result["authority"]
    assert authority["mode"] == "pinned", "Report the selected mode"
    assert authority["commit"] == Source().proof.commit, "Report the immutable pin"
    assert authority["revocation_unchecked"], "Flag delayed revocation"
    assert result["guardrails"]["max_exception_days"] == 7, "Show exact snapshot limits"
    unmatched = result["unmatched_withdrawals"]
    assert unmatched == ["central:MISSING"], "Keep unmatched withdrawals"
    _assert_denials(result["grants"])
    assert "ci.yml" not in out, "Omit the matched file path"
    assert "CKV_GHA_2" not in out, "Selectors stay private"


def _assert_denials(grants: list[dict[str, object]]) -> None:
    """Keep local denial independent from withdrawal and lifecycle reasons."""
    central, local = grants
    reasons = central["composition_reasons"]
    assert reasons == ["withdrawn"], "Withdrawal must be explained"
    assert central["timing_reasons"] == ["draft"], "Withdrawal cannot hide state"
    denial = local["composition_reasons"]
    assert denial == ["local_disabled"], "Respect local guardrails"
    assert not local["eligible"], "The authority disabled local grants"


@pytest.mark.parametrize("damage", ["proof", "commit", "authority", "index"])
def test_failed_proof(config: Path, invoke: Invoke, damage: str) -> None:
    """Never use another generation or local-only fallback on a failed pin."""
    cache = _pin(config)
    if damage == "proof":
        next(cache.iterdir()).write_bytes(b"SECRET")
    else:
        old, new = {
            "commit": (Source().proof.commit, "0" * 40),
            "authority": (_AUTHORITY, "github.com/example/other"),
            "index": ("index.toml", "another.toml"),
        }[damage]
        config.write_text(config.read_text().replace(old, new))
    assert invoke("--cache", str(cache)) == _INCOMPLETE, "Require exact proof"


@pytest.mark.parametrize(
    "at",
    [
        "2026-01-02",
        "2026-02-31T12:00:00Z",
        "2026-01-01T10:00:00+01:00",
        "2026-01-01T10:00:00.1234567Z",
    ],
)
def test_bad_time(invoke: Invoke, at: str) -> None:
    """Require the documented UTC grammar and preserve microseconds."""
    assert invoke(at=at) == _INVALID, "Reject ambiguous or lossy time"


def _assert_invalid_policy(invoke: Invoke) -> None:
    """Reject inconsistent policy or missing mode arguments without disclosure."""
    assert invoke() == _INVALID, "Return the exact invalid request diagnostic"


def test_invalid_arguments(config: Path, invoke: Invoke) -> None:
    """Do not reveal unknown options or infer mode from cache presence."""
    assert invoke("--SECRET") == _INVALID, "Sanitize parser errors"
    assert invoke("--cache", "SECRET") == _INVALID, "Local-only must reject caches"
    _pin(config)
    _assert_invalid_policy(invoke)


@pytest.mark.parametrize("damage", ["missing", "link", "parent", "large", "directory"])
def test_unsafe_ledger(config: Path, invoke: Invoke, damage: str) -> None:
    """Only bounded regular files reached without links are admissible."""
    ledger = config.parent / "policy/local.toml"
    moved = ledger.rename(config.parent / "SECRET")
    match damage:
        case "link":
            ledger.symlink_to(moved)
        case "parent":
            target = ledger.parent.rename(config.parent / "external")
            moved.rename(target / ledger.name)
            ledger.parent.symlink_to(target)
        case "large":
            ledger.write_bytes(b" " * (1024 * 1024 + 1))
        case "directory":
            ledger.mkdir()
    assert invoke() == _INCOMPLETE, "No partial or indirect policy reads"


@pytest.mark.parametrize(
    "mutation",
    [
        "profile",
        "root",
        "duplicate",
        "config",
        "ledger",
        "invalid",
        "central",
    ],
)
def test_invalid_configuration(config: Path, invoke: Invoke, mutation: str) -> None:
    """Reject ambiguous targets, incorrect document roles and malformed TOML."""
    ledger = config.parent / "policy/local.toml"
    match mutation:
        case "profile":
            config.write_text(_CONFIG.replace("cargo-locked-v1", "other-v1"))
        case "root":
            config.write_text(_CONFIG.replace('path = "."', 'path = "other"'))
        case "duplicate":
            config.write_text(
                _CONFIG
                + "[[targets]]"
                + _CONFIG.split("[[targets]]")[1].replace("rust-root", "other")
            )
        case "config":
            config.write_bytes(ledger.read_bytes())
        case "ledger":
            ledger.write_text(_CONFIG)
        case "invalid":
            ledger.write_text("SECRET")
        case "central":
            source = Source()
            ledger.write_bytes(
                source.read_blob(source.proof.commit, "ledger.toml", 1048576)
            )
    _assert_invalid_policy(invoke)


def test_read_boundary(config: Path, invoke: Invoke) -> None:
    """Read the exact local ledger once and reject live before cache access."""
    reads: list[str] = []

    def trace(parent: Path, relative: str) -> str:
        """Observe actual reads without replacing the filesystem.

        Returns
        -------
        str
            Decoded policy document.
        """
        reads.append(relative)
        return policy_explain_command.read_policy_file(parent, relative)

    def forbidden(_path: Path) -> ProofCache:
        """Fail on any attempt to instantiate a cache."""
        pytest.fail("Offline and live requests must not consult the cache")

    reader = policy_loader.PolicyReader(trace, forbidden)
    load = reader.configured_policy
    load(config, ".", "cargo-locked-v1", None)
    assert reads == [config.name, "policy/local.toml"], "Read policy once"
    reads.clear()
    cache = _pin(config)
    config.write_text(config.read_text().replace("pinned", "live"))
    with pytest.raises(policy_loader.LiveAuthorityError):
        load(config, ".", "cargo-locked-v1", str(cache))
    assert reads == [config.name], "Live rejection must precede local policy access"
    assert invoke("--cache", str(cache)) == _INCOMPLETE, "No live fallback"


def test_metadata(invoke: Invoke, snapshot: SnapshotAssertion) -> None:
    """The review surface includes accountable metadata and no matched subject."""
    result = json.loads(eligible(invoke))
    assert result["evaluated_at"] == _BEFORE, "Preserve exact microseconds"
    assert result["authority"]["commit"] is None, "Local policy cannot assert a pin"
    grant = result["grants"][0]
    assert grant["issue"] == "https://example.invalid/1", "Retain the tracking issue"
    assert {**grant, "issue": "<tracking issue>"} == snapshot, "Review private fields"


@pytest.mark.parametrize(
    "failure",
    [
        (KeyboardInterrupt(), 130),
        (RuntimeError("SECRET"), 4),
        (ValueError("SECRET"), 4),
        (OSError("SECRET"), 4),
    ],
)
@pytest.mark.parametrize("stage", ["decode_document", "describe_policy"])
def test_interrupted_or_failed(
    stage: str,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    failure: tuple[BaseException, int],
) -> None:
    """Protect operator text even on interruption or unexpected failure."""
    error, status = failure

    def fail(*_args: object) -> None:
        """Inject one outer failure."""
        raise error

    module = policy_loader if stage == "decode_document" else policy_explain_command
    monkeypatch.setattr(module, stage, fail)
    code, out, err = invoke()
    assert code == status, "The outer CLI must preserve failure priority"
    assert not out, "Failures cannot include a partial explanation"
    assert err == ("internal_error\n" if status == 4 else ""), "Sanitize stderr"
    assert "SECRET" not in out + err, "Raw exceptions must never be displayed"


@given("a second grant expires tomorrow")
def later_grant(config: "Path") -> None:
    """Reuse the local witness with a distinct ID and later expiry."""
    ledger = config.parent / "policy/local.toml"
    original = ledger.read_text()
    second = original[original.index("[[exceptions]]") :].replace("DRAFT", "LATER")
    ledger.write_text(original + second.replace(_EXPIRY, "2026-01-03T00:00:00Z"))


@then("only the later grant is eligible")
def check_mixed(mixed: tuple[int, str, str]) -> None:
    """Keep independent reasons for adjacent grants at one instant."""
    check_expiry(mixed)
    _, later = json.loads(mixed[1])["grants"]
    assert later["eligible"], "The later grant remains active"
    assert later["timing_reasons"] == [], "Expiry must not leak between grants"


def test_duplicate_grant(config: Path, invoke: Invoke) -> None:
    """A repeated later ID invalidates the entire explanation."""
    later_grant(config)
    later_grant(config)
    _assert_invalid_policy(invoke)


@pytest.mark.parametrize("relative", ["jobsworth.toml", "policy/local.toml"])
def test_invalid_utf8(config: Path, invoke: Invoke, relative: str) -> None:
    """Invalid byte sequences are invalid documents at either boundary."""
    (config.parent / relative).write_bytes(b"SECRET\xff")
    _assert_invalid_policy(invoke)
