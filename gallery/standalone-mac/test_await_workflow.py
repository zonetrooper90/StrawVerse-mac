#!/usr/bin/env python3
"""Negative and success tests for exact-commit native A2 CI ordering."""
import importlib.util
import pathlib
import unittest

PATH = pathlib.Path(__file__).with_name("await-workflow.py")
SPEC = importlib.util.spec_from_file_location("gallery_a2_ci_gate", PATH)
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)
SHA = "a" * 40
BRANCH = "gallery/development-clean"


def run(run_id=123, sha=SHA, branch=BRANCH, status="completed",
        conclusion="success", event="push"):
    return {"id": run_id, "head_sha": sha, "head_branch": branch,
            "status": status, "conclusion": conclusion, "event": event}


class NativeWorkflowGateTests(unittest.TestCase):
    def test_exact_success_only(self):
        self.assertEqual(GATE.evaluate([run()], SHA, BRANCH), 123)
        self.assertIsNone(GATE.evaluate([run(sha="b" * 40)], SHA, BRANCH))
        self.assertIsNone(GATE.evaluate([run(branch="main")], SHA, BRANCH))
        self.assertIsNone(GATE.evaluate([run(event="pull_request")], SHA, BRANCH))
        self.assertEqual(GATE.evaluate([run(123), run(124)], SHA, BRANCH), 124)

    def test_fail_closed_on_cancel_failure_timeout(self):
        for result in ("cancelled", "failure", "timed_out", "skipped"):
            with self.subTest(result=result), self.assertRaises(GATE.GateFailure):
                GATE.evaluate([run(conclusion=result)], SHA, BRANCH)

    def test_no_pass_on_queued_or_running(self):
        self.assertIsNone(GATE.evaluate([run(status="queued", conclusion=None)],
                                        SHA, BRANCH))
        self.assertIsNone(GATE.evaluate([run(status="in_progress", conclusion=None)],
                                        SHA, BRANCH))

    def test_wait_for_only_matching_pass(self):
        samples = [[run(sha="b" * 40)],
                   [run(status="in_progress", conclusion=None)],
                   [run(sha="b" * 40), run(run_id=456)]]
        calls = []
        clock = [0]

        def fetch(*args):
            calls.append(args)
            return samples[min(len(calls) - 1, len(samples) - 1)]

        def sleep(seconds):
            clock[0] += seconds

        actual = GATE.await_gate("owner/repo", "gallery-transition-ui.yml",
                                 SHA, BRANCH, "token", max_wait_seconds=120,
                                 poll_seconds=20, fetch=fetch,
                                 now=lambda: clock[0], sleep=sleep)
        self.assertEqual(actual, 456)
        self.assertEqual(len(calls), 3)
        self.assertEqual(clock[0], 40)

    def test_absence_times_out_fail_closed(self):
        clock = [0]

        def sleep(seconds):
            clock[0] += seconds

        with self.assertRaisesRegex(GATE.GateFailure, "GATE_TIMEOUT"):
            GATE.await_gate("owner/repo", "gallery-standalone-mac.yml",
                            SHA, BRANCH, "token", max_wait_seconds=40,
                            poll_seconds=20, fetch=lambda *args: [],
                            now=lambda: clock[0], sleep=sleep)
        self.assertEqual(clock[0], 40)


if __name__ == "__main__":
    unittest.main()
