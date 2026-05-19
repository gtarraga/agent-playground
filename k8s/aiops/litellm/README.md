# LiteLLM

Namespace: `litellm`

Bare-bones LiteLLM proxy exposed at `http://litellm.local`.

## Dependencies

Uses existing infra PostgreSQL:

- Service: `postgres.postgres.svc.cluster.local:5432`
- Database: `postgres`
- User/password: local dev values from `k8s/infra/postgres/secret.yaml`

No new Redis, object storage, or ClickHouse dependency.

## Install

```bash
kubectl apply -k k8s/infra/postgres
kubectl apply -k k8s/aiops/litellm
```

Set real provider key before use:

```bash
kubectl -n litellm create secret generic litellm-secret \
  --from-literal=LITELLM_MASTER_KEY='sk-change-me' \
  --from-literal=LITELLM_SALT_KEY='change-me' \
  --from-literal=DATABASE_URL='postgresql://postgres:postgres@postgres.postgres.svc.cluster.local:5432/postgres' \
  --from-literal=GEMINI_API_KEY='<key>' \
  --dry-run=client -o yaml | kubectl apply -f -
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
curl http://litellm.local/v1/models -H 'Authorization: Bearer sk-local-litellm'
```

## Mermaid

```mermaid
graph LR
  User[Local user] -->|HTTP litellm.local| Ingress[nginx Ingress]
  Ingress --> Service[Service litellm:4000]
  Service --> Pod[LiteLLM proxy pod]
  Pod -->|DATABASE_URL| Postgres[(PostgreSQL infra)]
  Pod -->|provider API key| Provider[LLM provider]
```
