# LangGraph Demo K8s

Namespace: `langgraph-demo`

## Before deploy

Build local image:

```bash
docker build -t aiops/langgraph-demo:local apps/langgraph-demo
```

Create local env file from example:

```bash
cp apps/langgraph-demo/.env.example apps/langgraph-demo/.env
# edit apps/langgraph-demo/.env with real keys
```

Create Kubernetes secret from `.env`:

```bash
kubectl create namespace langgraph-demo --dry-run=client -o yaml | kubectl apply -f -
kubectl create secret generic langgraph-demo-secret \
  -n langgraph-demo \
  --from-env-file=apps/langgraph-demo/.env \
  --dry-run=client -o yaml | kubectl apply -f -
```

`secret.example.yaml` exists only as shape documentation. It is not included in `kustomization.yaml`, so `kubectl apply -k` will not overwrite live secrets.

## Deploy

```bash
kubectl apply -k k8s/apps/langgraph-demo
```

## Local URL

Add host:

```bash
echo '192.168.139.2 langgraph-demo.local' | sudo tee -a /etc/hosts
```

Open:

```text
http://langgraph-demo.local
```

API docs:

```text
http://langgraph-demo.local/docs
```

## Test

```bash
curl -X POST http://langgraph-demo.local/chat \
  -H 'content-type: application/json' \
  -d '{"message":"Say hello in one sentence"}'
```

## Inference defaults

```text
OPENAI_BASE_URL=https://opencode.ai/zen/v1
OPENAI_MODEL=minimax-m2.5-free
```

`OPENAI_API_KEY` comes from local `.env` secret.

Edit `configmap.yaml` to point at LiteLLM later.
