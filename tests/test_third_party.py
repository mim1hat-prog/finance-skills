import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_third_party as references


def snapshot():
    prefix = "third_party/example/"
    repository, commit = "example/source", "a" * 40
    originals = {"LICENSE": b"Fixture license notice\n", "references/layout.md": b"# Layout\nUse consistent boundaries.\n"}
    files, records = {}, []
    for path, data in originals.items():
        local = "source/" + path
        files[prefix + local] = data
        records.append({
            "originalPath": path, "localPath": local,
            "sourceUrl": f"https://github.com/{repository}/blob/{commit}/{path}",
            "gitBlobSha": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(),
            "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
        })
    manifest = {
        "schemaVersion": 1, "id": "example", "repository": repository,
        "commit": commit, "reviewedOn": "2026-12-07", "mode": "reference-only",
        "sourceUrl": f"https://github.com/{repository}/tree/{commit}",
        "license": {"spdx": "MIT", "path": "source/LICENSE", "observation": "Synthetic fixture."},
        "files": records, "limitations": ["Synthetic integrity fixture, not source-rights evidence."],
        "exclusions": [{"path": "scripts/", "reason": "No executable source copied."}],
        "adaptations": {"spreadsheet-design": ["Align table boundaries."]},
    }
    return files, manifest


def collect(files, manifest):
    result = dict(files)
    result["third_party/example/provenance.json"] = json.dumps(manifest).encode()
    return result


class PassiveSourceTests(unittest.TestCase):
    def test_exact_bytes_pass_and_result_is_deterministic(self):
        files, manifest = snapshot()
        sources = collect(files, manifest)
        result = references.validate(ROOT, sources=sources)
        self.assertTrue(result["ok"], result)
        self.assertEqual((result["bundles"], result["copiedFiles"]), (1, 2))
        self.assertEqual(result, references.validate(ROOT, sources=dict(reversed(list(sources.items())))))
        self.assertEqual(sources, collect(files, manifest))

    def test_source_tampering_is_detected_even_with_updated_sha256(self):
        files, manifest = snapshot()
        path = "third_party/example/source/references/layout.md"
        files[path] += b"Unreviewed change\n"
        for update in (False, True):
            with self.subTest(updated_sha256=update):
                if update:
                    manifest["files"][1]["sha256"] = hashlib.sha256(files[path]).hexdigest()
                    manifest["files"][1]["bytes"] = len(files[path])
                result = references.validate(ROOT, sources=collect(files, manifest))
                self.assertFalse(result["ok"])
                self.assertIn("source bytes differ", " ".join(result["errors"]))

    def test_missing_unlisted_and_case_colliding_files_fail(self):
        files, manifest = snapshot()
        for kind in ("missing", "unlisted", "case-collision"):
            with self.subTest(kind=kind):
                altered = dict(files)
                if kind == "missing":
                    del altered["third_party/example/source/references/layout.md"]
                elif kind == "unlisted":
                    altered["third_party/example/source/extra.md"] = b"Unlisted\n"
                else:
                    altered["third_party/example/source/license"] = b"Conflicting case\n"
                self.assertFalse(references.validate(ROOT, sources=collect(altered, manifest))["ok"])

    def test_urls_are_bound_to_repository_commit_and_path(self):
        files, manifest = snapshot()
        mutations = [
            ("sourceUrl", "https://github.com/example/source/tree/main"),
            ("repository", "example/other"), ("commit", "main"),
        ]
        for key, value in mutations:
            with self.subTest(key=key):
                changed = copy.deepcopy(manifest)
                changed[key] = value
                self.assertFalse(references.validate(ROOT, sources=collect(files, changed))["ok"])
        for url in (
            "https://github.com/example/source/blob/main/LICENSE",
            "https://github.com.attacker.invalid/example/source/blob/" + "a" * 40 + "/LICENSE",
            manifest["files"][1]["sourceUrl"],
        ):
            changed = copy.deepcopy(manifest)
            changed["files"][0]["sourceUrl"] = url
            self.assertFalse(references.validate(ROOT, sources=collect(files, changed))["ok"])

    def test_snapshot_pin_and_scope_must_match_available_upstream_lock(self):
        files, manifest = snapshot()
        locked = {"id": "example", "repository": manifest["repository"], "commit": manifest["commit"],
                  "provenancePath": "third_party/example/provenance.json", "copiedFiles": 2}
        sources = collect(files, manifest)
        sources["upstream.lock.json"] = json.dumps({"schemaVersion": 1, "sources": [locked]}).encode()
        self.assertTrue(references.validate(ROOT, sources=sources)["ok"])
        for field, value in (("commit", "b" * 40), ("repository", "example/different"),
                             ("provenancePath", "third_party/other/provenance.json"), ("copiedFiles", 1)):
            changed = dict(locked, **{field: value})
            sources["upstream.lock.json"] = json.dumps({"schemaVersion": 1, "sources": [changed]}).encode()
            result = references.validate(ROOT, sources=sources)
            self.assertFalse(result["ok"], field)
            self.assertIn("upstream lock", " ".join(result["errors"]))
        for entries in ([], [locked, locked]):
            sources["upstream.lock.json"] = json.dumps({"schemaVersion": 1, "sources": entries}).encode()
            self.assertFalse(references.validate(ROOT, sources=sources)["ok"])
        extra = dict(locked, id="absent", provenancePath="third_party/absent/provenance.json")
        sources["upstream.lock.json"] = json.dumps({"schemaVersion": 1, "sources": [locked, extra]}).encode()
        result = references.validate(ROOT, sources=sources)
        self.assertFalse(result["ok"])
        self.assertIn("missing snapshot manifest", " ".join(result["errors"]))

    def test_license_is_required_copied_and_listed(self):
        files, manifest = snapshot()
        for value in (None, {}, {"spdx": "MIT", "path": "source/references/layout.md", "observation": "Fixture"},
                      {"spdx": "MIT", "path": "source/MISSING_LICENSE", "observation": "Fixture"}):
            with self.subTest(value=value):
                changed = copy.deepcopy(manifest)
                changed["license"] = value
                self.assertFalse(references.validate(ROOT, sources=collect(files, changed))["ok"])

    def test_path_traversal_executable_copy_and_duplicate_entries_fail(self):
        files, manifest = snapshot()
        for original, local in (("../escape.md", "source/../escape.md"),
                                ("references/layout.md", "/tmp/layout.md"),
                                ("references/layout.md", "source/../layout.md"),
                                ("tool.py", "source/tool.py")):
            with self.subTest(original=original, local=local):
                changed = copy.deepcopy(manifest)
                changed["files"][1].update(originalPath=original, localPath=local)
                self.assertFalse(references.validate(ROOT, sources=collect(files, changed))["ok"])
        changed = copy.deepcopy(manifest)
        changed["files"].append(changed["files"][0])
        self.assertFalse(references.validate(ROOT, sources=collect(files, changed))["ok"])

    def test_invalid_manifest_and_empty_inventory_do_not_pass(self):
        files, manifest = snapshot()
        for raw in (b"{}", b"not json", b"[]", b'{"schemaVersion":1,"schemaVersion":2}'):
            changed = dict(files)
            changed["third_party/example/provenance.json"] = raw
            self.assertFalse(references.validate(ROOT, sources=changed)["ok"])
        self.assertFalse(references.validate(ROOT, sources={})["ok"])
        for key, value in (("mode", "active"), ("reviewedOn", "2026-02-30"), ("limitations", []),
                           ("schemaVersion", True), ("adaptations", {"spreadsheet-design": "wrong type"})):
            changed = copy.deepcopy(manifest)
            changed[key] = value
            self.assertFalse(references.validate(ROOT, sources=collect(files, changed))["ok"])

    def test_filesystem_and_cli_are_read_only_and_reject_symlinks(self):
        files, manifest = snapshot()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path, raw in collect(files, manifest).items():
                file = root / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(raw)
            before = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(references.main(["--root", str(root)]), 0)
            self.assertTrue(json.loads(output.getvalue())["ok"])
            after = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)
            link = root / "third_party/example/source/linked.md"
            try:
                link.symlink_to(root / "third_party/example/source/LICENSE")
            except (OSError, NotImplementedError):
                return  # Symlink creation is not available on every Windows host.
            result = references.validate(root)
            self.assertFalse(result["ok"])
            self.assertIn("non-regular file refused", " ".join(result["errors"]))

    def test_project_gate_catches_unlisted_files_filtered_from_full_release(self):
        import project_gates
        import release
        files, manifest = snapshot()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path, raw in collect(files, manifest).items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            for name in release.REQUIRED:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"Synthetic source inventory fixture\n")
            for hidden_path in ("source/unlisted.py", "source/.unlisted.md", "source/private/notes.md"):
                with self.subTest(path=hidden_path):
                    extra = root / "third_party/example" / hidden_path
                    extra.parent.mkdir(parents=True, exist_ok=True)
                    extra.write_bytes(b"Unlisted synthetic source\n")
                    collected = release.collect_project(root)
                    self.assertNotIn(extra.relative_to(root).as_posix(), collected)
                    self.assertTrue(references.validate(root, sources=collected)["ok"])
                    with mock.patch.object(release, "verify_build"), self.assertRaisesRegex(
                            ValueError, "Third-party physical source gate failed.*unlisted file"):
                        project_gates.validate(root, sources=collected, include_history=False)
                    extra.unlink()

    def test_repository_snapshots_match_upstream_receipts(self):
        result = references.validate(ROOT)
        self.assertTrue(result["ok"], result)
        self.assertGreaterEqual(result["bundles"], 2)


if __name__ == "__main__":
    unittest.main()
