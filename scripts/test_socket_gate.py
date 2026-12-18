"""Fail-closed contract tests for Socket scan receipts."""
import unittest
from subprocess import CompletedProcess
from unittest.mock import patch

from socket_gate import failure_reason, scan_options, validate


def receipts():
    report = {"ok": True, "data": {"healthy": True, "scanId": "test-scan"}}
    packages = [
        {"type": kind, "name": "fixture", "version": "1.0", "alerts": []}
        for kind in ("npm", "pypi")
    ]
    return report, {"ok": True, "data": packages}


class SocketGateTests(unittest.TestCase):
    def test_explicit_org_for_fresh_runner(self):
        with patch.dict("os.environ", {"SOCKET_ORG": "fixture-org"}, clear=True):
            self.assertEqual(scan_options()[-2:], ["--org", "fixture-org"])

    def test_missing_org_fails_closed(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(ValueError):
                scan_options()

    def test_failure_reason_does_not_echo_output(self):
        result = CompletedProcess([], 1, "403 with sensitive details", "")
        self.assertEqual(failure_reason(result), "permission")

    def test_valid_receipts(self):
        self.assertEqual(validate(*receipts())["packages"], 2)

    def test_empty_scan(self):
        report, raw = receipts()
        raw["data"] = []
        with self.assertRaises(ValueError):
            validate(report, raw)

    def test_missing_ecosystem(self):
        report, raw = receipts()
        raw["data"].pop()
        with self.assertRaises(ValueError):
            validate(report, raw)

    def test_unhealthy_policy(self):
        report, raw = receipts()
        report["data"]["healthy"] = False
        with self.assertRaises(ValueError):
            validate(report, raw)

    def test_malformed_responses(self):
        for bad in ({}, {"ok": False}, {"ok": True, "data": None}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate(bad, receipts()[1])
                with self.assertRaises(ValueError):
                    validate(receipts()[0], bad)

    def test_alert_actions(self):
        for action in ("error", "warn", "unexpected", None):
            report, raw = receipts()
            raw["data"][0]["alerts"] = [{"type": "fixture", "action": action}]
            with self.subTest(action=action):
                with self.assertRaises(ValueError):
                    validate(report, raw)

    def test_ignored_alerts_remain_visible(self):
        report, raw = receipts()
        raw["data"][0]["alerts"] = [{"type": "usesEval", "action": "ignore"}]
        self.assertEqual(validate(report, raw)["actions"], {"ignore": 1})

    def test_malformed_package(self):
        for field in ("name", "version", "type", "alerts"):
            report, raw = receipts()
            del raw["data"][0][field]
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    validate(report, raw)

    def test_malformed_alert(self):
        report, raw = receipts()
        raw["data"][0]["alerts"] = [None]
        with self.assertRaises(ValueError):
            validate(report, raw)

    def test_missing_scan_id(self):
        report, raw = receipts()
        del report["data"]["scanId"]
        with self.assertRaises(ValueError):
            validate(report, raw)


if __name__ == "__main__":
    unittest.main()
