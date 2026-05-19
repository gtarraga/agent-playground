# Infra

Base dependencies for local platform experiments.

Each deployment lives in its own namespace and folder.

Each deployment should split Kubernetes manifests into multiple focused files. Avoid giant all-in-one manifests.

Kustomize is default apply mechanism. Each deployment folder has `kustomization.yaml`; `infra/kustomization.yaml` applies all infra dependencies.

## Components

| Folder | Namespace | Service |
| --- | --- | --- |
| `postgres/` | `postgres` | PostgreSQL |
| `minio/` | `minio` | MinIO S3-compatible storage |
| `clickhouse/` | `clickhouse` | ClickHouse |
| `clickhouse-ui/` | `clickhouse-ui` | ClickHouse browser UI |
| `redis/` | `redis` | Redis |

## Planned file pattern

Each component should use:

```text
kustomization.yaml # groups manifests for `kubectl apply -k`
namespace.yaml     # Kubernetes namespace
secret.yaml        # local-only credentials
configmap.yaml     # non-secret config
pvc.yaml           # storage, when needed
service.yaml       # ClusterIP/headless service
deployment.yaml    # stateless workload, when applicable
statefulset.yaml   # stateful workload, when applicable
values.yaml        # optional Helm values for local dev
README.md          # install, uninstall, access, credentials
```

Not every deployment needs every file, but manifests should stay split by concern.

## Install order

1. Namespaces
2. Stateful backing services: PostgreSQL, MinIO, ClickHouse, Redis
3. UIs: ClickHouse UI

## Command style

Apply one deployment:

```bash
kubectl apply -k k8s/infra/postgres
```

Apply all infra:

```bash
kubectl apply -k k8s/infra
```

Delete one deployment:

```bash
kubectl delete -k k8s/infra/postgres
```

When Helm chart is chosen:

```bash
helm upgrade --install <release> <chart> -n <namespace> -f values.yaml
```

Chart names TBD during implementation.
