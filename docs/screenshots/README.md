# Sentinel Ops — Live Verification Screenshots

All screenshots in this directory were captured directly from the running local Sentinel Ops Docker Compose stack:

1. **[01-prometheus-targets.png](01-prometheus-targets.png)** — Prometheus Targets UI (`http://localhost:9092/targets`) showing all 6 scrape jobs (`sentinel-gateway`, `sentinel-brain-api`, `sentinel-brain-worker`, `sentinel-ai-triage`, `alertmanager`, `prometheus`) healthy (`1/1 up`).
2. **[02-grafana-service-health.png](02-grafana-service-health.png)** — Grafana Dashboard `01 - Sentinel Service Health` (`http://localhost:3002`) displaying 100% platform availability, Gateway request rate, error rate, and p50/p95/p99 latencies.
3. **[03-grafana-ml-health.png](03-grafana-ml-health.png)** — Grafana Dashboard `03 - Sentinel ML & AI Triage Health` showing Brain inference latencies, critical anomaly rate, feature drift (`0.302`), and AI triage request + secret redaction counts.
4. **[04-grafana-dora-metrics.png](04-grafana-dora-metrics.png)** — Grafana Dashboard `05 - Sentinel DORA Engineering Metrics` displaying deployment frequency, change failure rate, MTTR, and median lead time.
