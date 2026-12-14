# Monitoring & Observability Guide

## Local Stack Endpoints
| Component | Local URL | Purpose |
|---|---|---|
| Prometheus | `http://localhost:9092` | Metrics scraping & alert rule evaluation |
| Grafana | `http://localhost:3002` | Pre-provisioned dashboards (`admin` / `sentinel_grafana_local`) |
| Alertmanager | `http://localhost:9093` | Alert grouping & webhook routing to Sentinel Gateway |

## Provisioned Grafana Dashboards (`monitoring/grafana/dashboards/`)
1. **01 - Sentinel Service Health**: Availability %, Gateway request rate, downstream error rate, p50/p95/p99 latency.
2. **02 - Sentinel Pipeline Flow**: SQS queue depth, DLQ count, producer vs. consumer throughput, worker processing latency.
3. **03 - Sentinel ML & AI Triage Health**: Brain inference latency, anomaly rate by severity, model errors, drift score, AI triage requests & secret redactions.
4. **04 - Sentinel Kubernetes & EKS**: Pod CPU/memory, pod restarts, HPA replicas, pending pods (populated via kube-state-metrics/cAdvisor in EKS).
5. **05 - Sentinel DORA Engineering Metrics**: Deployment frequency, change failure rate, MTTR, median lead time.

## Alert Rules (`monitoring/prometheus/alerts/sentinel_alerts.yml`)
- `SentinelServiceDown`: Target unreachable > 1m
- `GatewayHighErrorRate`: Downstream error rate > 0.05/s
- `GatewayHighP99Latency`: p99 latency > 1.0s
- `SqsQueueBacklogHigh`: SQS visible messages > 100
- `SqsDlqNonEmpty`: Any message enters SQS DLQ
- `BrainModelDriftHigh`: Drift score > 0.75
