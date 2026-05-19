# Deployment

## Docker Compose (Production)

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## Kubernetes

Basic manifests are provided in `infra/k8s/`:

```bash
kubectl apply -f infra/k8s/namespace.yaml
kubectl apply -f infra/k8s/postgres.yaml
kubectl apply -f infra/k8s/redis.yaml
kubectl apply -f infra/k8s/api.yaml
kubectl apply -f infra/k8s/worker.yaml
kubectl apply -f infra/k8s/web.yaml
kubectl apply -f infra/k8s/ingress.yaml
```

## Environment Variables

Required:
- `ANTHROPIC_API_KEY` — For LLM features
- `JWT_SECRET` — Min 32 characters

Optional:
- `LLM_PROVIDER` — anthropic (default), openai, local
- `ARTIFACT_STORAGE` — local (default) or s3
- `SENTRY_DSN` — Error tracking
- `OTEL_ENABLED` — OpenTelemetry tracing

## Monitoring

- Prometheus metrics at `/metrics`
- Health checks at `/healthz` and `/readyz`
- Structured JSON logs via structlog
