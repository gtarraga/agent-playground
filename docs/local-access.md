# Local access without port-forwarding

Ingress is used for HTTP services.

Installed controller:

- `ingress-nginx` namespace
- `ingress-nginx-controller` LoadBalancer service
- external IP: `192.168.139.2`

## Hostnames

Add these to `/etc/hosts`:

```text
192.168.139.2 langfuse.local
192.168.139.2 minio.local
192.168.139.2 minio-console.local
192.168.139.2 clickhouse.local
192.168.139.2 clickhouse-ui.local
```

One-liner:

```bash
sudo tee -a /etc/hosts >/dev/null <<'EOF'
192.168.139.2 langfuse.local
192.168.139.2 minio.local
192.168.139.2 minio-console.local
192.168.139.2 clickhouse.local
192.168.139.2 clickhouse-ui.local
EOF
```

## URLs

- Langfuse: <http://langfuse.local>
- MinIO API: <http://minio.local>
- MinIO console: <http://minio-console.local>
- ClickHouse HTTP: <http://clickhouse.local>
- ClickHouse UI: <http://clickhouse-ui.local>

## Notes

Ingress only handles HTTP/HTTPS.

Postgres, Redis, and ClickHouse native TCP still need either:

- `kubectl port-forward`
- `LoadBalancer` service
- `NodePort` service
- local TCP proxy

Keep them internal by default until external TCP access is needed.
