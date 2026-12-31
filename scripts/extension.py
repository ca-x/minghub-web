"""Trusted release policy for Ming NSH extensions. Never execute plugin scripts."""

import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

HOST = "app.minghub.ming"
API = "1.0"
RUNTIME = "0.12.0"


def require(condition):
    if not condition:
        raise ValueError("extension policy mismatch")


def identity(tag, sha):
    require(re.fullmatch("[0-9a-f]{40}", sha))
    match = re.fullmatch(r"plugin-([a-z][a-z0-9-]{0,51})-v([0-9]+\.[0-9]+\.[0-9]+)", tag)
    require(match)
    plugin, version = match.groups()
    major, minor, patch = parts = tuple(map(int, version.split(".")))
    build = major * 1000000 + minor * 1000 + patch
    require(version == ".".join(map(str, parts)) and max(minor, patch) < 1000 and 0 < build < 2**64)
    app_id = HOST + ".ext." + ("nekoterminal" if plugin == "neko-terminal" else plugin)
    return plugin, {"id": app_id, "version": version, "build": build}


def check_app(app, expected):
    require(type(app["build"]) is int and all(app[k] == v for k, v in expected.items()))


def check_package(path, expected):
    # NSH 0.12 NSHP v2: check structured metadata, not human-readable verify output.
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 32 << 20)
    with path.open("rb") as f:
        magic, version, flags, size = struct.unpack("<4sHHI", f.read(12))
        require(magic == b"NSHP" and version == 2 and flags in (0, 1) and size <= 65536)
        manifest = json.loads(f.read(size))
    check_app(manifest["app"], expected)
    require(manifest["extension"] == {"host": HOST, "api": API})
    require(manifest["critical"] == ["extension"] and manifest["minRuntime"] == RUNTIME)
    require(
        [(item["path"], item["kind"]) for item in manifest["files"]]
        == [("bundle.js", "source"), ("bundle.nshc", "bytecode")]
    )


def stage(repo, destination, plugin, expected):
    # Read only ordinary blobs; no checkout, symlinks, hooks, lockfiles or private build config.
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args])

    require(git("rev-parse", "FETCH_HEAD^{commit}").decode().strip() == os.environ["SOURCE_SHA"])
    entry = Path("plugins", plugin, "extension")
    tree = git("ls-tree", "-rz", "FETCH_HEAD", "--", entry, "sdk")
    ui = False
    for record in tree.split(b"\0")[:-1]:
        info, name = record.split(b"\t", 1)
        path = Path(name.decode())
        if path != entry / "nsh.json" and path.suffix not in (".ts", ".tsx"):
            continue
        mode, kind, oid = info.split()
        require(mode in (b"100644", b"100755") and kind == b"blob")
        require(not path.is_absolute() and ".." not in path.parts)
        data = git("cat-file", "blob", oid)
        if path == entry / "nsh.json":
            app = json.loads(data)
            check_app(app, expected)
            data = json.dumps(dict(expected, name=app["name"])).encode()
        elif b"nsh-ui" in data:
            ui = True
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    for name in ("App.tsx", "nsh.json"):
        require((destination / entry / name).is_file())
    if ui:
        host = destination / "host"
        host.mkdir()
        (host / "App.tsx").touch()
        (host / "nsh.json").write_text(
            json.dumps(
                {
                    "id": HOST,
                    "extensions": {"api": API},
                    "dependencies": {
                        "nsh-ui": {
                            "github": "native-shell/nsh-ui",
                            "rev": "56c326dcb66de77c049fb2a1935a2d46cfc6c845",
                        }
                    },
                }
            )
        )


def main(command, *args):
    plugin, expected = identity(os.environ["RELEASE_TAG"], os.environ["SOURCE_SHA"])
    if command == "index":
        # The workflow verifies the signature first.
        index = json.loads(Path("public/plugin-index-v1.json").read_text())
        require(
            any(
                r["manifest"]["id"] == plugin and r["manifest"]["version"] == expected["version"]
                for r in json.loads(index["payload"])["releases"]
            )
        )
        print(plugin)
    elif command == "stage":
        stage(Path(args[0]), Path(args[1]), plugin, expected)
    elif command == "check":
        check_package(Path(args[0]), expected)
    else:
        raise ValueError("unknown command")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Exception:  # noqa: BLE001 - never print private paths or metadata
        sys.exit("Extension validation failed")
