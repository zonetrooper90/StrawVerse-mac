#!/usr/bin/env python3
"""Fail-closed tests for A2 browser fingerprint reuse and exact release gates."""
import importlib.util
import pathlib
import unittest

PATH = pathlib.Path(__file__).with_name("browser-proof.py")
SPEC = importlib.util.spec_from_file_location("gallery_a2_browser_proof", PATH)
PROOF = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROOF)
SHA = "a" * 40
PRIOR = "b" * 40
BRANCH = "gallery/development-clean"


def tree(sha="1" * 40, *, mac_sha="2" * 40, doc_sha="3" * 40,
         missing=None, truncated=False):
    data = [{"path": p, "mode": "100644", "type": "blob", "sha": sha}
            for p in PROOF.MANDATORY if p != missing]
    data += [
        {"path": "gallery/src/styles/09-search.css",
         "mode": "100644", "type": "blob", "sha": sha},
        {"path": "gallery/standalone-mac/live-status.css",
         "mode": "100644", "type": "blob", "sha": mac_sha},
        {"path": "gallery/mac-local-test/main.cjs",
         "mode": "100644", "type": "blob", "sha": mac_sha},
        {"path": ".github/workflows/gallery-standalone-mac.yml",
         "mode": "100644", "type": "blob", "sha": mac_sha},
        {"path": ".github/workflows/gallery-a2-local-package.yml",
         "mode": "100644", "type": "blob", "sha": mac_sha},
        {"path": "gallery/DEVELOPMENT-STATE.md",
         "mode": "100644", "type": "blob", "sha": doc_sha},
        {"path": "gallery/src",
         "mode": "040000", "type": "tree", "sha": mac_sha},
    ]
    return {"truncated": truncated, "tree": data}


def run(sha=PRIOR, id=123, status="completed", conclusion="success",
        event="push", branch=BRANCH):
    return {"id": id, "head_sha": sha, "head_branch": branch,
            "status": status, "conclusion": conclusion, "event": event}


def jobs(*, failure=False, missing=False):
    names = sorted(PROOF.SHARDS) + [PROOF.AGGREGATE]
    if missing:
        names.pop()
    result = [{"name": n, "status": "completed", "conclusion": "success"}
              for n in names]
    if failure:
        result[0]["conclusion"] = "failure"
    return {"total_count": len(result), "jobs": result}


def fake_api(current=None, previous=None, runs=None, job_data=None,
             comparison=None, calls=None, exact_runs=None):
    if current is None:
        current = tree()
    if previous is None:
        previous = tree(mac_sha="4" * 40, doc_sha="5" * 40)
    if runs is None:
        runs = [run()]
    if job_data is None:
        job_data = jobs()
    if comparison is None:
        comparison = {"status": "ahead", "behind_by": 0,
                      "merge_base_commit": {"sha": PRIOR}}
    if calls is None:
        calls = []

    def api(repo, path, token):
        calls.append(path)
        if path == "branches/" + BRANCH:
            return {"commit": {"sha": SHA}}
        if path.startswith("actions/workflows/"):
            selected = (exact_runs if "head_sha=" in path else runs) or []
            return {"total_count": len(selected), "workflow_runs": selected}
        if path == "git/trees/" + SHA + "?recursive=1":
            return current
        if path == "git/trees/" + PRIOR + "?recursive=1":
            return previous
        if path == f"compare/{PRIOR}...{SHA}":
            return comparison
        if path.startswith("actions/runs/") and path.endswith("/jobs?per_page=100"):
            return job_data
        raise AssertionError("Unexpected GitHub API request: " + path)
    return api, calls


class BrowserReuseTests(unittest.TestCase):
    def test_strict_manifest_identical_if_only_a2_and_markdown_differ(self):
        self.assertEqual(PROOF.fingerprint(tree()), PROOF.fingerprint(
            tree(mac_sha="8" * 40, doc_sha="9" * 40)))
        self.assertNotEqual(PROOF.fingerprint(tree()),
                            PROOF.fingerprint(tree(sha="f" * 40)))
        self.assertFalse(PROOF.protected_path("gallery/standalone-mac/live-status.css"))
        self.assertFalse(PROOF.protected_path("gallery/mac-local-test/main.cjs"))
        self.assertFalse(PROOF.protected_path("gallery/APPROVED-DECISIONS.md"))
        self.assertTrue(PROOF.protected_path("gallery/src/styles/09-search.css"))
        self.assertTrue(PROOF.protected_path("gallery/Gallery-current.html"))
        self.assertTrue(PROOF.protected_path("gallery/checkpoints/current.json"))
        self.assertTrue(PROOF.protected_path(".github/workflows/gallery-transition-ui.yml"))
        self.assertTrue(PROOF.protected_path("gallery/tests/test_transitions.py"))
        self.assertTrue(PROOF.protected_path("gallery/development/active-preview.json"))

    def test_browser_workflow_and_action_are_critical_fingerprinted_inputs(self):
        for protected in (
            ".github/workflows/gallery-transition-ui.yml",
            ".github/actions/gallery-browser/action.yml",
            "gallery/Gallery-current.html",
            "gallery/Gallery-development.html",
            "gallery/checkpoints/current.json",
        ):
            with self.subTest(protected=protected):
                changed = tree()
                for entry in changed["tree"]:
                    if entry["path"] == protected:
                        entry["sha"] = "f" * 40
                        break
                self.assertNotEqual(PROOF.fingerprint(tree()),
                                    PROOF.fingerprint(changed))

    def test_fail_closed_missing_or_truncated_or_duplicate_manifest(self):
        with self.assertRaises(PROOF.BrowserProofError):
            PROOF.fingerprint(tree(truncated=True))
        with self.assertRaises(PROOF.BrowserProofError):
            PROOF.fingerprint(tree(missing="gallery/Gallery-current.html"))
        duplicate = tree()
        duplicate["tree"].append(duplicate["tree"][0].copy())
        with self.assertRaises(PROOF.BrowserProofError):
            PROOF.fingerprint(duplicate)

    def test_valid_prior_proof_reuses_only_exact_protected_fingerprint(self):
        api, calls = fake_api()
        got = PROOF.reusable_proof("owner/repo", SHA, BRANCH, "token", api)
        self.assertEqual(got, (123, PROOF.fingerprint(tree())))
        self.assertIn(f"compare/{PRIOR}...{SHA}", calls)
        self.assertTrue(any("jobs?per_page=100" in call for call in calls))

    def test_fail_closed_on_any_browser_change_or_stale_commit(self):
        api, _ = fake_api(previous=tree(sha="f" * 40))
        self.assertIsNone(PROOF.reusable_proof("owner/repo", SHA, BRANCH,
                                               "token", api))
        api, _ = fake_api(comparison={"merge_base_commit": {"sha": "c" * 40},
                                      "status": "diverged", "behind_by": 1})
        self.assertIsNone(PROOF.reusable_proof("owner/repo", SHA, BRANCH,
                                               "token", api))

    def test_fail_closed_if_reference_job_incomplete_or_failed(self):
        for bad in (jobs(failure=True), jobs(missing=True)):
            api, _ = fake_api(job_data=bad)
            with self.assertRaises(PROOF.BrowserProofError):
                PROOF.reusable_proof("owner/repo", SHA, BRANCH, "token", api)

    def test_fail_closed_wrong_branch_event_or_unverified_run(self):
        for invalid in (
            run(branch="main"), run(event="pull_request"),
            run(status="in_progress", conclusion=None),
            run(conclusion="cancelled"), run(conclusion="failure")
        ):
            api, _ = fake_api(runs=[invalid])
            self.assertIsNone(PROOF.reusable_proof("owner/repo", SHA,
                                                   BRANCH, "token", api))

    def test_completed_exact_failure_must_not_fall_back_to_old_success(self):
        api, calls = fake_api(exact_runs=[run(sha=SHA, conclusion="failure")])
        with self.assertRaisesRegex(PROOF.BrowserProofError,
                                    "FAILED_EXACT_BROWSER"):
            PROOF.await_proof("owner/repo", SHA, BRANCH, "token", api=api)
        self.assertFalse(any("git/trees/" in c for c in calls))

    def test_pending_exact_cannot_be_bypassed_by_old_success(self):
        api, calls = fake_api(exact_runs=[
            run(sha=SHA, status="in_progress", conclusion=None)])
        clock = [0]

        def sleep(s):
            clock[0] += s

        with self.assertRaisesRegex(PROOF.BrowserProofError, "GATE_TIMEOUT"):
            PROOF.await_proof("owner/repo", SHA, BRANCH, "token", api=api,
                              now=lambda: clock[0], sleep=sleep,
                              max_wait_seconds=40, poll_seconds=20)
        self.assertFalse(any("git/trees/" in c for c in calls))

    def test_manual_dispatch_never_uses_prior_browser(self):
        api, calls = fake_api()
        clock = [0]

        def sleep(s):
            clock[0] += s

        with self.assertRaises(PROOF.BrowserProofError):
            PROOF.await_proof("owner/repo", SHA, BRANCH, "token", event="workflow_dispatch",
                              api=api, now=lambda: clock[0], sleep=sleep,
                              max_wait_seconds=40, poll_seconds=20)
        self.assertFalse(any("git/trees/" in c for c in calls))

    def test_exact_and_reused_success_paths(self):
        api, _ = fake_api(exact_runs=[run(sha=SHA, id=999)])
        got = PROOF.await_proof("owner/repo", SHA, BRANCH, "token", api=api)
        self.assertEqual(got, ("exact", 999, None))
        api, _ = fake_api()
        got = PROOF.await_proof("owner/repo", SHA, BRANCH, "token", api=api)
        self.assertEqual(got[0:2], ("fingerprint-reused", 123))

    def test_no_proof_without_matching_fingerprint(self):
        api, _ = fake_api(previous=tree(sha="6" * 40))
        clock = [0]

        def sleep(s):
            clock[0] += s

        with self.assertRaisesRegex(PROOF.BrowserProofError,
                                    "NO_EXACT_OR_FINGERPRINT"):
            PROOF.await_proof("owner/repo", SHA, BRANCH, "token",
                              api=api, now=lambda: clock[0], sleep=sleep,
                              max_wait_seconds=180, poll_seconds=20)


if __name__ == "__main__":
    unittest.main()
