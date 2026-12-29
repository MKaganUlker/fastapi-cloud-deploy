# fastapi-cloud-deploy

A small FastAPI service with the full path to production around it: a container image,
Kubernetes manifests, an AWS ECS Fargate stack in Terraform, and a CI pipeline that
tests, builds and deploys it on every push.

## What is in here

| Part | Where | What it does |
|---|---|---|
| Service | `app/main.py` | `/health` probe and a small `/notes` API (in-memory) |
| Tests | `tests/` | pytest against the API |
| Image | `Dockerfile` | Multi-stage build, non-root user, health check |
| Kubernetes | `k8s/deployment.yaml` | Deployment with probes and limits, ConfigMap, Service, HPA |
| AWS | `infra/terraform/` | ECR, ECS Fargate service behind an Application Load Balancer, CloudWatch logs, IAM |
| CI | `.github/workflows/ci.yml` | pytest → `terraform validate` → image build → deploy to a kind cluster → smoke test |

## Cost

Everything here runs for free. CI deploys to a temporary **kind** (Kubernetes in Docker)
cluster on GitHub Actions and checks the API through the Service. The Terraform stack is
**validated in CI but never applied**: running it in a real AWS account would create
billable resources (load balancer, Fargate tasks).

## Run locally

```bash
pip install -r requirements-dev.txt
pytest -q
uvicorn app.main:app --reload
```

## Deploy to AWS (optional, costs money)

```bash
cd infra/terraform
terraform init
terraform apply -var image_tag=<tag>
```

Push the image to the ECR repository from the output first.

## How it was built

Written with AI coding agents (Claude Code).
