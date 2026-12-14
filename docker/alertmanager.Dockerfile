FROM prom/alertmanager:v0.27.0
COPY monitoring/alertmanager/alertmanager.yml /etc/alertmanager/alertmanager.yml
USER nobody
