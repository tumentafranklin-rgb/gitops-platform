# GitOps Platform

A small borrower verification API running on Kubernetes. Argo CD deploys it from Git, and Prometheus measures whether it meets its reliability goal.

This is a personal learning project. It uses made-up data and runs on a local cluster.

## How it works

```mermaid
flowchart LR
    Dev[Push to GitHub] --> Repo[Git repository]
    Argo[Argo CD] -->|reads| Repo
    Argo -->|deploys| App[Verification API, 3 pods]
    Argo -->|deploys| Mon[Prometheus and Grafana]
    Mon -->|reads metrics every 15s| App
    Mon --> Alert[SLO alert]
```

![Argo CD showing the app and its pods](docs/argocd.png)

## What I tested

| Test | Result |
|---|---|
| Scaled the app to 5 pods by hand | Argo CD put it back to 2 within 20 seconds |
| Released a version where 30% of checks fail | The alert fired while Argo CD still showed Healthy |
| Rolled back with `git revert` | Committed 6 minutes 21 seconds after the bad release |
| Restarted every pod under constant traffic | Failures went from more than 20 to 0 of 6,916 after a fix |

Read the full story in the [incident report](docs/incident.md).

![Requests per second during the incident](docs/incident.png)

## Reliability goal

**99.5% of borrower checks succeed.** The alert fires when more than 7.2% of checks fail over 5 minutes, and it lasts for one minute. That is 14.4 times faster than the error budget allows.

## Security choices

- The app runs as a non-root user with a read-only file system and no extra Linux permissions.
- The app has no Kubernetes access token.
- The Grafana password is created inside the cluster and is not stored in Git.
- Argo CD pulls from Git, so no cluster password is needed outside the cluster.

## Problems I solved

- **Grafana made a new password on every render.** This would keep Argo CD out of sync, so I used an existing secret.
- **Pods closed too early during updates.** A `preStop` delay lets them keep answering while traffic moves away.
- **A rule check passed with 0 rules.** The file name had a typo, so nothing was tested. Now I check the count, not only the word SUCCESS.

## Run it yourself

You need Docker, kind, kubectl and Helm.

```bash
kind create cluster --config cluster.yaml --wait 3m
docker build -t verification-api:1.0 .
kind load docker-image verification-api:1.0 --name gitops

kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
kubectl wait -n argocd --for=condition=Ready pods --all --timeout=5m

kubectl create namespace monitoring
kubectl create secret generic grafana-admin -n monitoring \
  --from-literal=admin-user=admin \
  --from-literal=admin-password="$(openssl rand -hex 16)"
kubectl apply -f argocd/monitoring.yaml
```

Wait until `monitoring` is Healthy, then deploy the app:

```bash
kubectl apply -f argocd/verification.yaml
```

## Limits

- It runs on one computer, not in the cloud.
- The image is built and loaded by hand. A CI pipeline and an image registry would come next.
- Alerts show in Prometheus but are not sent to anyone yet.

I built this with an AI assistant as a guide, running and checking each step myself.