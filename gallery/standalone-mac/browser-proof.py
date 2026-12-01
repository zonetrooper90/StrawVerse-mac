#!/usr/bin/env python3
"""Fail-closed browser proof for provisional A2-only macOS verification.

The original complete nine-shard browser regression still runs on *every*
canonical Gallery/release change and on explicit publisher dispatch, using the
exact published SHA. For a PUSH changing ONLY isolated A2 files, allow a
previous complete browser run if its Git tree input fingerprint matches byte
for byte. This helper makes read-only GitHub REST calls, never launches jobs.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BRANCH = "gallery/development-clean"
WORKFLOW = "gallery-transition-ui.yml"
EVENTS = frozenset({"push", "workflow_dispatch"})
# Only code paths excluded from the standalone HTML/browser build.
A2_DIRS = ("gallery/standalone-mac/", "gallery/mac-local-test/")
A2_WORKFLOWS = frozenset({
    ".github/workflows/gallery-standalone-mac.yml",
    ".github/workflows/gallery-a2-local-package.yml",
})
SHARDS = frozenset({
    f"browser-routes ({mode} / {suite})"
    for mode in ("full", "lightweight")
    for suite in ("transitions", "coordinated-fades",
                  "history-row-maintenance", "player-settings-regression")
}) | {"browser-routes (both / subtitle-preview-modes)"}
AGGREGATE = "Required complete full/lightweight/subtitle regression gate"
MANDATORY = frozenset({
    ".github/workflows/gallery-transition-ui.yml",
    ".github/actions/gallery-browser/action.yml",
    "gallery/Gallery-current.html",
    "gallery/Gallery-development.html",
    "gallery/checkpoints/current.json",
    "gallery/src/Gallery.template.html",
    "gallery/tests/test_transitions.py",
    "gallery/tests/test_asset_build_modes.py",
})


class BrowserProofError(RuntimeError):
    pass


def protected_path(path):
    """Only Mac test files and non-executable Markdown are unprotected."""
    if path.lower().endswith(".md"):
        return False
    if path in A2_WORKFLOWS:
        return False
    return not any(path.startswith(prefix) for prefix in A2_DIRS)


def fingerprint(tree_data):
    """SHA-256 of exact Git blob identity, paths, modes and types."""
    if not isinstance(tree_data, dict) or tree_data.get("truncated") is not False:
        raise BrowserProofError("INCOMPLETE_GIT_TREE")
    entries = tree_data.get("tree")
    if not isinstance(entries, list):
        raise BrowserProofError("INVALID_GIT_TREE")
    blobs = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise BrowserProofError("INVALID_TREE_ENTRY")
        if entry.get("type") == "tree":
            continue  # Tree IDs include excluded Mac files: use leaf blobs.
        path = entry.get("path")
        mode = entry.get("mode")
        typ = entry.get("type")
        sha = entry.get("sha")
        if not all(isinstance(v, str) for v in (path, mode, typ, sha)):
            raise BrowserProofError("INVALID_GIT_TREE_ENTRY")
        if not protected_path(path):
            continue
        if path in blobs or not re.fullmatch(r"[a-f0-9]{40}", sha):
            raise BrowserProofError("DUPLICATE_OR_INVALID_PROTECTED_BLOB")
        blobs[path] = (mode, typ, sha)
    if not MANDATORY.issubset(blobs.keys()):
        raise BrowserProofError("REQUIRED_BROWSER_INPUT_MISSING")
    digest = hashlib.sha256()
    for path in sorted(blobs):
        digest.update((path + "\0" + "\0".join(blobs[path]) + "\n").encode())
    return digest.hexdigest()


def api_json(repo, path, token):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise BrowserProofError("INVALID_REPOSITORY")
    if not token:
        raise BrowserProofError("MISSING_READ_TOKEN")
    request = Request("https://api.github.com/repos/" + repo + "/" + path,
                      headers={
                          "Authorization": "Bearer " + token,
                          "Accept": "application/vnd.github+json",
                          "X-GitHub-Api-Version": "2022-11-28",
                          "User-Agent": "gallery-a2-browser-proof",
                      })
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def load_runs(repo, branch, token, sha=None, api=api_json):
    query = {"branch": branch, "per_page": 100}
    if sha is not None:
        query["head_sha"] = sha
    data = api(repo, "actions/workflows/" + WORKFLOW +
               "/runs?" + urlencode(query), token)
    if not isinstance(data, dict) or not isinstance(data.get("workflow_runs"), list):
        raise BrowserProofError("INVALID_BROWSER_RUNS_RESPONSE")
    if data.get("total_count", 0) > 100 and sha is not None:
        raise BrowserProofError("TOO_MANY_EXACT_BROWSER_RUNS")
    return data["workflow_runs"]


def valid_run(run, branch):
    return (run.get("head_branch") == branch
            and run.get("event") in EVENTS
            and re.fullmatch(r"[0-9a-f]{40}", str(run.get("head_sha", ""))))


def verified_run_jobs(repo, run_id, token, api=api_json):
    if not isinstance(run_id, int) or run_id < 1:
        raise BrowserProofError("INVALID_BROWSER_RUN_ID")
    data = api(repo, f"actions/runs/{run_id}/jobs?per_page=100", token)
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise BrowserProofError("INVALID_BROWSER_JOBS_RESPONSE")
    jobs = data["jobs"]
    if data.get("total_count") != 10 or len(jobs) != 10:
        raise BrowserProofError("INCOMPLETE_BROWSER_JOB_SET")
    by_name = {job.get("name"): job for job in jobs}
    if len(by_name) != 10 or set(by_name) != SHARDS | {AGGREGATE}:
        raise BrowserProofError("REQUIRED_BROWSER_SHARDS_MISSING")
    if any(job.get("status") != "completed" or
           job.get("conclusion") != "success" for job in jobs):
        raise BrowserProofError("BROWSER_SHARD_NOT_SUCCESSFUL")
    return True


def reusable_proof(repo, sha, branch, token, api=api_json):
    """Return (run ID, input SHA-256), or None. Never use a stale input tree."""
    head = api(repo, "branches/" + branch, token).get("commit", {}).get("sha")
    if head != sha:
        raise BrowserProofError("BRANCH_HEAD_CHANGED_OR_STALE_CANDIDATE")
    current = fingerprint(api(repo, "git/trees/" + sha + "?recursive=1", token))
    past = load_runs(repo, branch, token, api=api)
    for run in past:
        if not valid_run(run, branch) or run.get("head_sha") == sha:
            continue
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            continue
        previous_sha = run["head_sha"]
        previous = fingerprint(api(repo, "git/trees/" + previous_sha +
                                   "?recursive=1", token))
        if previous != current:
            continue
        compared = api(repo, f"compare/{previous_sha}...{sha}", token)
        if (compared.get("merge_base_commit", {}).get("sha") != previous_sha or
                compared.get("status") not in ("ahead", "identical") or
                compared.get("behind_by") != 0):
            continue
        run_id = run.get("id")
        verified_run_jobs(repo, run_id, token, api=api)
        return run_id, current
    return None


def await_proof(repo, sha, branch, token, event="push",
                max_wait_seconds=2700, now=time.monotonic, sleep=time.sleep,
                api=api_json, poll_seconds=20):
    if branch != BRANCH or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise BrowserProofError("WRONG_BRANCH_OR_SHA")
    deadline = now() + max_wait_seconds
    no_exact_since = None
    while True:
        candidates = [
            r for r in load_runs(repo, branch, token, sha=sha, api=api)
            if valid_run(r, branch) and r["head_sha"] == sha
        ]
        if candidates:
            success = [r for r in candidates if r.get("status") == "completed"
                       and r.get("conclusion") == "success"]
            if success:
                chosen = max(success, key=lambda x: int(x["id"]))
                verified_run_jobs(repo, chosen["id"], token, api=api)
                print(f"PASS_EXACT_BROWSER: sha={sha} run={chosen['id']}", flush=True)
                return "exact", chosen["id"], None
            if all(r.get("status") == "completed" for r in candidates):
                raise BrowserProofError("FAILED_EXACT_BROWSER_REGRESSION")
        elif event == "push":
            # Never reuse if an exact-commit run is already pending/failed.
            # Only for a provisional A2 push, and only if every protected Git
            # blob and original browser matrix/workflow are identical.
            proof = reusable_proof(repo, sha, branch, token, api=api)
            if proof:
                run_id, digest = proof
                print(f"PASS_REUSED_BROWSER: target={sha} prior_run={run_id} "
                      f"protected_git_fingerprint_sha256={digest}", flush=True)
                return "fingerprint-reused", run_id, digest
            if no_exact_since is None:
                no_exact_since = now()
            if now() - no_exact_since >= 100:
                raise BrowserProofError("NO_EXACT_OR_FINGERPRINT_MATCHED_BROWSER_PROOF")
        if now() >= deadline:
            raise BrowserProofError("BROWSER_GATE_TIMEOUT_NATIVE_MAC_NOT_ALLOCATED")
        print(f"WAIT_BROWSER_PROOF: sha={sha} native Mac not allocated", flush=True)
        sleep(min(poll_seconds, max(0, deadline - now())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-wait-seconds", type=int, default=2700)
    args = parser.parse_args()
    if not 120 <= args.max_wait_seconds <= 7200:
        raise BrowserProofError("INVALID_GATE_WAIT_BOUND")
    await_proof(
        os.environ.get("GITHUB_REPOSITORY", ""),
        os.environ.get("GITHUB_SHA", ""),
        os.environ.get("GITHUB_REF_NAME", ""),
        os.environ.get("GALLERY_A2_CI_GATE_TOKEN", ""),
        event=os.environ.get("GITHUB_EVENT_NAME", ""),
        max_wait_seconds=args.max_wait_seconds,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL_CLOSED_BROWSER_PROOF: " + str(exc), file=sys.stderr, flush=True)
        sys.exit(1)
