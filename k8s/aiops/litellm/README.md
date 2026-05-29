# LiteLLM

Namespace: `litellm`

Production-oriented LiteLLM proxy exposed at `http://litellm.local`.

## Dependencies

Reuses existing infra:

- PostgreSQL: `postgres.postgres.svc.cluster.local:5432` for virtual keys, teams, spend logs, config DB
- Redis: `redis.redis.svc.cluster.local:6379` for cache, routing state, shared health checks
- Observability: existing Loki/Grafana; Prometheus enabled in `k8s/aiops/observability/values.yaml`

No new MinIO or ClickHouse dependency.

## Production settings included

- 1 replica by default for local testing; manifests include rolling updates, PDB, HPA knobs
- Redis cache + simple-shuffle routing
- shared health checks across pods
- Prometheus callback + authenticated `/metrics`
- JSON logs, debug logging off
- batch DB spend writes
- connection pool cap per worker
- read-only root filesystem, non-root user, dropped Linux capabilities
- resource requests/limits
- single worker/replica default for local testing; raise replicas/workers for real prod capacity
- ingress at `litellm.local`

## Required secret changes before real use

Local checked-in secret is placeholder only. Replace before production:

```bash
kubectl -n litellm create secret generic litellm-secret \
  --from-literal=LITELLM_MASTER_KEY='sk-REPLACE_WITH_STRONG_VALUE' \
  --from-literal=LITELLM_SALT_KEY='REPLACE_WITH_STABLE_RANDOM_VALUE_DO_NOT_ROTATE' \
  --from-literal=DATABASE_URL='postgresql://postgres:postgres@postgres.postgres.svc.cluster.local:5432/postgres' \
  --from-literal=REDIS_HOST='redis.redis.svc.cluster.local' \
  --from-literal=REDIS_PORT='6379' \
  --from-literal=REDIS_PASSWORD='redis' \
  --from-literal=GEMINI_API_KEY='<provider-key>' \
  --dry-run=client -o yaml | kubectl apply -f -
```

Use external secret manager for real clusters. Do not rotate `LITELLM_SALT_KEY` after storing provider keys in DB.

## Install / upgrade

```bash
kubectl apply -k k8s/infra/postgres
kubectl apply -k k8s/infra/redis
kubectl apply -k k8s/aiops/litellm
```

Metrics stack:

```bash
helm upgrade --install loki grafana/loki-stack -n observability -f k8s/aiops/observability/values.yaml
```

## Access

Add local host entry if needed:

```text
127.0.0.1 litellm.local
```

Health:

```bash
curl http://litellm.local/health/readiness
```

OpenAI-compatible endpoint:

```bash
curl http://litellm.local/v1/models -H 'Authorization: Bearer sk-local-litellm-change-me'
```

Metrics require auth:

```bash
curl http://litellm.local/metrics -H 'Authorization: Bearer sk-local-litellm-change-me'
```

## Mermaid

```mermaid
graph LR
  User[Local user] -->|HTTP litellm.local| Ingress[nginx Ingress]
  Ingress --> Service[Service litellm:4000]
  Service --> Pods[LiteLLM proxy pods x3]
  Pods -->|DATABASE_URL| Postgres[(PostgreSQL infra)]
  Pods -->|cache + routing + shared health| Redis[(Redis infra)]
  Pods -->|/metrics| Prometheus[(Prometheus)]
  Prometheus --> Grafana[Grafana]
  Pods -->|provider API key| Provider[LLM provider]
```
