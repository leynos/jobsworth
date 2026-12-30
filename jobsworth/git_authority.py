"""Implement the AuthorityObjects port against an existing local Git store.

LocalGitAuthority delegates subprocess collection to GitCommands and bounds
immutable object reads with OBJECT_LIMIT. It supplies evidence for the public
authority transaction without fetching remote objects.
"""

import dataclasses
import re
import typing as typ

from jobsworth.authority_types import OBJECT_LIMIT, AuthorityError, canonical_path
from jobsworth.git_commands import GitCommands

if typ.TYPE_CHECKING:
    from pathlib import Path

_OBJECT_ID = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"


def _require_name(pattern: str, value: str) -> None:
    """Validate a Git name against a caller-owned admission pattern.

    Raises
    ------
    AuthorityError
        The name cannot be safely passed to Git plumbing.
    """
    if re.fullmatch(pattern, value) is None:
        raise AuthorityError("invalid-git-name")


class GitRunner(typ.Protocol):
    """Supply metadata and isolated capture for the selected local store."""

    def run(self, *arguments: str) -> str:
        """Read metadata, for example a commit identifier.

        Parameters
        ----------
        *arguments : str
            Trusted plumbing command and its individual arguments.

        Returns
        -------
        str
            Bounded metadata text, for example a commit identifier.

        Raises
        ------
        AuthorityError
            The command failed or returned invalid or excessive metadata.
        """
        ...

    def capture(self, kind: str, object_id: str, size: int) -> bytes:
        """Capture preflighted bytes, for example a ledger blob.

        Parameters
        ----------
        kind : str
            Git type verified before capture, for example blob.
        object_id : str
            Full identifier of the selected Git object.
        size : int
            Exact preflighted size in bytes.

        Returns
        -------
        bytes
            Unchanged bytes of the requested object.

        Raises
        ------
        AuthorityError
            Capture failed or the size disagrees with immutable metadata.
        """
        ...


def _reference(ref: str) -> str:
    """Normalize a reference, for example main to refs/heads/main.

    Returns
    -------
    str
        An explicit name suitable for commit resolution.
    """
    _require_name(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,255}", ref)
    explicit = ref == "HEAD" or ref.startswith("refs/")
    if explicit or re.fullmatch(_OBJECT_ID, ref):
        return ref
    return "refs/heads/" + ref


def _regular_blob(entry: str) -> str:
    """Parse exactly one NUL-terminated regular tree entry.

    Returns
    -------
    str
        The immutable blob ID.

    Raises
    ------
    AuthorityError
        A symlink, for example, is not a regular blob.
    """
    match = re.fullmatch(
        r"100(?:644|755) blob ([0-9a-f]{40}|[0-9a-f]{64})\t[^\x00]+\x00", entry
    )
    if match is None:
        raise AuthorityError("regular-blob-required")
    return match[1]


@dataclasses.dataclass(frozen=True, slots=True)
class LocalGitAuthority:
    """Resolve references and read regular blobs from a local Git object store."""

    git_dir: Path
    runner: dataclasses.InitVar[GitRunner | None] = None
    _commands: GitRunner = dataclasses.field(init=False, repr=False, compare=False)

    def __post_init__(self, runner: GitRunner | None) -> None:
        """Bind one trusted runner, e.g. the local Cuprum adapter."""
        object.__setattr__(
            self,
            "_commands",
            runner if runner is not None else GitCommands(self.git_dir),
        )

    def resolve(self, ref: str) -> str:
        """Resolve a verified commit via ``source.resolve('refs/heads/main')``.

        Parameters
        ----------
        ref : str
            Branch name, explicit ref, HEAD or full commit identifier.

        Returns
        -------
        str
            Full identifier of the immutable commit.

        Raises
        ------
        AuthorityError
            The ref is invalid, unavailable or does not resolve to a commit.
        """
        commit = self._commands.run(
            "rev-parse", "--verify", "--end-of-options", _reference(ref) + "^{commit}"
        ).strip()
        _require_name(_OBJECT_ID, commit)
        if self._commands.run("cat-file", "-t", commit).strip() != "commit":
            raise AuthorityError("commit-required")
        return commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Preflight regular-file identity and byte size before capturing bytes.

        ``source.read_blob(commit, "index.toml", 1024)`` rejects symlinks/gitlinks.

        Parameters
        ----------
        commit : str
            Full commit identifier fixed by the initial resolution.
        path : str
            Canonical repository-relative regular file name.
        limit : int
            Maximum byte count, inclusive. Zero permits only empty content.

        Returns
        -------
        bytes
            Original bytes without newline conversion.

        Raises
        ------
        AuthorityError
            The request is invalid or the bounded regular blob is unavailable.
        """
        _require_name(_OBJECT_ID, commit)
        if limit < 0 or not canonical_path(path):
            raise AuthorityError("invalid-object-request")
        entry = self._commands.run(
            "ls-tree", "--full-tree", "-z", commit, "--", ":(literal)" + path
        )
        blob = _regular_blob(entry)
        kind, content = self.read_object(blob, limit)
        if kind != "blob":
            raise AuthorityError("blob-required")
        return content

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Read raw immutable Git proof bytes, for example a commit or tree.

        Parameters
        ----------
        object_id : str
            Full identifier of the selected Git object.
        limit : int
            Maximum byte count, inclusive. Zero permits only empty content.

        Returns
        -------
        tuple[str, bytes]
            Verified object kind and unchanged bytes within the supplied bound.

        Raises
        ------
        AuthorityError
            The object ID, type, byte limit or retrieval is invalid.
        """
        _require_name(_OBJECT_ID, object_id)
        if type(limit) is not int or not 0 <= limit <= OBJECT_LIMIT:
            raise AuthorityError("invalid-object-limit")
        kind, size_text = self._object_metadata(object_id, limit)
        return kind, self._commands.capture(kind, object_id, int(size_text))

    def _object_metadata(self, object_id: str, limit: int) -> tuple[str, str]:
        """Admit an object's kind and bounded declared size before capture.

        Returns
        -------
        tuple[str, str]
            Object kind and its verified decimal size representation.

        Raises
        ------
        AuthorityError
            The object kind or size is unsupported.
        """
        kind = self._commands.run("cat-file", "-t", object_id).strip()
        if kind not in {"commit", "tree", "blob"}:
            raise AuthorityError("unsupported-object-kind")
        size_text = self._commands.run("cat-file", "-s", object_id).strip()
        if not size_text.isdecimal() or int(size_text) > limit:
            raise AuthorityError("object-limit")
        return kind, size_text
