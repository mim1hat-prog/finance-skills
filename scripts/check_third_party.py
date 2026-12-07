"""Verify passive upstream reference snapshots offline; never run their contents."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "third_party/"
PIN = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]{0,63}\Z")
MAX_FILE_BYTES = 2_000_000
MAX_FILES = 1024
PASSIVE_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".rst"}
MANIFEST_FIELDS = {
    "schemaVersion", "id", "repository", "commit", "reviewedOn", "mode",
    "sourceUrl", "license", "files", "limitations", "exclusions",
}
FILE_FIELDS = {"originalPath", "localPath", "sourceUrl", "gitBlobSha", "sha256", "bytes"}


def _plain_path(value: object) -> bool:
    if not isinstance(value, str) or not value or any(ord(c) < 32 for c in value):
        return False
    if any(c in value for c in "\\:<>\"|?*"):
        return False
    parts = value.split("/")
    return all(part not in {"", ".", ".."} and not part.endswith((" ", ".")) for part in parts)


def _pairs(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _inventory(root: Path) -> tuple[dict[str, bytes], list[str]]:
    base = root / "third_party"
    files, errors = {}, []
    if base.is_symlink() or not base.is_dir():
        return files, ["third_party: missing directory or symlink"]
    for directory, dirs, names in os.walk(base, followlinks=False):
        for name in list(dirs):
            path = Path(directory) / name
            if path.is_symlink():
                errors.append(f"{path.relative_to(root).as_posix()}: symlink refused")
                dirs.remove(name)
        for name in sorted(names):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if path.is_symlink() or not path.is_file():
                errors.append(f"{relative}: non-regular file refused")
            elif len(files) >= MAX_FILES or path.stat().st_size > MAX_FILE_BYTES:
                errors.append(f"{relative}: reference inventory limit exceeded")
            else:
                files[relative] = path.read_bytes()
    return files, errors


def _bundle(bundle: str, files: dict[str, bytes], lock_sources: list[dict] | None = None) -> tuple[int, list[str]]:
    prefix = f"{PREFIX}{bundle}/"
    manifest_path = prefix + "provenance.json"
    errors = []
    def fail(message: str) -> None:
        errors.append(f"{bundle}: {message}")
    try:
        manifest = json.loads(files[manifest_path].decode("utf-8"), object_pairs_hook=_pairs)
    except (KeyError, ValueError, UnicodeError):
        return 0, [f"{bundle}: missing or invalid provenance.json"]
    if not isinstance(manifest, dict) or not MANIFEST_FIELDS <= set(manifest) or set(manifest) - MANIFEST_FIELDS - {"adaptations"}:
        return 0, [f"{bundle}: unsupported manifest fields"]
    if type(manifest["schemaVersion"]) is not int or manifest["schemaVersion"] != 1:
        fail("unsupported schemaVersion")
    if not IDENTIFIER.fullmatch(bundle) or manifest["id"] != bundle:
        fail("bundle id does not match directory")
    repository, commit = manifest["repository"], manifest["commit"]
    if not isinstance(repository, str) or not REPOSITORY.fullmatch(repository):
        return 0, errors + [f"{bundle}: invalid repository"]
    if not isinstance(commit, str) or not PIN.fullmatch(commit):
        return 0, errors + [f"{bundle}: invalid immutable commit pin"]
    if lock_sources is not None:
        matches = [source for source in lock_sources if source.get("id") == bundle]
        if len(matches) != 1:
            fail("snapshot must have exactly one matching upstream lock entry")
        else:
            locked = matches[0]
            if locked.get("repository") != repository or locked.get("commit") != commit:
                fail("repository or commit differs from upstream lock")
            if "provenancePath" in locked and locked["provenancePath"] != manifest_path:
                fail("provenance path differs from upstream lock")
    base_url = f"https://github.com/{repository}"
    if manifest["sourceUrl"] != f"{base_url}/tree/{commit}":
        fail("source URL does not match repository and commit")
    if manifest["mode"] != "reference-only":
        fail("snapshot must remain reference-only")
    try:
        if date.fromisoformat(manifest["reviewedOn"]).isoformat() != manifest["reviewedOn"]:
            fail("invalid review date")
    except (TypeError, ValueError):
        fail("invalid review date")
    limitations, exclusions = manifest["limitations"], manifest["exclusions"]
    if not isinstance(limitations, list) or not limitations or not all(isinstance(x, str) and x.strip() for x in limitations):
        fail("limitations must state the snapshot's scope")
    if not isinstance(exclusions, list) or not all(
        isinstance(x, dict) and set(x) == {"path", "reason"}
        and all(isinstance(v, str) and v.strip() for v in x.values()) for x in exclusions
    ):
        fail("invalid exclusion records")
    adaptations = manifest.get("adaptations", {})
    if not isinstance(adaptations, dict) or not all(
        isinstance(key, str) and IDENTIFIER.fullmatch(key)
        and isinstance(notes, list) and notes
        and all(isinstance(note, str) and note.strip() for note in notes)
        for key, notes in adaptations.items()
    ):
        fail("invalid adaptation mapping")
    entries = manifest["files"]
    if not isinstance(entries, list) or not entries:
        return 0, errors + [f"{bundle}: no copied files recorded"]
    if lock_sources is not None and len(matches) == 1 and "copiedFiles" in matches[0]:
        if matches[0]["copiedFiles"] != len(entries):
            fail("copied file count differs from upstream lock")
    expected, original_paths, local_paths = {manifest_path}, set(), set()
    valid_entries = {}
    for index, entry in enumerate(entries):
        label = f"file {index + 1}"
        if not isinstance(entry, dict) or set(entry) != FILE_FIELDS:
            fail(f"{label}: invalid file record")
            continue
        original, local = entry["originalPath"], entry["localPath"]
        if not _plain_path(original) or not _plain_path(local) or local != "source/" + original:
            fail(f"{label}: unsafe path or non-exact source mapping")
            continue
        if original.casefold() in original_paths or local.casefold() in local_paths:
            fail(f"{label}: duplicate or case-colliding source path")
            continue
        original_paths.add(original.casefold())
        local_paths.add(local.casefold())
        expected.add(prefix + local)
        valid_entries[local] = entry
        source_path = PurePosixPath(original)
        if source_path.suffix.lower() not in PASSIVE_SUFFIXES and source_path.name.upper() not in {"LICENSE", "LICENCE", "NOTICE", "COPYING"}:
            fail(f"{local}: only passive reference documents may be copied")
        if entry["sourceUrl"] != f"{base_url}/blob/{commit}/{quote(original, safe='/')}":
            fail(f"{local}: file URL does not match immutable source path")
        if not isinstance(entry["gitBlobSha"], str) or not PIN.fullmatch(entry["gitBlobSha"]):
            fail(f"{local}: invalid Git blob hash")
        if not isinstance(entry["sha256"], str) or not SHA256.fullmatch(entry["sha256"]):
            fail(f"{local}: invalid SHA-256")
        if type(entry["bytes"]) is not int or not 0 <= entry["bytes"] <= MAX_FILE_BYTES:
            fail(f"{local}: invalid byte length")
        raw = files.get(prefix + local)
        if raw is None:
            fail(f"{local}: missing copied source")
            continue
        if (entry["bytes"] != len(raw)
                or entry["sha256"] != hashlib.sha256(raw).hexdigest()
                or entry["gitBlobSha"] != hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()):
            fail(f"{local}: source bytes differ from recorded upstream hashes")
    actual = {name for name in files if name.startswith(prefix)}
    for name in sorted(actual - expected):
        fail(f"{name.removeprefix(prefix)}: unlisted file")
    license_info = manifest["license"]
    if (not isinstance(license_info, dict) or set(license_info) != {"spdx", "path", "observation"}
            or not all(isinstance(v, str) and v.strip() for v in license_info.values())):
        fail("missing or invalid license record")
    else:
        license_path = license_info["path"]
        if license_path not in valid_entries or not PurePosixPath(license_path).name.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
            fail("license path must name a listed copied license")
        elif not files.get(prefix + license_path):
            fail("copied license must not be empty")
    return len(valid_entries), errors


def validate(root: Path, *, sources: dict[str, bytes] | None = None) -> dict:
    """Check the filesystem or the exact collected project bytes used by a gate."""
    lock_raw = None
    if sources is None:
        try:
            files, errors = _inventory(root)
            lock_path = root / "upstream.lock.json"
            if lock_path.is_symlink():
                errors.append("third_party: linked upstream lock refused")
            elif lock_path.exists():
                if not lock_path.is_file() or lock_path.stat().st_size > MAX_FILE_BYTES:
                    errors.append("third_party: unreadable or oversized upstream lock")
                else:
                    lock_raw = lock_path.read_bytes()
        except OSError:
            files, errors = {}, ["third_party: unreadable reference inventory"]
    else:
        files = {name: raw for name, raw in sources.items() if name.startswith(PREFIX)}
        lock_raw = sources.get("upstream.lock.json")
        errors = []
    lock_sources = None
    if lock_raw is not None:
        try:
            if not isinstance(lock_raw, bytes) or len(lock_raw) > MAX_FILE_BYTES:
                raise ValueError("invalid upstream lock")
            lock = json.loads(lock_raw.decode("utf-8"), object_pairs_hook=_pairs)
            if (not isinstance(lock, dict) or type(lock.get("schemaVersion")) is not int
                    or lock["schemaVersion"] != 1 or not isinstance(lock.get("sources"), list)
                    or not all(isinstance(source, dict) for source in lock["sources"])):
                raise ValueError("invalid upstream lock")
            lock_sources = lock["sources"]
            for source in lock_sources:
                if "provenancePath" in source:
                    path = source["provenancePath"]
                    if not _plain_path(path) or path not in files:
                        errors.append("third_party: upstream lock names a missing snapshot manifest")
        except (ValueError, UnicodeError):
            errors.append("third_party: invalid upstream lock")
    if len(files) > MAX_FILES:
        errors.append("third_party: reference inventory limit exceeded")
    bundles, seen = set(), set()
    for name, raw in files.items():
        if not _plain_path(name) or name.casefold() in seen:
            errors.append("third_party: unsafe or case-colliding inventory path")
        seen.add(name.casefold())
        if not isinstance(raw, bytes) or len(raw) > MAX_FILE_BYTES:
            errors.append("third_party: unreadable or oversized reference file")
        relative = name.removeprefix(PREFIX)
        if "/" in relative:
            bundles.add(relative.split("/", 1)[0])
        elif relative != "README.md":
            errors.append(f"{name}: unexpected file outside a source bundle")
    if not bundles:
        errors.append("third_party: no source bundles found")
    copied = 0
    if not errors:
        for bundle in sorted(bundles):
            count, findings = _bundle(bundle, files, lock_sources)
            copied += count
            errors.extend(findings)
    return {
        "ok": not errors, "bundles": len(bundles), "copiedFiles": copied,
        "errors": sorted(errors),
        "limit": "Recorded source-byte integrity and passive inventory only; no licensing opinion, native import, execution or visual-quality claim.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    result = validate(parser.parse_args(argv).root)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
