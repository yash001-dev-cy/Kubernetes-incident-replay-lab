import argparse
from datetime import datetime
import json
from pathlib import Path

alerts = []
events = []
timeline = []
parser = argparse.ArgumentParser()
parser.add_argument("log_file", nargs="?", type=Path, default=Path("artifacts/audit.jsonl"))
parser.add_argument("--report", type=Path)
parser.add_argument("--expected-actor", default="kubernetes-admin")
args = parser.parse_args()
log_path = args.log_file
with log_path.open(encoding="utf-8") as audit_log:
    for line in audit_log:
        if line.strip():
            events.append(json.loads(line))
stage_order = {
    "RequestReceived": 0,
    "ResponseStarted": 1,
    "ResponseComplete": 2,
    "Panic": 2,
}

records_by_id = {}

for event in events:
    audit_id = event["auditID"]
    previous = records_by_id.get(audit_id)
    current_stage = stage_order.get(event.get("stage"), -1)

    if previous is None or current_stage > stage_order.get(previous.get("stage"), -1):
        records_by_id[audit_id] = event

events = list(records_by_id.values())
events.sort(key=lambda event: datetime.fromisoformat(event["requestReceivedTimestamp"]))

for event in events:
    timestamp = event["requestReceivedTimestamp"]
    audit_id = event["auditID"]
    username = event["user"]["username"]
    verb = event["verb"]
    resource = event.get("objectRef", {}).get("resource", "unknown")
    status = event.get("responseStatus", {}).get("code", "unknown")
    target = event.get("objectRef", {})
    timeline.append({
        "timestamp": timestamp,
        "audit_id": audit_id,
        "username": username,
        "verb": verb,
        "namespace": target.get("namespace"),
        "resource": resource,
        "subresource": target.get("subresource"),
        "response_code": status,
    })

    if (
        target.get("namespace") == "replay-lab"
        and resource == "pods"
        and target.get("subresource") == "exec"
        and username != args.expected_actor
    ):
        alerts.append(f"Unexpected pod exec request | {username} | {audit_id}")

    if (
        target.get("namespace") == "replay-lab"
        and target.get("apiGroup") == "rbac.authorization.k8s.io"
        and resource == "rolebindings"
        and verb in {"create", "update", "patch", "delete", "deletecollection"}
        and username != args.expected_actor
    ):
        alerts.append(f"Unexpected RoleBinding change request | {username} | {audit_id}")
    print(f"{timestamp} | {audit_id} | {username} | {verb} | {resource} | {status}")
print(f"\nAlerts: {len(alerts)}")
for alert in alerts:
    print(alert)
if args.report:
    report = {"timeline": timeline, "alerts": alerts}
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved report to {args.report}")