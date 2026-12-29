# fastapi-cloud-deploy

[![ci](https://github.com/MKaganUlker/fastapi-cloud-deploy/actions/workflows/ci.yml/badge.svg)](https://github.com/MKaganUlker/fastapi-cloud-deploy/actions/workflows/ci.yml)

A small FastAPI service with the full path to production around it: a container image,
Kubernetes manifests, an AWS ECS Fargate stack in Terraform, and a CI pipeline that
tests, builds and deploys it on every push.

```mermaid
flowchart LR
    P[git push] --> T[pytest on PostgreSQL]
    P --> V[terraform validate]
    T --> B[Build image]
    subgraph kind [Temporary Kubernetes cluster]
        D[(PostgreSQL)] --> J[Migration Job] --> R[2 API replicas]
        R --> S[Smoke test]
    end
    B --> D
```

The smoke test writes a note through the Service and reads it back from every pod, then again after all pods
have been replaced.

## What is in here

| Part | Where | What it does |
|---|---|---|
| Service | `app/main.py` | `/health` probe `/ready` (checks the database) and a small `/notes` API |
| Database | `app/db.py`, `migrations/` | PostgreSQL through SQLAlchemy, schema managed by Alembic |
| Tests | `tests/` | pytest against PostgreSQL in CI, SQLite locally; also checks that migrations match the models |
| Image | `Dockerfile` | Multi-stage build, non-root user, health check |
| Kubernetes | `k8s/` | Deployment with 2 replicas, probes and limits, ConfigMap, Service, HPA; PostgreSQL StatefulSet; migration Job |
| AWS | `infra/terraform/` | ECR, ECS Fargate service behind an Application Load Balancer, RDS PostgreSQL with its password in Secrets Manager, CloudWatch logs, IAM |
| CI | `.github/workflows/ci.yml` | pytest → `terraform validate` → image build → kind cluster: database, migration, deploy → smoke test |

## Design decisions

- **The service is stateless.** Notes live in PostgreSQL, so every replica returns the same data.
  CI proves it: a note written through the Service is read back from each pod, and again after
  all pods have been replaced.
- **Liveness and readiness differ.** A database outage takes pods out of the load balancer
  (`/ready`) but does not restart them (`/health`).
- **Migrations run as a Job before the rollout**, not in the app's start-up, so replicas never race.
- **No password in Git.** Kubernetes reads it from a Secret created at deploy time; in AWS, RDS
  generates it in Secrets Manager and only the task's role can read it.

## Limits

- The HPA needs metrics-server; the kind cluster in CI does not have it, so scaling is declared but not tested.
- The in-cluster PostgreSQL is a single instance without backups, meant for test clusters.

## Cost

Everything here runs for free. CI deploys to a temporary **kind** (Kubernetes in Docker)
cluster on GitHub Actions and checks the API through the Service. The Terraform stack is
**validated in CI but never applied**: running it in a real AWS account would create
billable resources (load balancer, Fargate tasks, database).

## Run locally

```bash
pip install -r requirements-dev.txt
pytest -q

export DATABASE_URL=sqlite:///local.db      # or a PostgreSQL URL
alembic upgrade head
uvicorn app.main:app --reload
```

## Deploy to AWS (optional, costs money)

```bash
cd infra/terraform
terraform init
terraform apply -var image_tag=<tag>
```

Push the image to the ECR repository from the output, then run the migration once as a
one-off task (`aws ecs run-task` with the command `alembic upgrade head`).

## How it was built

Written with AI coding agents (Claude Code).
