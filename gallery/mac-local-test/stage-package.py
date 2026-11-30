#!/usr/bin/env python3
"""Stage a separate temporary Apple Silicon Gallery A2 test app from GitHub source.

Must run on a disposable checkout, with a staged output directory OUTSIDE
the repository. Never edit or deliver canonical Gallery HTML or modular source.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GALLERY = HERE.parent
REPO = GALLERY.parent
SNAPSHOT_SOURCE = GALLERY / "integration"
STANDALONE = GALLERY / "standalone-mac"
FILE_MAP = {
    HERE / "main.cjs": "standalone-mac/main.cjs",
    STANDALONE / "host.cjs": "standalone-mac/host.cjs",
    STANDALONE / "preload.cjs": "standalone-mac/preload.cjs",
    SNAPSHOT_SOURCE / "gallery-store.cjs": "integration/gallery-store.cjs",
    SNAPSHOT_SOURCE / "snapshot.cjs": "integration/snapshot.cjs",
}
APP_NAME = "Gallery A2 Local Test"
APP_ID = "dev.gallery.a2-local-test"
ELECTRON = "42.5.0"


def sha256(file: Path):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def stage(root: Path):
    root = root.resolve()
    # Do not place staging output in the source checkout or overwrite any
    # tracked Gallery artifacts. The caller must pass a disposable directory.
    if root == REPO.resolve() or root.is_relative_to(REPO.resolve()):
        raise ValueError("Staging output must be outside the repository")
    if root.exists():
        if not root.is_dir() or any(root.iterdir()):
            raise ValueError("Staging output must be a new empty directory")
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, str(GALLERY / "tools/build-gallery.py"), "--check"],
        cwd=REPO, check=True,
    )
    app = root / "app"
    app.mkdir()
    for source, rel in FILE_MAP.items():
        dest = app / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    html = app / "standalone-mac/Gallery-A2-Test.html"
    subprocess.run(
        [sys.executable, str(STANDALONE / "build-ui.py"),
         "--output", str(html), "--mode", "full"],
        cwd=REPO, check=True,
    )
    content = html.read_bytes()
    # Fail closed if isolated live-data adaptation is missing or it still
    # contains known fictional demo library records.
    for expected in [b"const demo=[];", b"window.galleryStandalone.readSnapshot",
                     b"Gallery A2", b"const SOURCE_PREVIEW_LISTINGS=Object.freeze({});"]:
        if expected not in content:
            raise ValueError("Live-data interface isolation failed")
    # Metadata functions retain historic design references even when their
    # fictional catalogue is absent. Only reject actual seeded model records.
    if b"const demo=[{id:'demo:quints'" in content or b"const whSeed=[{" in content:
        raise ValueError("Fictional Gallery demo records leaked into native test")

    # Use exactly the proven native Mac electron-builder/ad-hoc DMG route.
    # Do NOT install a backend, provider, StrawVerse package, or native addon.
    runtime_files = [
        "standalone-mac/main.cjs",
        "standalone-mac/host.cjs",
        "standalone-mac/preload.cjs",
        "standalone-mac/Gallery-A2-Test.html",
        "integration/gallery-store.cjs",
        "integration/snapshot.cjs",
        "package.json",
    ]
    if len(set(runtime_files)) != 7:
        raise ValueError("Duplicate packaged A2 runtime file")
    package = {
        "name": "gallery-a2-local-test",
        "version": "0.0.0-test.1",
        "private": True,
        "description": "Unreleased isolated Apple Silicon A2 Gallery test",
        "main": "standalone-mac/main.cjs",
        "scripts": {
            "package:mac": "electron-builder --mac dmg --arm64 --publish never",
        },
        "devDependencies": {
            "electron": ELECTRON,
            "electron-builder": "26.15.3",
        },
        "build": {
            "appId": APP_ID,
            "productName": APP_NAME,
            "asar": True,
            "npmRebuild": False,
            "electronVersion": ELECTRON,
            "files": runtime_files,
            "mac": {
                "target": ["dmg"],
                "identity": "-",
                "hardenedRuntime": True,
                "category": "public.app-category.utilities",
                "artifactName": "Gallery-A2-Local-Test-${version}-${arch}.${ext}",
            },
        },
    }
    (app / "package.json").write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")
    sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
    ).strip()
    provenance = {
        "kind": "GALLERY_A2_LOCAL_TEST_NOT_RELEASE",
        "source_commit": sha,
        "bundle_id": APP_ID,
        "product_name": APP_NAME,
        "target": "darwin-arm64",
        "electron": ELECTRON,
        "renderer_contract": "gallery.snapshot.v1",
        "renderer_html_bytes": len(content),
        "renderer_html_sha256": sha256(html),
        "canonical_release_unchanged": True,
        "macos_verified": False,
        "signed_or_notarized": False,
        "only_gallery_owned_data": True,
    }
    (root / "PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")
    subprocess.run(
        [sys.executable, str(GALLERY / "tools/build-gallery.py"), "--check"],
        cwd=REPO, check=True,
    )
    print(json.dumps(provenance, sort_keys=True))
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stage(args.out)


if __name__ == "__main__":
    main()
