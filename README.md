# Local AIOps Platform Lab

Local Kubernetes workspace for testing platform architecture before asking infra team to deploy anything.

Goal: learn how services connect, what permissions are needed, and how new tools deploy, without blocking on shared infra.

## Scope

This repo targets a laptop-local Kubernetes cluster. Secrets are intentionally low ceremony: checked-in dev credentials are acceptable here because cluster is local and disposable.

Do not reuse these credentials in shared, cloud, staging, or production clusters.

## Layers

```text
k8s/infra/   # base Kubernetes dependencies used by tools and apps
k8s/aiops/   # platform / AIOps Kubernetes tools that depend on infra
k8s/apps/    # Kubernetes manifests for apps
apps/        # app source code
```

Dependency direction:

```text
k8s/apps -> k8s/aiops -> k8s/infra
k8s/apps --------------> k8s/infra  # allowed when app directly needs postgres/redis/s3/etc.
```

## Base infra dependencies

Each deployment gets its own namespace so permissions, network policy, resource limits, and cleanup stay isolated.

Each deployment should split Kubernetes manifests across multiple focused files instead of one large manifest. Keep namespace, config, secrets, storage, services, workloads, and optional ingress separate where practical.

| Service | Namespace | Purpose | Notes |
| --- | --- | --- | --- |
| PostgreSQL | `postgres` | Relational database | Shared dev DB for tools/apps |
| MinIO | `minio` | S3-compatible object storage | Local bucket testing |
| ClickHouse | `clickhouse` | Analytics/event database | For logs, events, metrics experiments |
| ClickHouse UI | `clickhouse-ui` | Browser UI for ClickHouse | Separate namespace so UI permissions stay explicit |
| Redis | `redis` | Cache / queue / ephemeral state | Shared local Redis |

## Proposed repo structure

```text
.
├── README.md
├── k8s/
│   ├── infra/
│   │   ├── README.md
│   │   ├── kustomization.yaml       # apply all infra deps
│   │   ├── postgres/
│   │   │   ├── kustomization.yaml   # apply postgres only
│   │   │   ├── namespace.yaml
│   │   │   ├── secret.yaml          # local-only credentials
│   │   │   ├── configmap.yaml       # non-secret config
│   │   │   ├── pvc.yaml             # storage, when needed
│   │   │   ├── service.yaml         # cluster service
│   │   │   ├── statefulset.yaml     # or deployment.yaml
│   │   │   ├── values.yaml          # optional, if Helm is used
│   │   │   └── README.md
│   │   ├── minio/
│   │   ├── clickhouse/
│   │   ├── clickhouse-ui/
│   │   └── redis/
│   ├── aiops/
│   │   └── README.md
│   ├── apps/
│   │   └── README.md
│   └── docs/
│       └── local-access.md
└── apps/
    └── langgraph-demo/
```

Every deployment folder should follow same split-manifest pattern.

## Deployment approach

Recommended starting point: explicit Kubernetes manifests split into multiple files per deployment, grouped with Kustomize.

Use `kustomization.yaml` in each deployment folder so one command applies that deployment. Use parent `kustomization.yaml` files to apply whole layers like `k8s/infra/`.

Add Helm `values.yaml` only when a chart is useful and still commit local override values.

Why split manifests + Kustomize first:

- Permissions and resources are easier to inspect.
- Service wiring is easier to understand.
- Storage, config, secrets, and workloads can change independently.
- Infra team can review each Kubernetes object clearly.
- `kubectl apply -k <folder>` gives easy apply without hiding resources behind templates.

Helm is still allowed where it saves time, but local manifests should remain understandable and reviewable.

Possible later upgrade path:

- Add `Makefile` for common commands.
- Add `scripts/` for cluster bootstrap and port-forward helpers.
- Add `base/` and `overlays/local/` if Kustomize needs environment-specific variants.
- Add GitOps layout later if testing Argo CD / Flux.

## Local cluster options

Use one:

- `kind`: best disposable local cluster; easy reset.
- `k3d`: good lightweight local cluster with k3s.
- Docker Desktop Kubernetes: convenient if already enabled.

Current repo should stay cluster-runtime neutral where possible.

## Naming conventions

- One folder per deployable unit.
- Folder name should match namespace unless strong reason not to.
- Namespace manifests live with component.
- Each deployment gets its own namespace.
- Manifests split by concern: `namespace.yaml`, `secret.yaml`, `configmap.yaml`, `pvc.yaml`, `service.yaml`, `deployment.yaml` or `statefulset.yaml`.
- Each deployment folder includes `kustomization.yaml` listing its manifests.
- Parent folders may include `kustomization.yaml` to apply whole layers.
- `values.yaml` contains local-only credentials and resources when Helm is used.
- Component README explains access, ports, default users, and connection strings.

## Expected local access pattern

HTTP services are exposed through local ingress so they can be opened with stable local hostnames. See `k8s/docs/local-access.md`.

Non-HTTP services should stay internal to cluster by default. Use `kubectl port-forward` or explicit TCP exposure only when needed.

Use `kubectl apply -k` for deployment.

Apply examples:

```bash
kubectl apply -k k8s/infra/postgres
kubectl apply -k k8s/infra/minio
kubectl apply -k k8s/infra/clickhouse
kubectl apply -k k8s/infra/clickhouse-ui
kubectl apply -k k8s/infra/redis

# Or all infra at once:
kubectl apply -k k8s/infra
```

Port-forward examples:

Examples:

```bash
kubectl -n postgres port-forward svc/postgres 5432:5432
kubectl -n minio port-forward svc/minio 9000:9000
kubectl -n minio port-forward svc/minio-console 9001:9001
kubectl -n clickhouse port-forward svc/clickhouse 8123:8123
kubectl -n clickhouse-ui port-forward svc/clickhouse-ui 3488:3488
kubectl -n redis port-forward svc/redis 6379:6379
```

Service names may change based on chosen Helm charts.

## Default local credentials

Use boring, obvious dev credentials unless chart requirements force otherwise.

Suggested defaults:

| Service | User | Password / Key |
| --- | --- | --- |
| PostgreSQL | `postgres` | `postgres` |
| MinIO | `minioadmin` | `minioadmin` |
| ClickHouse | `default` | `clickhouse` |
| Redis | n/a | `redis` |

## First implementation milestone

1. Pick local Kubernetes runtime (`kind` recommended).
2. Add one namespace per deployment.
3. Add split manifests per deployment.
4. Add `kustomization.yaml` per deployment and parent layer.
5. Add Helm `values.yaml` only where a chart is chosen.
6. Add install/uninstall commands to `k8s/infra/README.md`.
7. Verify port-forward access for each service.
8. Add first AIOps tool under `k8s/aiops/` that consumes one or more infra services.

## Non-goals for now

- Production-grade secret management.
- HA databases.
- Cloud object storage.
- TLS everywhere.
- Ingress as default path.
- Strict network policies before connectivity model is understood.

These can be added once experiments reveal what matters.
