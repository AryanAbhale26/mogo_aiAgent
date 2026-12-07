---
name: monitoring-observability
description: Instrument and monitor the application, Kubernetes cluster, and EC2 lab.
---

# Monitoring and Observability

- Monitor application health, request rate, latency, error rate, dependency health, and ingestion outcomes.
- Monitor Kubernetes node/pod health, restarts, CPU/memory usage, and persistent volume capacity.
- Monitor EC2 CPU, disk, memory (with an appropriate exporter), and network.
- Use Prometheus scrape configuration and Grafana dashboards as code where practical.
- Create actionable alerts with severity, description, and remediation guidance.
- Avoid alert noise; define thresholds and evaluation windows intentionally.
- Keep Grafana and Prometheus private or access them through SSH tunnels.
- Do not put credentials in dashboard JSON or scrape configs.
- Do not claim memory metrics are available from node exporter alone; deploy and verify the appropriate exporter.
- Document retention/storage impact because metrics consume EBS space.
- Test alerts and notification delivery rather than assuming configuration works.

## Teaching & Learning Mode
- Teach step by step so the user can independently write Prometheus scrape configurations and Grafana dashboard/alerting setups.
- Explain `scrape_configs`, PromQL basics, and troubleshooting commands (Prometheus `/targets`, `kubectl port-forward`, exporter logs).
