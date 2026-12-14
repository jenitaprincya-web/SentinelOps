# Kubernetes & Helm Deployment Guide

## Cluster Prerequisites (EKS)
Install cluster add-ons before deploying application charts:
1. **AWS Load Balancer Controller** (handles `ingressClassName: alb`)
2. **External Secrets Operator** (syncs `ExternalSecret` from AWS Secrets Manager)
3. **KEDA** (scales `sentinel-brain-worker` via `ScaledObject` on SQS depth)

## Apply Cluster Namespaces & Policies
```bash
kubectl apply -f kubernetes/namespaces/namespaces.yaml
kubectl apply -f kubernetes/policies/default-policies.yaml
```

## Lint & Validate Charts Locally
```bash
helm lint charts/gateway -f charts/gateway/values-dev.yaml
helm lint charts/gateway -f charts/gateway/values-prod.yaml
helm lint charts/brain -f charts/brain/values-dev.yaml
helm lint charts/brain -f charts/brain/values-prod.yaml
```

## Deploy via Helm
```bash
helm upgrade --install sentinel-gateway charts/gateway \
  -n sentinel-dev --create-namespace -f charts/gateway/values-dev.yaml \
  --atomic --wait --timeout 5m

helm upgrade --install sentinel-brain charts/brain \
  -n sentinel-dev --create-namespace -f charts/brain/values-dev.yaml \
  --atomic --wait --timeout 5m
```
