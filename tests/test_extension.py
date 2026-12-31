"""Offline checks for the metadata policy (signature verification is NSH's job)."""

import json
import runpy
import struct
import tempfile
import unittest
from pathlib import Path

policy = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/extension.py"))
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
        ):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                identity(tag, SHA)
        for sha in (SHA[:-1], SHA + "\n", "g" * 40):
            with self.assertRaises(ValueError):
                identity(TAG, sha)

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
