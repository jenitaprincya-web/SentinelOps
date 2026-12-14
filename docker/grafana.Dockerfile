FROM grafana/grafana:11.4.0
COPY monitoring/grafana/provisioning /etc/grafana/provisioning
COPY monitoring/grafana/dashboards /etc/grafana/sentinel-dashboards
USER 472
