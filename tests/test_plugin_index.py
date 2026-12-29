"""Offline: python3 -IB tests/test_plugin_index.py (OpenSSL 3+, no release key)."""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("plugin_index", ROOT / "scripts/plugin-index.py")
idx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(idx)


def manifest(version="2.10.0", pid="count-demo"):
    return {
        "schema": 2,
        "id": pid,
        "name": "Counter",
        "version": version,
        "summary": {"zh": "统计设备数量。", "en": "Count devices."},
        "adapter": "panel",
        "license": "official",
        "runtime": "rutis",
        "target": "client",
        "execution": "host",
        "management": ["local"],
        "capabilities": ["panel.read"],
        "platforms": ["linux-x64", "linux-arm64", "macos-arm64", "windows-x64"],
        "settings": {"schema": 2, "control": "panel"},
        "ui": {
            "schema": 2,
            "icon": "puzzle",
            "surfaces": {"settings": "panel"},
            "panel": {
                "api": 1,
                "blocks": [{"kind": "metric", "source": "count", "label": ["数量", "Count"]}],
            },
        },
    }


def digest(data):
    return sha256(data).hexdigest()


class PluginIndex(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(
            patch.multiple(
                idx, INDEX=self.root / "index", KEY=self.root / "public.pem", CATALOG=self.root / "catalog"
            )
        )
        self.key = subprocess.check_output(["openssl", "genpkey", "-algorithm", "Ed25519"])
        subprocess.run(["openssl", "pkey", "-pubout", "-out", idx.KEY], input=self.key, check=True)
        self.seed = self.signed([])
        idx.INDEX.write_bytes(self.seed)
        self.other = manifest(pid="other")
        idx.CATALOG.write_bytes(idx.compact({"schema": 2, "plugins": [manifest("2.9.0"), self.other]}))
        self.payload, self.signature = self.root / "payload", self.root / "signature"
        self.packages = self.root / "packages"
        self.api = self.enterContext(patch.object(idx, "api"))
        self.gh = self.enterContext(patch.object(idx, "release_cmd"))
        self.download = self.enterContext(patch.object(idx, "download"))
        self.install_release(manifest())

    def sign(self, payload):
        path = self.root / "message"
        path.write_bytes(payload)
        return subprocess.check_output(
            ["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", "/dev/stdin", "-in", path], input=self.key
        )

    def signed(self, releases):
        payload = idx.compact({"schema": 1, "releases": releases})
        return idx.envelope(payload, self.sign(payload))

    def install_release(self, m):
        self.m = m
        self.tag = f"plugin-{m['id']}-v{m['version']}"
        self.bins = {p: self.tag + "-" + p + (".exe" if p == "windows-x64" else "") for p in m["platforms"]}
        self.data = {name: f"binary for {p}".encode() for p, name in self.bins.items()}
        self.data["SHA256SUMS"] = b"".join(
            f"{digest(data)}  {name}\n".encode() for name, data in self.data.items()
        )
        self.data.update(
            {
                "plugin.json": json.dumps(m, ensure_ascii=False, indent=2).encode(),
                "NOTICES.txt": b"Notices",
                "settings.json": idx.compact(m["settings"]),
            }
        )
        self.expected_sha = digest(self.data["plugin.json"])
        self.release = {
            "tag_name": self.tag,
            "draft": False,
            "prerelease": False,
            "published_at": "2026-12-29T00:00:00Z",
            "assets": [
                {
                    "id": i,
                    "name": name,
                    "size": len(data),
                    "state": "uploaded",
                    "digest": "sha256:" + digest(data),
                }
                for i, (name, data) in enumerate(self.data.items(), 12345678901)
            ],
        }
        self.api.return_value = self.release
        self.download.side_effect = lambda asset, limit: self.data[
            next(a["name"] for a in self.release["assets"] if a["id"] == asset["id"])
        ]
        self.receipt = self.fingerprint()

    def fingerprint(self):
        return idx.fingerprint(idx.files_of(self.release, self.tag))

    def readback(self):
        return idx.readback(self.tag, self.expected_sha, self.receipt)

    def append(self):
        idx.prepare(self.tag, self.expected_sha, self.receipt, self.payload)
        self.signature.write_bytes(self.sign(self.payload.read_bytes()))
        idx.finish(self.tag, self.payload, self.signature)
        self.payload.unlink()

    def build(self):
        for name, data in self.data.items():
            if name == "SHA256SUMS":
                continue
            folder = next((p for p, n in self.bins.items() if name == n), "metadata")
            path = self.packages / folder / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        (self.packages / "metadata/README.md").write_text("Notes")
        self.gh.return_value = b'{"databaseId":111}'

    def publish(self):
        return idx.publish(self.tag, self.expected_sha, self.m["platforms"], self.packages)

    def test_four_platform_round_trip_and_exact_retry(self):
        self.build()
        self.assertEqual(self.publish(), self.receipt)
        self.gh.assert_called_once_with("view", self.tag, "--json", "databaseId")
        self.assertEqual((self.packages / "SHA256SUMS").read_bytes(), self.data["SHA256SUMS"])
        self.append()
        self.assertEqual(self.download.call_count, 8)
        raw = idx.INDEX.read_bytes()
        env = json.loads(raw)
        self.assertRegex(env["signature"], "^[a-f0-9]{128}$")
        self.assertIn("统计设备数量", env["payload"])
        self.assertTrue(env["payload"].startswith('{"schema":1,"releases":[{"manifest":{'))
        (entry,) = idx.history()
        self.assertEqual(entry["manifest"], self.m)
        self.assertEqual(
            entry["assets"],
            {
                p: {"id": i, "sha256": digest(self.data[n])}
                for i, (p, n) in enumerate(self.bins.items(), 12345678901)
            },
        )
        self.assertEqual(json.loads(idx.CATALOG.read_bytes())["plugins"], [self.m, self.other])
        idx.prepare(self.tag, self.expected_sha, self.receipt, self.payload)
        self.assertFalse(self.payload.exists())
        self.assertEqual(raw, idx.INDEX.read_bytes())
        self.release["assets"][0]["id"] += 100
        with self.assertRaisesRegex(ValueError, "signed asset conflict"):
            idx.prepare(self.tag, self.expected_sha, self.fingerprint(), self.payload)

    def test_extension_order_and_retry_of_old_signed_tag(self):
        self.append()
        old = self.root / "old.json"
        old.write_bytes(idx.INDEX.read_bytes())
        self.install_release(manifest("1.0.0", "new-plugin"))
        self.append()
        self.install_release(manifest("2.11.0"))
        self.append()
        current = idx.INDEX.read_bytes()
        self.assertEqual([r["manifest"]["version"] for r in idx.history(old)], ["2.10.0", "1.0.0", "2.11.0"])
        self.install_release(manifest())
        idx.prepare(self.tag, self.expected_sha, self.receipt, self.payload)
        self.assertEqual(current, idx.INDEX.read_bytes())
        self.assertFalse(self.payload.exists())
        self.install_release(manifest("2.8.0"))
        with self.assertRaisesRegex(ValueError, "stale"):
            idx.prepare(self.tag, self.expected_sha, self.receipt, self.payload)
        idx.INDEX.write_bytes(self.seed)
        with self.assertRaisesRegex(ValueError, "rewritten"):
            idx.history(old)

    def test_catalog_drift_blocks_retries_and_unrelated_appends(self):
        old = idx.CATALOG.read_bytes()
        self.append()
        releases = idx.history()
        idx.catalog_for(releases)
        idx.CATALOG.write_bytes(old)
        for next_manifest in (self.m, manifest(pid="different")):
            with self.assertRaisesRegex(ValueError, "catalog differs from signed release"):
                idx.project(releases, next_manifest)
        self.assertEqual(idx.CATALOG.read_bytes(), old)

    def test_invalid_signatures_and_concurrent_append_do_not_overwrite_catalog(self):
        before = idx.CATALOG.read_bytes()
        idx.INDEX.write_bytes(self.seed.replace(b"schema", b"Schema"))
        with self.assertRaisesRegex(ValueError, "signature"):
            idx.prepare(self.tag, self.expected_sha, self.receipt, self.payload)
        self.api.assert_not_called()
        idx.INDEX.write_bytes(self.seed)
        idx.prepare(self.tag, self.expected_sha, self.receipt, self.payload)
        self.signature.write_bytes(self.sign(b"different message"))
        with self.assertRaisesRegex(ValueError, "signature"):
            idx.finish(self.tag, self.payload, self.signature)
        self.signature.write_bytes(self.sign(self.payload.read_bytes()))
        other = self.signed([dict(self.readback(), manifest=manifest(pid="another"))])
        idx.INDEX.write_bytes(other)
        with self.assertRaisesRegex(ValueError, "exactly one"):
            idx.finish(self.tag, self.payload, self.signature)
        self.assertEqual(idx.CATALOG.read_bytes(), before)
        self.assertEqual(idx.INDEX.read_bytes(), other)

    def test_malformed_signed_history(self):
        entry = self.readback()
        assets = entry["assets"]
        bad_pins = [
            {"id": 0, "sha256": "a" * 64},
            {"id": True, "sha256": "0" * 64},
            {"id": 1, "sha256": "A" * 64},
            {"id": 1, "sha256": "a" * 63},
            {"id": 1, "sha256": "0" * 64, "url": "file:///tmp/other"},
        ]
        for releases in [
            [entry, entry],
            [entry, dict(entry, manifest=manifest("2.9.9"))],
            [dict(entry, extra=True)],
            [dict(entry, assets={})],
            *[[dict(entry, assets={**assets, "linux-x64": pin})] for pin in bad_pins],
        ]:
            with self.subTest(releases=releases), self.assertRaises(ValueError):
                idx.verify(self.signed(releases))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            idx.verify(self.seed.replace(b'{"payload"', b'{"payload":"","payload"'))
        with self.assertRaisesRegex(ValueError, "too large"):
            idx.verify(b"x" * (idx.MAX_INDEX + 1))

    def test_release_identity_and_all_asset_metadata(self):
        for change in [{"draft": True}, {"prerelease": True}, {"published_at": None}, {"tag_name": "wrong"}]:
            with self.subTest(change=change), patch.dict(self.release, change), self.assertRaises(ValueError):
                self.readback()
        first, second, *_ = self.release["assets"]
        for change in [
            {"id": 0},
            {"id": True},
            {"id": second["id"]},
            {"name": second["name"]},
            {"state": "starter"},
            {"size": 0},
            {"size": idx.MAX_BINARY + 1},
            {"digest": None},
            {"digest": "sha256:" + "A" * 64},
            {"digest": "sha256:" + "0" * 64},
            {"id": 42},
        ]:
            with self.subTest(change=change), patch.dict(first, change), self.assertRaises(ValueError):
                self.readback()
        self.download.assert_not_called()
        for name in self.data:
            subset = [a for a in self.release["assets"] if a["name"] != name]
            with (
                self.subTest(name=name),
                patch.dict(self.release, assets=subset),
                self.assertRaises(ValueError),
            ):
                idx.readback(self.tag, self.expected_sha, self.fingerprint())
        extra = dict(first, id=1, name="unapproved-asset")
        with patch.dict(self.release, assets=[*self.release["assets"], extra]), self.assertRaises(ValueError):
            idx.readback(self.tag, self.expected_sha, self.fingerprint())

    def test_readback_checks_each_file_manifest_and_size(self):
        for name, data in self.data.items():
            with (
                self.subTest(name=name),
                patch.dict(self.data, {name: b"!" * len(data)}),
                self.assertRaisesRegex(ValueError, "readback"),
            ):
                self.readback()
        with self.assertRaisesRegex(ValueError, "validated source"):
            idx.readback(self.tag, "0" * 64, self.receipt)
        self.release["assets"][0]["size"] += 1
        with self.assertRaisesRegex(ValueError, "readback"):
            idx.readback(self.tag, self.expected_sha, self.fingerprint())

    def test_checksums_must_match_even_if_github_metadata_agrees(self):
        asset = next(a for a in self.release["assets"] if a["name"] == "SHA256SUMS")
        sums = self.data["SHA256SUMS"]
        for bad in [sums[66:], sums + sums, sums.replace(b".exe", b""), b"0" * 64 + sums[64:]]:
            self.data["SHA256SUMS"] = bad
            asset.update(size=len(bad), digest="sha256:" + digest(bad))
            with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
                idx.readback(self.tag, self.expected_sha, self.fingerprint())

    def test_assets_replaced_during_download(self):
        changed = deepcopy(self.release)
        changed["assets"][0]["id"] = 33
        self.api.side_effect = [self.release, changed]
        with self.assertRaisesRegex(ValueError, "changed since publication"):
            self.readback()

    def test_publish_refuses_changed_build_and_catalog_downgrade(self):
        self.build()
        path = self.packages / "windows-x64" / self.bins["windows-x64"]
        path.write_bytes(b"wrong binary")
        with self.assertRaisesRegex(ValueError, "differs from build"):
            self.publish()
        self.gh.assert_called_once()
        self.gh.reset_mock()
        path.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.publish()
        (self.packages / "metadata/plugin.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "manifest artifact"):
            self.publish()
        self.install_release(manifest("2.9.0"))
        self.build()
        with self.assertRaisesRegex(ValueError, "catalog version"):
            self.publish()
        self.gh.assert_not_called()

    def test_fresh_release_uses_draft_and_never_treats_network_error_as_absent(self):
        self.build()
        self.gh.side_effect = subprocess.CalledProcessError(1, "gh", stderr=b"network unavailable")
        with self.assertRaises(subprocess.CalledProcessError):
            self.publish()
        self.gh.assert_called_once()
        self.gh.reset_mock()
        view = b'{"databaseId":111}'
        self.gh.side_effect = [
            subprocess.CalledProcessError(1, "gh", stderr=b"release not found\n"),
            b"created",
            view,
            b"uploaded",
            view,
            b"edited",
        ]
        draft = dict(self.release, draft=True, target_commitish="reviewed")
        self.api.side_effect = [dict(draft, assets=[]), draft, self.release]
        with patch.dict(os.environ, GITHUB_SHA="reviewed"):
            self.assertEqual(self.publish(), self.receipt)
        calls = [call.args for call in self.gh.call_args_list]
        self.assertEqual([call[0] for call in calls], ["view", "create", "view", "upload", "view", "edit"])
        self.assertIn("--draft", calls[1])
        self.assertIn("--latest=false", calls[1])
        self.assertEqual({path.name for path in calls[3][2:]}, set(self.data))

    def test_existing_draft_mismatch_is_not_overwritten(self):
        self.build()
        draft = deepcopy(dict(self.release, draft=True, target_commitish="reviewed"))
        draft["assets"][0]["digest"] = "sha256:" + "f" * 64
        self.api.return_value = draft
        with (
            patch.dict(os.environ, GITHUB_SHA="reviewed"),
            self.assertRaisesRegex(ValueError, "differs from build"),
        ):
            self.publish()
        self.gh.assert_called_once_with("view", self.tag, "--json", "databaseId")

    def test_recover_partial_draft_only_fills_missing_assets(self):
        self.build()
        draft = dict(self.release, draft=True, target_commitish="reviewed")
        partial = dict(draft, assets=draft["assets"][:-1])
        self.api.side_effect = [partial, draft, self.release]
        with patch.dict(os.environ, GITHUB_SHA="reviewed"):
            self.assertEqual(self.publish(), self.receipt)
        calls = [call.args for call in self.gh.call_args_list]
        self.assertEqual([call[0] for call in calls], ["view", "upload", "view", "edit"])
        self.assertEqual(calls[1][2:], (self.packages / "metadata/settings.json",))
        self.assertIn("--latest=false", calls[-1])

    def test_invalid_identity_version_and_platforms(self):
        for version in ["1.0", "01.0.1", "1.0.0-pre", "1.0.0+extra", f"{2**64}.0.0"]:
            with self.subTest(version=version), self.assertRaises(ValueError):
                idx.tag_for(manifest(version))
        for change in [
            {"id": "registry"},
            {"id": "com1"},
            {"id": "lpt9"},
            {"id": "prototype"},
            {"id": "bad/name"},
            {"schema": 1},
            {"url": "https://example.com"},
            {"ui": dict(self.m["ui"], icon="network")},
            {"platforms": []},
            {"platforms": ["linux-x64"] * 2},
            {"platforms": ["macos-x64"]},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                idx.tag_for(dict(self.m, **change))


if __name__ == "__main__":
    unittest.main()
