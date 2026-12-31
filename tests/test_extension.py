"""Offline checks for the metadata policy (signature verification is NSH's job)."""

import json
import os
import runpy
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
policy = runpy.run_path(str(ROOT / "scripts/extension.py"))
identity = policy["identity"]
check = policy["check_package"]
TAG = "plugin-neko-terminal-v2.1.12"
SHA = "a" * 40


class ExtensionTests(unittest.TestCase):
    def test_identity(self):
        self.assertEqual(
            identity(TAG, SHA),
            (
                "neko-terminal",
                {"id": "app.minghub.ming.ext.nekoterminal", "version": "2.1.12", "build": 2001012},
            ),
        )
        for tag in (
            TAG + "\n",
            TAG + "#asset",
            TAG + "/x",
            TAG + ";true",
            "plugin-../id-v1.0.0",
            "plugin-a-v1.02.3",
            "plugin-a-v1.0.1000",
            "plugin-a-v1.1000.0",
            "plugin-a-v1000000.0.0",
            "plugin-a-v0.0.0",
            "plugin-nekoterminal-v1.0.0",
            "plugin-other-id-v1.0.0",
            "plugin-wol-v1.0.0",
        ):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                identity(tag, SHA)
        for sha in (SHA[:-1], SHA + "\n", "g" * 40):
            with self.assertRaises(ValueError):
                identity(TAG, sha)

    def test_workflow_component_outputs(self):
        # Exercise the actual manifest step, not a Python reimplementation.
        workflow = (ROOT / ".github/workflows/plugins.yml").read_text()
        query = workflow.split("jq -er '", 1)[1].split("' \"$dir/plugin.json\"", 1)[0]
        ui = {"runtime": "nsh", "api": "1.0"}
        worker = {"runtime": "process", "protocol": "ming.plugin.v2", "version": "2.1.12"}
        for pid, components, build, has_ui in [
            ("drive", None, True, True),
            ("wol", None, True, False),
            ("drive", {"worker": worker}, True, False),
            ("drive", {"worker": worker, "ui": ui}, True, True),
            ("drive", {"worker": dict(worker, version="2.1.11"), "ui": ui}, False, True),
            ("drive", {"ui": ui}, False, True),
        ]:
            panel = {"api": 1} if components is None else {"api": 2, "components": dict(components, schema=1)}
            manifest = {"id": pid, "version": "2.1.12", "ui": {"panel": panel}}
            with self.subTest(manifest=manifest):
                result = subprocess.check_output(["jq", "-er", query], input=json.dumps(manifest), text=True)
                self.assertEqual(result, f"build_worker={build}\nhas_ui={has_ui}\n".lower())

    def test_signed_ui_must_belong_to_requested_version(self):
        plugin, app = identity(TAG, SHA)
        ui = {"runtime": "nsh", "api": "1.0"}
        worker = {"runtime": "process", "protocol": "ming.plugin.v2", "version": app["version"]}
        m = {"id": plugin, "version": app["version"], "management": ["local"]}
        legacy = {"panel": {"api": 1}}
        earlier = dict(m, version="2.1.11", ui=legacy)
        other = dict(m, id="drive", ui=legacy)

        def read(current):
            payload = {"releases": [{"manifest": item} for item in (earlier, other, current)]}
            index = json.dumps({"payload": json.dumps(payload)}).encode()
            with patch.object(Path, "read_bytes", return_value=index):
                return policy["signed_manifest"](plugin, app["version"])

        self.assertEqual(read(dict(m, ui=legacy)), dict(m, ui=legacy))
        parts = {"schema": 1, "ui": ui}
        for components in [parts, dict(parts, worker=worker), dict(parts, worker=dict(worker, version="2.1.11"))]:
            current = dict(m, ui={"panel": {"api": 2, "components": components}})
            self.assertEqual(read(current), current)
        for components in [
            None, {"schema": 1, "worker": worker}, dict(parts, schema=True), dict(parts, extra=True),
            dict(parts, ui=None), dict(parts, ui=dict(ui, api="2.0")), dict(parts, ui=dict(ui, extra=True)),
        ]:
            with self.subTest(components=components), self.assertRaises(ValueError):
                read(dict(m, ui={"panel": {"api": 2, "components": components}}))
        with self.assertRaises(ValueError):
            read(dict(current, management=["server"]))
        with self.assertRaises(ValueError):
            read(dict(current, version="2.1.13"))

    def test_stage_binds_private_tag_manifest_to_signed_entry(self):
        plugin, expected = identity(TAG, SHA)
        signed = {"id": plugin, "version": expected["version"], "ui": {"panel": {"api": 1}}}
        entry = f"plugins/{plugin}/extension"
        tree = (
            f"100644 blob a\tplugins/{plugin}/plugin.json\0"
            f"100644 blob b\t{entry}/App.tsx\0"
            f"100644 blob c\t{entry}/nsh.json\0"
        ).encode()
        app = json.dumps(dict(expected, name="Terminal")).encode()
        stage = policy["stage"]
        for data, valid in [
            (json.dumps(signed, indent=2, sort_keys=True).encode(), True),
            (json.dumps(dict(signed, ui={"panel": {"api": 2}})).encode(), False),
            (json.dumps(signed).replace('"api": 1', '"api": true').encode(), False),
            (json.dumps(signed).replace('"api": 1', '"api": 2, "api": 1').encode(), False),
        ]:
            with (
                self.subTest(data=data), tempfile.TemporaryDirectory() as tmp,
                patch.dict(os.environ, SOURCE_SHA=SHA),
                patch.dict(stage.__globals__, signed_manifest=lambda *_: signed),
                patch.object(subprocess, "check_output", side_effect=[SHA.encode(), tree, data, b"app", app]),
            ):
                if valid:
                    stage(Path("source.git"), Path(tmp), plugin, expected)
                    self.assertTrue(Path(tmp, entry, "App.tsx").is_file())
                    self.assertFalse(Path(tmp, "plugins", plugin, "plugin.json").exists())
                else:
                    with self.assertRaises(ValueError):
                        stage(Path("source.git"), Path(tmp), plugin, expected)

    def test_package(self):
        _, app = identity(TAG, SHA)
        ext = {"host": "app.minghub.ming", "api": "1.0"}
        files = [{"path": "bundle.js", "kind": "source"}, {"path": "bundle.nshc", "kind": "bytecode"}]
        manifest = {
            "app": app,
            "extension": ext,
            "minRuntime": "0.12.0",
            "critical": ["extension"],
            "files": files,
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "candidate.nshpkg")

            def validate(**changes):
                data = json.dumps(manifest | changes).encode()
                path.write_bytes(struct.pack("<4sHHI", b"NSHP", 2, 1, len(data)) + data)
                check(path, app)

            validate()
            for mismatch in ({"id": "other"}, {"version": "2.1.13"}, {"build": 2001013}):
                with self.assertRaises(ValueError):
                    validate(app=app | mismatch)
            for mismatch in ({"host": "other"}, {"api": "2.0"}):
                with self.assertRaises(ValueError):
                    validate(extension=ext | mismatch)
            for name in ("bundle.js.map", "ext/src/lib.rs", "plugin.nshm", "plugin.dll", "libplugin.so", "worker"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    validate(files=files + [{"path": name, "kind": "source"}])
            with self.assertRaises(ValueError):
                validate(minRuntime="0.11.0")


if __name__ == "__main__":
    unittest.main()
