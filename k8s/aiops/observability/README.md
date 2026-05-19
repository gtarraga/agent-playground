# Observability

Namespace: `observability`

Local logs stack:

- Loki: log storage/query
- Promtail: cluster log collector
- Grafana: UI

Prometheus metrics are not enabled yet. Logs first because current need is crash/debug visibility.

## Install / upgrade

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
kubectl apply -k k8s/aiops/observability
helm upgrade --install loki grafana/loki-stack -n observability -f k8s/aiops/observability/values.yaml
```

## Access

Add to `/etc/hosts`:

```text
192.168.139.2 grafana.local
```

Open: <http://grafana.local>

Login:

- user: `admin`
- password: `admin`

## Useful LogQL queries

Langfuse web:

```logql
{namespace="langfuse", app="web"}
```

Langfuse worker:

```logql
{namespace="langfuse", app="worker"}
```

All Langfuse errors:

```logql
{namespace="langfuse"} |~ "(?i)(error|exception|fatal|failed|panic)"
```
