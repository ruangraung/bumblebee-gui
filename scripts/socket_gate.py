"""Run a discrete Socket manifest scan and require usable package coverage."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys

MANIFESTS = ("frontend/package.json", "frontend/package-lock.json", "backend/requirements.txt")


def payload(response):
    if not isinstance(response, dict):
        raise ValueError("Socket response must be an object")
    if response.get("ok") is not True:
        raise ValueError("Socket API did not report success")
    return response.get("data")


def require_string(record, field):
    value = record.get(field)
    if not isinstance(value, str):
        raise ValueError(f"Missing string: {field}")
    if not value:
        raise ValueError(f"Empty string: {field}")
    return value


def policy_receipt(report):
    policy = payload(report)
    if not isinstance(policy, dict):
        raise ValueError("Missing policy receipt")
    if policy.get("healthy") is not True:
        raise ValueError("Socket organization policy failed")
    require_string(policy, "scanId")
    return policy


def alert_action(alert):
    if not isinstance(alert, dict):
        raise ValueError("Malformed alert")
    require_string(alert, "type")
    action = alert.get("action")
    if action not in ("ignore", "monitor", "warn", "error"):
        raise ValueError("Unknown alert policy action")
    return action


def package_actions(package):
    if not isinstance(package, dict):
        raise ValueError("Malformed package record")
    for field in ("name", "version", "type"):
        require_string(package, field)
    alerts = package.get("alerts")
    if not isinstance(alerts, list):
        raise ValueError("Missing package alerts")
    return Counter(alert_action(alert) for alert in alerts)


def check_coverage(ecosystems):
    for ecosystem in ("npm", "pypi"):
        if not ecosystems[ecosystem]:
            raise ValueError(f"No {ecosystem} package coverage")


def check_actions(actions):
    for action in ("error", "warn"):
        if actions[action]:
            raise ValueError(f"Socket returned {action}-action alerts")


def validate(report, raw):
    policy = policy_receipt(report)
    packages = payload(raw)
    if not isinstance(packages, list):
        raise ValueError("Missing package records")
    actions = Counter()
    ecosystems = Counter()
    for package in packages:
        actions.update(package_actions(package))
        ecosystems[package["type"]] += 1
    check_coverage(ecosystems)
    check_actions(actions)
    return {"scan_id": policy["scanId"], "packages": len(packages),
            "ecosystems": dict(ecosystems), "actions": dict(actions)}


def invoke(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    if result.returncode:
        # Do not echo subprocess output: authentication failures can contain secrets.
        reason = failure_reason(result)
        print(f"Socket {command[2]} failed: exit={result.returncode}, category={reason}", file=sys.stderr)
        raise ValueError("Socket command failed")
    return result.stdout


def failure_reason(result):
    text = (result.stdout + result.stderr).lower()
    categories = {"quota": "quota", "403": "permission", "401": "authentication",
                  "forbidden": "permission", "organization": "organization",
                  "permission": "permission", "token": "authentication"}
    for marker, category in categories.items():
        if marker in text:
            return category
    return "unclassified"


def check_inputs():
    for manifest in MANIFESTS:
        if not Path(manifest).is_file():
            raise ValueError(f"Missing required manifest: {manifest}")
    if not os.environ.get("SOCKET_SECURITY_API_KEY"):
        raise ValueError("SOCKET_SECURITY_API_KEY is required")


def create_command(executable, common):
    return [executable, "scan", "create", *common,
                      "--repo", "bumblebee-gui", "--branch", "ci-review",
                      "--tmp", "--no-set-as-alerts-page", "--report",
                      "--report-level", "warn", *MANIFESTS]


def store_summary(output, summary):
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print("Organization policy passed; ignored/monitor alerts are not safety guarantees.")


def scan_options():
    org = require_string(os.environ, "SOCKET_ORG")
    return ["--json", "--no-banner", "--no-spinner", "--no-interactive", "--org", org]


def run_scan(executable, output):
    check_inputs()
    output.mkdir(parents=True, exist_ok=True)
    common = scan_options()
    receipt = invoke(create_command(executable, common))
    report = json.loads(receipt)
    (output / "policy.json").write_text(receipt)
    scan_id = policy_receipt(report)["scanId"]
    raw_path = output / "packages.json"
    invoke([executable, "scan", "view", *common, scan_id, str(raw_path)])
    summary = validate(report, json.loads(raw_path.read_text()))
    store_summary(output, summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", default="socket")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        run_scan(args.socket, args.output.resolve())
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Socket gate failed: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
