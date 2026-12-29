"""Implement the AuthorityObjects port against an existing local Git store.

LocalGitAuthority delegates subprocess collection to GitCommands and bounds
immutable object reads with OBJECT_LIMIT. It supplies evidence for the public
authority transaction without fetching remote objects.
"""

import dataclasses
import re
import tempfile
from pathlib import Path

from jobsworth.authority_types import OBJECT_LIMIT, AuthorityError, canonical_path
from jobsworth.git_commands import GitCommands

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


@dataclasses.dataclass(frozen=True, slots=True)
class LocalGitAuthority:
    """Resolve references and read regular blobs from a local Git object store."""

    git_dir: Path

    def resolve(self, ref: str) -> str:
        """Resolve an admitted reference and verify that it names a commit.

                ``source.resolve("refs/heads/main")`` returns a full object ID.


        Returns
        -------
        str

        Raises
        ------
        AuthorityError
            Policy or object evidence violates the required contract.
        """
        _require_name(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,255}", ref)
        is_commit = bool(re.fullmatch(_OBJECT_ID, ref))
        is_qualified = ref == "HEAD" or ref.startswith("refs/")
        if not is_commit and not is_qualified:
            ref = "refs/heads/" + ref
        commit = (
            GitCommands(self.git_dir)
            .run("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
            .strip()
        )
        _require_name(_OBJECT_ID, commit)
        if GitCommands(self.git_dir).run("cat-file", "-t", commit).strip() != "commit":
            raise AuthorityError("commit-required")
        return commit

    def read_blob(self, commit: str, path: str, limit: int) -> bytes:
        """Preflight regular-file identity and byte size before capturing bytes.

                ``source.read_blob(commit, "index.toml", 1048576)`` rejects symlinks,
                gitlinks and oversized objects before reading their content.


        Returns
        -------
        bytes

        Raises
        ------
        AuthorityError
            Policy or object evidence violates the required contract.
        """
        _require_name(_OBJECT_ID, commit)
        if limit < 0 or not canonical_path(path):
            raise AuthorityError("invalid-object-request")
        entry = GitCommands(self.git_dir).run(
            "ls-tree", "--full-tree", "-z", commit, "--", ":(literal)" + path
        )
        match = re.fullmatch(
            r"100(?:644|755) blob ([0-9a-f]{40}|[0-9a-f]{64})\t[^\x00]+\x00", entry
        )
        if match is None:
            raise AuthorityError("regular-blob-required")
        kind, content = self.read_object(match[1], limit)
        if kind != "blob":
            raise AuthorityError("blob-required")
        return content

    def read_object(self, object_id: str, limit: int) -> tuple[str, bytes]:
        """Read raw immutable Git proof bytes, for example a commit or tree.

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
        with tempfile.TemporaryDirectory(prefix="jobsworth-policy-") as temporary:
            destination = Path(temporary) / "object"
            GitCommands(self.git_dir).run(
                "cat-file", kind, object_id, output=destination
            )
            if destination.stat().st_size != int(size_text):
                raise AuthorityError("object-size-mismatch")
            return kind, destination.read_bytes()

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
        kind = GitCommands(self.git_dir).run("cat-file", "-t", object_id).strip()
        if kind not in {"commit", "tree", "blob"}:
            raise AuthorityError("unsupported-object-kind")
        size_text = GitCommands(self.git_dir).run("cat-file", "-s", object_id).strip()
        if not size_text.isdecimal() or int(size_text) > limit:
            raise AuthorityError("object-limit")
        return kind, size_text
