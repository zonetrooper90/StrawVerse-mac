#!/usr/bin/env python3
"""Read-only, fail-closed exact-commit gating before A2 native macOS runner allocation.

Run the unchanged original Gallery browser workflow first, then the actual
A2 macOS Electron workflow, then the packaged macOS DMG workflow. This helper
only reads GitHub Actions status: it never dispatches, retries, or publishes.
"""
import argparse
import json
import os
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

WORKFLOWS = frozenset({"gallery-transition-ui.yml", "gallery-standalone-mac.yml"})
EVENTS = frozenset({"push", "workflow_dispatch"})


class GateFailure(RuntimeError):
    pass


def matching_runs(runs, sha, branch):
    return [r for r in runs if r.get("head_sha") == sha
            and r.get("head_branch") == branch and r.get("event") in EVENTS]


def evaluate(runs, sha, branch):
    """Return exact successful run ID, None while pending; fail on final failures."""
    matches = matching_runs(runs, sha, branch)
    passed = [r for r in matches
              if r.get("status") == "completed" and r.get("conclusion") == "success"]
    if passed:
        return max(passed, key=lambda r: int(r["id"]))["id"]
    if not matches or any(r.get("status") != "completed" for r in matches):
        return None
    raise GateFailure("ALL_EXACT_RUNS_FAILED: " +
                      json.dumps([{"id": r.get("id"), "conclusion": r.get("conclusion")}
                                  for r in matches], sort_keys=True))


def fetch_runs(repo, workflow, sha, branch, token):
    if workflow not in WORKFLOWS:
        raise GateFailure("UNKNOWN_WORKFLOW_GATE")
    if not re.fullmatch(r"[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+", repo):
        raise GateFailure("INVALID_REPOSITORY")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise GateFailure("INVALID_EXACT_SHA")
    if branch != "gallery/development-clean":
        raise GateFailure("WRONG_GALLERY_BRANCH")
    if not token:
        raise GateFailure("GITHUB_READ_TOKEN_MISSING")
    query = urlencode({"head_sha": sha, "branch": branch, "per_page": 100})
    url = f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/runs?{query}"
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "gallery-a2-exact-commit-gate",
    })
    with urlopen(request, timeout=20) as response:
        data = json.load(response)
    if not isinstance(data, dict) or not isinstance(data.get("workflow_runs"), list):
        raise GateFailure("INVALID_WORKFLOW_RUNS_RESPONSE")
    if data.get("total_count", 0) > 100:
        raise GateFailure("TOO_MANY_MATCHING_RUNS_TO_PROVE_EXACT_GATE")
    return data["workflow_runs"]


def await_gate(repo, workflow, sha, branch, token, max_wait_seconds=3000,
               poll_seconds=20, fetch=fetch_runs, now=time.monotonic,
               sleep=time.sleep):
    deadline = now() + max_wait_seconds
    while True:
        candidates = fetch(repo, workflow, sha, branch, token)
        passed = evaluate(candidates, sha, branch)
        if passed is not None:
            print(f"PASS_GATE: {workflow} exact={sha} branch={branch} run={passed}", flush=True)
            return passed
        if now() >= deadline:
            raise GateFailure(f"EXACT_WORKFLOW_GATE_TIMEOUT: workflow={workflow} "
                              f"sha={sha}; do not allocate native macOS")
        print(f"WAIT_GATE: {workflow} exact={sha}; native job not allocated", flush=True)
        sleep(min(poll_seconds, max(0, deadline - now())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workflow", required=True, choices=sorted(WORKFLOWS))
    parser.add_argument("--max-wait-seconds", type=int, default=3000)
    args = parser.parse_args()
    if args.max_wait_seconds < 20 or args.max_wait_seconds > 7200:
        raise GateFailure("INVALID_GATE_WAIT_BOUND")
    await_gate(
        os.environ.get("GITHUB_REPOSITORY", ""),
        args.workflow,
        os.environ.get("GITHUB_SHA", ""),
        os.environ.get("GITHUB_REF_NAME", ""),
        os.environ.get("GALLERY_A2_CI_GATE_TOKEN", ""),
        max_wait_seconds=args.max_wait_seconds,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("FAIL_CLOSED_A2_GATE: " + str(error), file=sys.stderr, flush=True)
        sys.exit(1)
