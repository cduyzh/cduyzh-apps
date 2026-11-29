#!/usr/bin/env python3
"""Package and deploy the static Mac Apps portal independently of its product sites."""

import argparse
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

REPO = "cduyzh/cduyzh-apps"
API = f"https://api.github.com/repos/{REPO}"
SITE = "https://apps.cduyzh.top"
SHA = re.compile(r"[0-9a-f]{40}")
SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
MAX_BYTES = 32 * 1024 * 1024
FILES = ("index.html", "zh.html", "en.html", "styles.css", "robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt")
MARKER = "release.json"
ASSET = "portal.zip"
REQUIRED = {*FILES, MARKER, "assets/favicon.svg"}
PRODUCTS = ("/iScreenshot/", "/iScreenshot/zh.html", "/iTrans/", "/iTrans/zh.html")


def marker(commit):
    return (json.dumps({"commit": commit}, separators=(",", ":")) + "\n").encode()


def allowed(name):
    parts = name.split("/")
    return name in REQUIRED or (
        len(parts) > 1 and parts[0] == "assets" and all(SEGMENT.fullmatch(part) for part in parts)
    )


def request(url):
    headers = {"User-Agent": "cduyzh-apps-deploy", "Cache-Control": "no-cache"}
    if url.startswith(API + "/"):
        headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    with urlopen(Request(url, headers=headers), timeout=15) as response:
        content = response.read(MAX_BYTES + 1)
        if response.status != 200 or len(content) > MAX_BYTES:
            raise ValueError(f"Unexpected response for {url}")
        return content


def api(path):
    return json.loads(request(API + path))


def branch_head():
    commit = api("/git/ref/heads/main")["object"]["sha"]
    if not SHA.fullmatch(commit):
        raise ValueError("Invalid main commit from GitHub")
    return commit


def release_bundle(commit):
    tag = "portal-" + commit
    try:
        release = api("/releases/tags/" + tag)
    except HTTPError as error:
        if error.code == 404:
            print(f"No validated release for {commit} yet")
            return None
        raise

    ref = api("/git/ref/tags/" + tag)["object"]
    if (
        release["tag_name"] != tag
        or release["draft"]
        or release["prerelease"]
        or ref["type"] != "commit"
        or ref["sha"] != commit
    ):
        raise ValueError(f"Release tag does not target main commit {commit}")

    assets = [item for item in release["assets"] if item["name"] == ASSET and item["state"] == "uploaded"]
    if len(assets) != 1:
        raise ValueError(f"Release must include exactly one {ASSET}")
    asset = assets[0]
    url = f"https://github.com/{REPO}/releases/download/{tag}/{ASSET}"
    if asset["browser_download_url"] != url or not 0 < asset["size"] <= MAX_BYTES:
        raise ValueError("Unexpected release asset URL or size")
    content = request(url)
    digest = "sha256:" + hashlib.sha256(content).hexdigest()
    if len(content) != asset["size"] or digest != asset["digest"]:
        raise ValueError("Release asset SHA-256 or size mismatch")
    return content


def package(source, output, commit):
    if not SHA.fullmatch(commit):
        raise ValueError("Packaging requires a full lowercase commit SHA")
    contents = {MARKER: marker(commit)}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink: {path}")
        if path.is_dir():
            continue
        relative = path.relative_to(source).as_posix()
        if not allowed(relative) or relative == MARKER:
            raise ValueError(f"Unexpected build asset: {relative}")
        contents[relative] = path.read_bytes()
    if not REQUIRED.issubset(contents) or any(not data for data in contents.values()):
        raise ValueError("Build files are missing or empty")
    if sum(map(len, contents.values())) > MAX_BYTES:
        raise ValueError("Build output exceeds the bundle size limit")
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name, data in sorted(contents.items()):
            # Keep archive metadata stable so rebuilding one commit produces the
            # same release asset, even when the build runs at a different time.
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, data)


def unpack(content, release, commit):
    with zipfile.ZipFile(io.BytesIO(content)) as bundle:
        entries = bundle.infolist()
        names = {entry.filename for entry in entries}
        if not REQUIRED.issubset(names) or len(names) != len(entries) or not all(map(allowed, names)):
            raise ValueError("Unexpected or missing files in portal archive")
        if sum(entry.file_size for entry in entries) > MAX_BYTES or any(not entry.file_size for entry in entries):
            raise ValueError("Portal archive has invalid file sizes")
        if bundle.read(MARKER) != marker(commit):
            raise ValueError("Bundle revision does not match the release tag")
        for entry in entries:
            path = release / entry.filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.read(entry))


def pointer(state, name):
    path = state / name
    if not path.is_symlink():
        return None
    target = Path(os.readlink(path))
    if target.parent != Path("releases") or not (target.name == "legacy" or SHA.fullmatch(target.name)):
        raise ValueError(f"Unexpected portal release pointer: {path}")
    if not (state / target).is_dir():
        raise ValueError(f"Portal release does not exist: {target}")
    return target.name


def swap(state, name, commit):
    with tempfile.TemporaryDirectory(prefix=".pointer-", dir=state) as temporary:
        link = Path(temporary) / name
        link.symlink_to(Path("releases") / commit)
        link.replace(state / name)


def write_state(state, name, content):
    with tempfile.TemporaryDirectory(prefix=".state-", dir=state) as temporary:
        file = Path(temporary) / name
        file.write_text(content)
        file.replace(state / name)


def recover_pending(state):
    pending = state / "pending"
    if not pending.is_file():
        return
    change = json.loads(pending.read_text())
    before, commit = change["before"], change["commit"]
    restore(state, before, commit, change.get("previous"))
    print(f"Restored {before} after activation of {commit} was interrupted", file=sys.stderr)


def restore(state, before, commit, previous):
    swap(state, "current", before)
    if previous:
        swap(state, "previous", previous)
    else:
        (state / "previous").unlink(missing_ok=True)
    write_state(state, MARKER, marker(before).decode())
    write_state(state, "hold", commit + "\n")
    (state / "pending").unlink()


def smoke(release, site):
    checks = (("index.html", "/"), ("zh.html", "/zh.html"), ("zh.html", "/zh"), *(
        (name, "/" + name) for name in (*FILES[3:], "assets/favicon.svg")
    ))
    for name, path in checks:
        if request(site + path) != (release / name).read_bytes():
            raise ValueError(f"Production body differs from the active release: {path}")
    portal = (release / "index.html").read_bytes()
    for path in PRODUCTS:
        html = request(site + path)
        if html == portal or b"<html" not in html.lower():
            raise ValueError(f"Product page returned unexpected HTML: {path}")


def activate(state, commit, site):
    before = pointer(state, "current")
    if before is None:
        raise ValueError("Initialize the portal before activating a release")
    if before == commit:
        return

    previous = pointer(state, "previous")
    pending = state / "pending"
    write_state(state, "pending", json.dumps({"before": before, "commit": commit, "previous": previous}))
    try:
        swap(state, "current", commit)
        for attempt in range(3):
            try:
                smoke(state / "releases" / commit, site)
                break
            except (OSError, ValueError):
                if attempt == 2:
                    raise
                time.sleep(2)
        swap(state, "previous", before)
        write_state(state, MARKER, marker(commit).decode())
    except BaseException:
        restore(state, before, commit, previous)
        print(f"Restored {before} after activation failed for {commit}", file=sys.stderr)
        raise
    pending.unlink()
    print(f"Activated portal release {commit}")


def bootstrap(root, state):
    if pointer(state, "current") is not None:
        print("Portal already initialized")
        return
    releases = state / "releases"
    with tempfile.TemporaryDirectory(prefix=".legacy-", dir=state) as temporary:
        staging = Path(temporary)
        for name in FILES:
            shutil.copyfile(root / name, staging / name)
        shutil.copytree(root / "assets", staging / "assets")
        (staging / MARKER).write_bytes(marker("legacy"))
        staging.chmod(0o755)
        if not (releases / "legacy").is_dir():
            staging.rename(releases / "legacy")
    swap(state, "current", "legacy")
    write_state(state, MARKER, marker("legacy").decode())
    print("Saved the original portal as legacy")


def pull(state, site, retry):
    commit = branch_head()
    before = pointer(state, "current")
    if before is None:
        raise ValueError("Initialize the portal before pulling a release")
    if before == commit:
        return
    hold = state / "hold"
    if not retry and hold.exists() and hold.read_text().strip() == commit:
        print(f"Release {commit} is on hold after rollback")
        return

    content = release_bundle(commit)
    if content is None:
        return
    destination = state / "releases" / commit
    with tempfile.TemporaryDirectory(prefix=".stage-", dir=state) as temporary:
        staging = Path(temporary)
        unpack(content, staging, commit)
        if branch_head() != commit:
            print(f"Main changed while staging {commit}. Waiting for the next poll.")
            return
        staging.chmod(0o755)
        if destination.exists():
            packaged = {path.relative_to(staging): path.read_bytes() for path in staging.rglob("*") if path.is_file()}
            deployed = {path.relative_to(destination): path.read_bytes() for path in destination.rglob("*") if path.is_file()}
            if packaged != deployed:
                raise ValueError(f"Existing files for {commit} differ from the verified archive")
        else:
            staging.rename(destination)
    activate(state, commit, site)
    hold.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("/opt/cduyzh/apps/mac-apps"))
    parser.add_argument("--site", default=SITE)
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("package")
    pack.add_argument("--source", type=Path, required=True)
    pack.add_argument("--output", type=Path, required=True)
    pack.add_argument("--commit", required=True)
    commands.add_parser("bootstrap")
    commands.add_parser("status")
    check = commands.add_parser("pull")
    check.add_argument("--retry", action="store_true")
    rollback = commands.add_parser("rollback")
    rollback.add_argument("revision", nargs="?")
    args = parser.parse_args()
    if args.command == "package":
        package(args.source, args.output, args.commit)
        return

    if not args.root.is_dir():
        raise ValueError(f"Portal root does not exist: {args.root}")
    state = args.root / ".portal"
    state.mkdir(exist_ok=True)
    (state / "releases").mkdir(exist_ok=True)
    with (state / "deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        recover_pending(state)
        if args.command == "bootstrap":
            bootstrap(args.root, state)
        elif args.command == "status":
            hold = state / "hold"
            print("Current:", pointer(state, "current"))
            print("Previous:", pointer(state, "previous"))
            print("On hold:", hold.read_text().strip() if hold.exists() else "none")
        elif args.command == "pull":
            pull(state, args.site, args.retry)
        else:
            commit = args.revision or pointer(state, "previous")
            if not commit or not (commit == "legacy" or SHA.fullmatch(commit)) or not (state / "releases" / commit).is_dir():
                raise ValueError("Specify an available portal revision")
            before = pointer(state, "current")
            activate(state, commit, args.site)
            if before != commit:
                write_state(state, "hold", before + "\n")


def terminate(signum, frame):
    raise InterruptedError("Stopped by the service manager")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    try:
        main()
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        sys.exit(f"Portal deployment: {error}")
