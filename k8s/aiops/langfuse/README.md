# Langfuse

Namespace: `langfuse`

Deployed with official Langfuse Helm chart, configured to use existing infra dependencies:

- PostgreSQL: `postgres.postgres.svc.cluster.local:5432`, databases `langfuse` and `langfuse_shadow`
- MinIO/S3: `minio.minio.svc.cluster.local:9000`, bucket `langfuse`
- ClickHouse: `clickhouse.clickhouse.svc.cluster.local:8123` / `:9000`
- Redis: `redis.redis.svc.cluster.local:6379`

## Apply namespace

```bash
kubectl apply -k k8s/aiops/langfuse
```

## Prepare external dependencies

Create Langfuse Postgres databases:

```bash
kubectl exec -n postgres postgres-0 -- createdb -U postgres langfuse
kubectl exec -n postgres postgres-0 -- createdb -U postgres langfuse_shadow
```

Create MinIO bucket:

```bash
kubectl -n minio run minio-mc-create-langfuse-bucket --rm -i --restart=Never --image=minio/mc --command -- \
  sh -c 'mc alias set local http://minio.minio.svc.cluster.local:9000 minioadmin minioadmin && mc mb --ignore-existing local/langfuse'
```

## Install / upgrade

```bash
helm repo add langfuse https://langfuse.github.io/langfuse-k8s
helm repo update
helm upgrade --install langfuse langfuse/langfuse -n langfuse -f k8s/aiops/langfuse/values.yaml
```

## Access UI

```bash
kubectl -n langfuse port-forward svc/langfuse-web 3000:3000
```

Open: <http://localhost:3000>

## Uninstall

```bash
helm uninstall langfuse -n langfuse
kubectl delete -k k8s/aiops/langfuse
```
