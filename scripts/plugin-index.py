"""Publish immutable plugin assets and prepare/verify the Ed25519 catalog.

Only `publish` writes to GitHub. `prepare` reads public assets as bytes, never
as code. The private key is not an input to this script, even in CI.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = ROOT / "plugin-index-v1.pub"
INDEX = ROOT / "public/plugin-index-v1.json"
CATALOG = ROOT / "public/plugins-v2.json"
REPO = "ca-x/minghub-web"
MAX_INDEX = 4 * 1024 * 1024
MAX_BINARY = 64 * 1024 * 1024
METADATA = {"plugin.json": MAX_INDEX, "settings.json": MAX_INDEX, "NOTICES.txt": 16 * 1024 * 1024}
SUMS = "SHA256SUMS"
PLATFORMS = {"linux-x64", "linux-arm64", "macos-arm64", "windows-x64"}
RESERVED = {
    "registry",
    "downloads",
    "local",
    "managed",
    "constructor",
    "prototype",
    "con",
    "aux",
    "nul",
    "prn",
    *(f"{p}{n}" for p in ("com", "lpt") for n in range(1, 10)),
}
FIELDS = {
    "schema",
    "id",
    "version",
    "name",
    "summary",
    "runtime",
    "license",
    "adapter",
    "platforms",
    "target",
    "management",
    "execution",
    "capabilities",
    "settings",
    "ui",
}
# The host also fixes one icon per adapter (not merely an enum of safe icons).
ICONS = {
    "tailnet": "layers",
    "magic-packet": "monitor",
    "proxy": "server",
    "transfer": "network",
    "remote-desktop": "droplet",
    "terminal-handoff": "terminal",
    "panel": "puzzle",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)


def compact(obj, *, sort=False):
    return json.dumps(
        obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False, sort_keys=sort
    ).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit):
    require(
        not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= limit,
        f"missing or invalid file: {path.name}",
    )
    return path.read_bytes()


def positive(n, maximum=2**64 - 1):
    return type(n) is int and 0 < n <= maximum


def version(text):
    require(
        isinstance(text, str) and len(text) <= 32 and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", text),
        "invalid version",
    )
    parts = tuple(map(int, text.split(".")))
    require(max(parts) < 2**64 and text == ".".join(map(str, parts)), "invalid semver")
    return parts


def worker_version(m):
    """Validate the component contract and return the selected process version, if any."""
    panel = m["ui"]["panel"]
    current = version(m["version"])
    if panel["api"] == 1:
        require("components" not in panel and m["runtime"] == "rutis", "expected API 1 process")
        return m["version"]

    parts = panel.get("components")
    require(
        isinstance(parts, dict)
        and {"schema"} < parts.keys() <= {"schema", "worker", "ui"}
        and type(parts["schema"]) is int
        and parts["schema"] == 1,
        "expected Component v1",
    )
    if "ui" in parts:
        pid = m["id"]
        major, minor, patch = current
        require(
            parts["ui"] == {"runtime": "nsh", "api": "1.0"}
            and isinstance(m["management"], list)
            and "local" in m["management"]
            and ("-" not in pid or pid == "neko-terminal")
            and pid not in {"nekoterminal", "wol"}
            and major < 1_000_000 and max(minor, patch) < 1000
            and major * 1_000_000 + minor * 1000 + patch > 0,
            "unsupported NSH UI",
        )
    if "worker" not in parts:
        require(
            m["adapter"] == "panel" and m["runtime"] == "nsh"
            and m["target"] == "client" and m["execution"] == "host"
            and m["capabilities"] == ["panel.read"],
            "expected read-only UI-only panel",
        )
        return None

    worker = parts["worker"]
    require(
        m["runtime"] == "rutis" and isinstance(worker, dict)
        and worker.keys() == {"runtime", "protocol", "version"}
        and worker["runtime"] == "process" and worker["protocol"] == "ming.plugin.v2",
        "unsupported worker",
    )
    selected = version(worker["version"])
    require(selected <= current, "worker newer than plugin")
    if selected < current:
        require("ui" in parts and m["target"] == "client", "worker reuse requires client UI")
    return worker["version"]


def validate_manifest(m):
    """Return the release tag and selected worker version (None for UI-only)."""
    # The pinned source registry validates the adapter and panel contract. Bind
    # that *complete* manifest to this build and to the host's file naming rules.
    require(
        isinstance(m, dict)
        and m.keys() == FIELDS
        and type(m["schema"]) is int
        and m["schema"] == 2
        and m["license"] == "official",
        "invalid native manifest",
    )
    pid = m["id"]
    require(
        isinstance(pid, str) and re.fullmatch("[a-z][a-z0-9-]{0,51}", pid) and pid not in RESERVED,
        "invalid plugin id",
    )
    platforms = m["platforms"]
    require(
        isinstance(platforms, list)
        and platforms
        and set(platforms) <= PLATFORMS
        and len(set(platforms)) == len(platforms),
        "invalid platforms",
    )
    ui = m["ui"]
    require(
        isinstance(ui, dict)
        and ui.keys() == {"schema", "icon", "surfaces", "panel"}
        and ui["schema"] == 2
        and m["adapter"] in ICONS
        and ui["icon"] == ICONS[m["adapter"]]
        and isinstance(ui["panel"], dict)
        and positive(ui["panel"].get("api"), 2)
        and isinstance(ui["panel"].get("blocks"), list),
        "invalid panel",
    )
    selected = worker_version(m)
    return f"plugin-{pid}-v{m['version']}", selected


def tag_for(m):
    tag, _ = validate_manifest(m)
    return tag


def binaries(manifest):
    tag, selected = validate_manifest(manifest)
    if selected != manifest["version"]:
        return {}
    return {p: f"{tag}-{p}" + (".exe" if p == "windows-x64" else "") for p in manifest["platforms"]}


def worker_contract(m):
    # Preserve absent vs null fields, array ordering and JSON number/boolean types.
    contract = {k: v for k, v in m.items() if k not in {"version", "name", "summary"}}
    panel = m["ui"]["panel"]
    contract["ui"] = dict(m["ui"], panel={"fields": panel["fields"]} if "fields" in panel else {})
    return compact(contract, sort=True)


def check_reuse(m, selected, workers):
    if selected is not None and selected != m["version"]:
        base = workers.get((m["id"], selected))
        require(base is not None, "missing signed direct worker")
        require(worker_contract(base) == worker_contract(m), "worker contract changed")


def check_log(log):
    require(
        log.keys() == {"schema", "releases"}
        and type(log["schema"]) is int
        and log["schema"] == 1
        and isinstance(log["releases"], list)
        and len(log["releases"]) <= 2048,
        "invalid index",
    )
    latest = {}
    workers = {}
    for entry in log["releases"]:
        require(entry.keys() == {"manifest", "assets"}, "invalid release")
        m, assets = entry["manifest"], entry["assets"]
        _, selected = validate_manifest(m)
        check_reuse(m, selected, workers)
        platforms = set(m["platforms"]) if selected == m["version"] else set()
        prev = latest.get(m["id"])
        if prev:
            require(
                prev["adapter"] == m["adapter"] and version(prev["version"]) < version(m["version"]),
                "adapter changed or non-increasing version",
            )
        latest[m["id"]] = m
        require(isinstance(assets, dict) and assets.keys() == platforms, "incomplete platform set")
        if assets:
            workers[m["id"], m["version"]] = m
        ids = set()
        for asset in assets.values():
            require(
                asset.keys() == {"id", "sha256"}
                and positive(asset["id"])
                and asset["id"] not in ids
                and re.fullmatch("[0-9a-f]{64}", asset["sha256"]),
                "invalid asset pin",
            )
            ids.add(asset["id"])
    require(len(latest) <= 200, "too many plugins")


def verify(raw):
    require(len(raw) <= MAX_INDEX, "index too large")
    envelope = parse(raw)
    require(
        envelope.keys() == {"payload", "signature"} and re.fullmatch("[0-9a-f]{128}", envelope["signature"]),
        "invalid envelope",
    )
    payload = envelope["payload"].encode()
    # Ed25519 needs a seekable -in with OpenSSL 3.0. Verify the exact string
    # before parsing it, not a serialization of attacker-controlled JSON.
    with tempfile.TemporaryDirectory() as tmp:
        msg, sig = Path(tmp) / "payload", Path(tmp) / "signature"
        msg.write_bytes(payload)
        sig.write_bytes(bytes.fromhex(envelope["signature"]))
        result = subprocess.run(
            ["openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", KEY, "-in", msg, "-sigfile", sig],
            check=False,
            capture_output=True,
        )
        require(result.returncode == 0, "invalid index signature")
    log = parse(payload)
    check_log(log)
    require(compact(log) == payload, "non-compact payload")
    return log["releases"]


def history(previous=None):
    releases = verify(read(INDEX, MAX_INDEX))
    if previous:
        old = verify(read(previous, MAX_INDEX))
        require(compact(releases[: len(old)]) == compact(old), "stale or rewritten index")
    return releases


def catalog_for(releases):
    """A signed release must also be the latest visible version for its ID."""
    catalog = parse(read(CATALOG, MAX_INDEX))
    plugins = catalog["plugins"]
    visible = {p["id"]: p for p in plugins}
    require(catalog["schema"] == 2 and len(visible) == len(plugins) <= 200, "invalid catalog")
    latest = {r["manifest"]["id"]: r["manifest"] for r in releases}
    for pid, current in latest.items():
        require(
            compact(visible.get(pid), sort=True) == compact(current, sort=True),
            f"catalog differs from signed release: {pid}",
        )
    return catalog


def project(releases, manifest):
    """Return the next marketplace, or None for a retry of a signed version."""
    catalog = catalog_for(releases)
    pid, new = manifest["id"], version(manifest["version"])
    workers = {}
    for release in releases:
        old = release["manifest"]
        if old["id"] != pid:
            continue
        if release["assets"]:
            workers[pid, old["version"]] = old
        if version(old["version"]) == new:
            require(compact(old, sort=True) == compact(manifest, sort=True), "conflicting signed manifest")
            return None
        require(version(old["version"]) < new and old["adapter"] == manifest["adapter"], "stale release")
    # History was verified before projection. Only releases with their own
    # platform pins can supply a worker; never follow another reference.
    _, selected = validate_manifest(manifest)
    check_reuse(manifest, selected, workers)
    plugins = catalog["plugins"]
    for i, old in enumerate(plugins):
        if old["id"] == pid:
            require(
                version(old["version"]) < new and old["adapter"] == manifest["adapter"],
                "cannot replace an existing catalog version",
            )
            plugins[i] = manifest
            break
    else:
        plugins.append(manifest)
    require(len(plugins) <= 200, "catalog too large")
    return catalog


def release_cmd(action, tag, *args):
    return subprocess.check_output(
        ["gh", "release", action, tag, "-R", REPO, *args],
        stderr=subprocess.PIPE if action == "view" else None,
    )


def api(resource):
    return parse(subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/{resource}"]))


def files_of(release, tag, *, draft=False):
    require(
        release["tag_name"] == tag
        and release["draft"] is draft
        and release["prerelease"] is False
        and (draft or release["published_at"]),
        "unexpected release or publication state",
    )
    files = {}
    ids = set()
    for asset in release["assets"]:
        name, aid = asset["name"], asset["id"]
        require(
            name not in files
            and positive(aid)
            and aid not in ids
            and asset["state"] == "uploaded"
            and positive(asset["size"], MAX_BINARY)
            and isinstance(asset["digest"], str)
            and re.fullmatch("sha256:[0-9a-f]{64}", asset["digest"]),
            "invalid GitHub asset metadata",
        )
        ids.add(aid)
        files[name] = {"id": aid, "size": asset["size"], "sha256": asset["digest"][7:]}
    return files


def fingerprint(files):
    return sha(compact(files, sort=True))


def checksums(names, files):
    return "".join(f"{files[name]['sha256']}  {name}\n" for name in names).encode()


def publish(tag, manifest_sha, platforms, packages):
    """Resume our draft, never replace an asset. Bind GitHub IDs to build bytes."""
    meta = packages / "metadata"
    raw = read(meta / "plugin.json", MAX_INDEX)
    require(sha(raw) == manifest_sha, "manifest artifact differs from validated source")
    m = parse(raw)
    require(tag_for(m) == tag and m["platforms"] == platforms, "wrong build matrix or tag")
    signed = project(history(), m) is None
    names = binaries(m)
    paths = {name: packages / platform / name for platform, name in names.items()}
    paths.update({name: meta / name for name in METADATA})
    expected = {}
    for name, path in paths.items():
        data = read(path, METADATA.get(name, MAX_BINARY))
        expected[name] = {"size": len(data), "sha256": sha(data)}
    if names:
        sums = checksums(names.values(), expected)
        paths[SUMS] = packages / SUMS
        if paths[SUMS].exists():
            require(read(paths[SUMS], 4096) == sums, "stale local checksums")
        else:
            with paths[SUMS].open("xb") as stream:
                stream.write(sums)
        expected[SUMS] = {"size": len(sums), "sha256": sha(sums)}

    def lookup():
        # Unlike the REST tag endpoint, gh release view can also locate a draft.
        try:
            result = release_cmd("view", tag, "--json", "databaseId")
        except subprocess.CalledProcessError as exc:
            if (exc.stderr or b"").strip() == b"release not found":
                return None
            raise
        rid = parse(result)["databaseId"]
        require(positive(rid), "invalid release id")
        return api(rid)

    def compare(files, partial=False):
        require(
            files.keys() <= expected.keys() and (partial or files.keys() == expected.keys()),
            "unexpected or missing release files",
        )
        for name, asset in files.items():
            require(
                expected[name] == {"size": asset["size"], "sha256": asset["sha256"]},
                f"release differs from build: {name}",
            )

    release = lookup()
    if release is None:
        require(not signed, "cannot recreate a signed release")
        read(meta / "README.md", MAX_INDEX)
        release_cmd(
            "create",
            tag,
            "--draft",
            "--target",
            os.environ["GITHUB_SHA"],
            "--latest=false",
            "--title",
            f"{m['id']} v{m['version']} · {'Rutis' if names else 'NSH'}",
            "--notes-file",
            meta / "README.md",
        )
        release = lookup()
        require(release and release["draft"] is True, "draft creation failed")
    if release["draft"]:
        require(not signed and release["target_commitish"] == os.environ["GITHUB_SHA"], "unrelated draft")
        existing = files_of(release, tag, draft=True)
        compare(existing, partial=True)
        missing = [path for name, path in paths.items() if name not in existing]
        if missing:
            release_cmd("upload", tag, *missing)
        compare(files_of(lookup(), tag, draft=True))
        release_cmd("edit", tag, "--draft=false", "--latest=false")
    published = files_of(api(f"tags/{tag}"), tag)
    compare(published)
    return fingerprint(published)


def download(asset, limit):
    """Read by numeric ID from the fixed repo. Do not follow manifest URLs or extract files."""
    size = asset["size"]
    require(size <= limit, "oversized release asset")
    command = [
        "gh",
        "api",
        "-H",
        "Accept: application/octet-stream",
        f"repos/{REPO}/releases/assets/{asset['id']}",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        data = proc.stdout.read(size + 1)
        if len(data) > size:
            proc.kill()
        require(proc.wait() == 0, "asset download failed")
    return data


def readback(tag, manifest_sha, receipt):
    require(re.fullmatch(r"plugin-[a-z][a-z0-9-]{0,51}-v[0-9]+\.[0-9]+\.[0-9]+", tag), "invalid release tag")

    def published():
        files = files_of(api(f"tags/{tag}"), tag)
        require(fingerprint(files) == receipt, "GitHub assets changed since publication")
        return files

    def checked(name, limit):
        asset = files[name]
        data = download(asset, limit)
        require(len(data) == asset["size"] and sha(data) == asset["sha256"], f"readback mismatch: {name}")
        return data

    files = published()
    require("plugin.json" in files, "missing release manifest")
    raw = checked("plugin.json", MAX_INDEX)
    require(sha(raw) == manifest_sha, "published manifest differs from validated source")
    m = parse(raw)
    require(tag_for(m) == tag, "manifest tag mismatch")
    names = binaries(m)
    expected = {*names.values(), *METADATA, SUMS} if names else set(METADATA)
    require(files.keys() == expected, "wrong release asset set")
    if names:
        require(checked(SUMS, 4096) == checksums(names.values(), files), "SHA256SUMS mismatch")
    for name, limit in METADATA.items():
        if name != "plugin.json":
            checked(name, limit)
    assets = {}
    for platform, name in names.items():
        checked(name, MAX_BINARY)
        asset = files[name]
        assets[platform] = {"id": asset["id"], "sha256": asset["sha256"]}
    published()  # Detect replacement during the download as well.
    return {"manifest": m, "assets": assets}


def envelope(payload, signature):
    raw = compact({"payload": payload.decode(), "signature": signature.hex()}) + b"\n"
    require(len(raw) <= MAX_INDEX, "index too large")
    return raw


def prepare(tag, manifest_sha, receipt, output):
    require(not output.exists(), "payload already exists")
    releases = history()
    entry = readback(tag, manifest_sha, receipt)
    if project(releases, entry["manifest"]) is None:
        require(entry in releases, "signed asset conflict")
        return  # An exact retry is a no-op, even if a newer version was signed.
    log = {"schema": 1, "releases": [*releases, entry]}
    check_log(log)
    payload = compact(log)
    envelope(payload, bytes(64))  # Include JSON escaping and signature in the limit.
    with output.open("xb") as stream:
        stream.write(payload)


def finish(tag, payload, signature):
    before = history()
    raw = envelope(read(payload, MAX_INDEX), read(signature, 64))
    after = verify(raw)
    require(
        len(after) == len(before) + 1 and compact(after[:-1]) == compact(before),
        "expected exactly one appended release",
    )
    manifest = after[-1]["manifest"]
    require(tag_for(manifest) == tag, "wrong release signed")
    catalog = project(before, manifest)
    require(catalog is not None, "version already signed")
    data = json.dumps(catalog, ensure_ascii=False, indent=2, allow_nan=False).encode() + b"\n"
    require(len(data) <= MAX_INDEX, "catalog too large")
    # The workflow commits these paths together in one fast-forward-only push.
    CATALOG.write_bytes(data)
    INDEX.write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify").add_argument("--previous", type=Path)
    pub, prep, end = (commands.add_parser(name) for name in ("publish", "prepare", "finish"))
    for cmd in (pub, prep, end):
        cmd.add_argument("--tag", required=True)
    for cmd in (pub, prep):
        cmd.add_argument("--manifest-sha256", required=True)
    for cmd in (prep, end):
        cmd.add_argument("--payload", type=Path, required=True)
    pub.add_argument("--packages", type=Path, required=True)
    pub.add_argument("--platforms", required=True)
    prep.add_argument("--receipt", required=True)
    end.add_argument("--signature", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "verify":
        releases = history(args.previous)
        catalog_for(releases)
        print(f"Verified {len(releases)} signed plugin releases and the matching catalog")
    elif args.command == "publish":
        require(
            os.environ.get("GITHUB_REPOSITORY") == REPO and os.environ.get("GITHUB_REF") == "refs/heads/main",
            "publish only from the website main branch",
        )
        receipt = publish(args.tag, args.manifest_sha256, json.loads(args.platforms), args.packages)
        print(f"receipt={receipt}")
    elif args.command == "prepare":
        prepare(args.tag, args.manifest_sha256, args.receipt, args.payload)
    else:
        finish(args.tag, args.payload, args.signature)


if __name__ == "__main__":
    main()
