#!/usr/bin/env python3
"""CI-only signed package comparison; never publish diagnostic variants."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BASELINE = "b840be4e11dff76b0e7739636a48ce83b114179e"
repo = Path(os.environ["GITHUB_WORKSPACE"])
temp = Path(os.environ["RUNNER_TEMP"])
workflow = (repo / ".github/workflows/gallery-a2-local-package.yml").read_text()
# Reuse the exact existing GUI proof and external shutdown supervisor.
start = workflow.index("          set -euo pipefail", workflow.index("      - name: Launch actual packaged Gallery GUI"))
end = workflow.index("      - name: Diagnose packaged shutdown", start)
smoke = "\n".join(line[10:] for line in workflow[start:end].splitlines()) + "\n"

def run(args, **kw):
    return subprocess.run(args, check=True, **kw)

def replace_once(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise RuntimeError(f"Unexpected diagnostic anchor in {path.name}")
    path.write_text(text.replace(old, new, 1))

def main():
    checkout = temp / "gallery-shutdown-baseline"
    run(["git", "fetch", "--no-tags", "origin", BASELINE], cwd=repo)
    run(["git", "worktree", "add", "--detach", str(checkout), BASELINE], cwd=repo)
    results = {}
    try:
        for variant in ("historical-baseline", "original-exit", "original-exit-no-early-profile", "original-exit-no-media-install"):
            print(f"::group::Shutdown diagnostic {variant}", flush=True)
            root = temp / ("gallery-diagnostic-" + variant)
            root.mkdir()
            stage = root / "gallery-a2-native-stage"
            source = checkout if variant == "historical-baseline" else repo
            try:
                run([sys.executable, str(source / "gallery/mac-local-test/stage-package.py"), "--out", str(stage)], cwd=source)
                app = stage / "app"
                if variant != "historical-baseline":
                    main_file = app / "standalone-mac/main.cjs"
                    replace_once(main_file, "process.exit(ok ? 0 : 1);",
                                 "app.exit(ok ? 0 : 1);")
                if variant == "original-exit-no-early-profile":
                    replace_once(main_file,
                                 "const galleryEarlyUserData = path.join(app.getPath('appData'), DATA_FOLDER);\nfs.mkdirSync(galleryEarlyUserData, {recursive:true});\napp.setPath('userData', galleryEarlyUserData);",
                                 "// Diagnostic only: original ready-time profile setup.")
                if variant == "original-exit-no-media-install":
                    replace_once(main_file,
                                 "localPlayer=localPlayback.install({electron:require('electron'),win:host.win,\n    partition:'gallery-standalone-a2-temporary'});",
                                 "localPlayer={choose:async()=>false};")
                for file in (app / "standalone-mac").glob("*.cjs"):
                    run(["node", "--check", str(file)])
                run(["npm", "install", "--no-audit", "--no-fund"], cwd=app)
                run(["npx", "--no-install", "electron-builder", "--mac", "--arm64", "--dir", "--publish", "never"], cwd=app)
                bundle, = (app / "dist").glob("*/Gallery A2 Local Test.app")
                run(["codesign", "--verify", "--deep", "--strict", str(bundle)])
                env = dict(os.environ, RUNNER_TEMP=str(root))
                proc = subprocess.run(["bash", "-c", smoke], env=env, cwd=repo, timeout=160)
                proof = root / "gallery-a2-packaged-smoke.json"
                results[variant] = {"exit": proc.returncode, "gui_ok": json.loads(proof.read_text()).get("ok") if proof.exists() else None}
            except (subprocess.SubprocessError, OSError, ValueError, RuntimeError) as exc:
                results[variant] = {"diagnostic_error": str(exc)}
            finally:
                print("::endgroup::", flush=True)
                print("GALLERY_SHUTDOWN_COMPARISON " + json.dumps(results), flush=True)
    finally:
        run(["git", "worktree", "remove", "--force", str(checkout)], cwd=repo)
    if any("diagnostic_error" in value for value in results.values()):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
