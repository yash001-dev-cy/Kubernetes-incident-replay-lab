# Kubernetes Incident Replay Lab

This lab uses Kubernetes API audit logs to reconstruct activity and link detection alerts to their original audit IDs.

The demo runs on Windows PowerShell with Python 3.11 or newer. The synthetic replay uses the Python standard library and works with Docker closed.

## Run the demo

Run each command from the repository root.

```powershell
python .\my-demo\inspect_audit.py .\fixtures\routine.jsonl --expected-actor lab-admin
python .\my-demo\inspect_audit.py .\fixtures\unexpected.jsonl
python .\my-demo\inspect_audit.py .\fixtures\incomplete.jsonl
```

| Synthetic case | Timeline entries | Alerts | Evidence to verify |
| --- | ---: | ---: | --- |
| Routine | 2 | 0 | The expected actor's RoleBinding creation returned HTTP 201. |
| Unexpected | 2 | 2 | Two pod exec audit stages share one audit ID and produce one alert. The RoleBinding patch returned HTTP 403. |
| Incomplete | 1 | 1 | The pod exec request is visible. Its response code and outcome are unknown. |

The CLI keeps the furthest audit stage for each request and sorts events by request time. It flags pod exec and RoleBinding change requests made by unexpected actors in `replay-lab`. An alert records a request for investigation. Use its audit ID and response code to establish what the log supports.

## Reproduce the manual AI triage

```powershell
New-Item -ItemType Directory -Force .\artifacts | Out-Null
python .\my-demo\inspect_audit.py .\fixtures\unexpected.jsonl --report .\artifacts\triage-report.json
Get-Content -Raw .\artifacts\triage-report.json
```

Paste the synthetic JSON into an AI chat with this prompt:

> Summarize this Kubernetes audit report for a SOC analyst. For each alert, state who made the request, what they requested, and what outcome the report supports. Cite the full audit_id for each alert. Use only the supplied report. Mark missing details as unknown.

The combined case passed all three manual checks. The summary identified the actor and cited both full IDs, reported the RoleBinding denial (403), and reported the pod exec response (101) while leaving the command and execution outcome unknown. The incomplete-case summary preserved the unknown outcome. The routine-case summary correctly reported zero alerts. Model responses can vary across runs.

## Set up the live lab

Install [Docker Desktop with WSL 2](https://docs.docker.com/desktop/features/wsl/), [kind](https://kind.sigs.k8s.io/docs/user/quick-start/), and [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/). The hands-on setup used kind v0.33.0 and Kubernetes v1.37.0. Start Docker Desktop in Linux-container mode, then run the following from the repository root:

```powershell
kind create cluster --config .\kind.yaml --wait 120s
kubectl --context kind-my-replay-lab get nodes
docker build -t my-replay-demo:local .
kind load docker-image my-replay-demo:local --name my-replay-lab
kubectl --context kind-my-replay-lab create namespace replay-lab
kubectl --context kind-my-replay-lab -n replay-lab create deployment demo --image=my-replay-demo:local
kubectl --context kind-my-replay-lab -n replay-lab rollout status deployment/demo --timeout=90s
kubectl --context kind-my-replay-lab -n replay-lab get pods
```

Export the API audit log and replay it locally:

```powershell
New-Item -ItemType Directory -Force .\artifacts | Out-Null
docker cp my-replay-lab-control-plane:/var/log/replay-audit/audit.jsonl .\artifacts\audit.jsonl
python .\my-demo\inspect_audit.py
```

The pod listing should appear as a `list` request in the timeline. Keep generated reports and live logs in the Git-ignored `artifacts/` directory. When you no longer need the lab, `kind delete cluster --name my-replay-lab` deletes the cluster and its in-cluster log.

## Build progress

| Milestone | Status | Evidence or work remaining |
| --- | --- | --- |
| Local Kubernetes lab and audit capture | Complete | Built and ran an HTML app in Docker, deployed it to the `my-replay-lab` kind cluster, and exported a real API audit event. |
| Python replay and detection | Complete | Grouped audit stages by ID. Verified 0 alerts on each routine log, 2 on the combined synthetic case, and 1 on the incomplete case. |
| AI-assisted triage and evaluation | Complete (manual demo) | Checked summaries for combined, incomplete, and routine cases in the project chat. The model cited evidence, preserved unknowns, and reported zero alerts for the corrected routine case. |
| GitHub portfolio and CV | In progress | Documented the hands-on build and verified the synthetic demo from a clean copy of the release files. GitHub publication and the CV link are pending. |

### 23 November 2026

- Verified Docker on Windows with WSL 2 and deployed a custom Docker image to a local kind cluster.
- Enabled Kubernetes API audit logging and verified the deployed application pod was running in the `replay-lab` namespace.
- Ran `kubectl get pods` and confirmed the audit event recorded a successful pod-list request with HTTP status 200.
- Exported the raw audit log to `artifacts/audit.jsonl` for local analysis. That directory is excluded from Git.

### 24 November 2026

- Wrote and ran `my-demo/inspect_audit.py` against the exported Kubernetes log. Verified the last event printed `kubernetes-admin | list | pods | 200`.
- Extended the reader to print a timestamped row for every record. Confirmed the final record appears once after removing the original single-record code.
- Sorted five real Kubernetes audit events by request time and verified that each timeline row includes its audit ID.
- Added the unexpected pod exec rule and verified that it produced zero alerts on the five routine audit events.
- Added an optional audit-log path and confirmed that the incomplete synthetic case produced one pod exec alert.
- Tested the RoleBinding rule on the combined synthetic case. Confirmed that both rules fired and that two pod exec alerts shared one audit ID.
- Grouped audit stages by audit ID and verified all three alert counts. The denied RoleBinding request retained HTTP 403, and the incomplete pod exec request retained an unknown outcome.

### 25 November 2026

- Added the optional `--report` flag to the hands-on replay script. Verified that the combined synthetic case exports two timeline entries and two alerts, including the RoleBinding response code of 403.
- Ran an initial AI triage check in the project chat. The summary passed three checks: it cited both full audit IDs and identified the actor, reported the RoleBinding denial (403), and reported the pod exec response (101) while leaving the command and execution outcome unknown.
- Ran the incomplete-case prompt in the project chat using the terminal screenshot. The summary cited the audit ID, identified the actor and request, and left the outcome unknown. The screenshot omitted the namespace, so that part of the original rubric could not be scored.
- The routine fixture exposed a configuration bug: the script accepted `--expected-actor lab-admin`, but both rules still compared the username with the hard-coded default. The model correctly summarized the alert produced by the script.
- Updated both rules to use the configured expected actor. Verified that the synthetic routine report contains two events and zero alerts, and the AI summary correctly reported zero alerts. Reran all four replay cases after the fix.

### Release preparation

- Prepared the GitHub quick start and reran all three synthetic cases in a clean directory containing only the proposed release files. Verified the timeline entry counts, alert counts, and JSON output.

**Next step** — Publish the release files to GitHub, verify the public link, and add it to the CV entry.

**CV bullets for the completed milestones**

- Built a local Kubernetes security lab using Docker and kind, configured Kubernetes API audit logging, and captured and verified real API activity for offline analysis.
- Developed a Python CLI that reconstructs Kubernetes audit timelines, deduplicates records by audit ID, and applies two detection rules. Evaluated AI-assisted triage manually across three synthetic scenarios.


