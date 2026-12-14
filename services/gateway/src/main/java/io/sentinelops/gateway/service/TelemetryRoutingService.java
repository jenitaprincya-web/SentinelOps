package io.sentinelops.gateway.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import io.sentinelops.gateway.config.SentinelProperties;
import io.sentinelops.gateway.model.AlertWebhookPayload;
import io.sentinelops.gateway.model.TelemetryRequest;
import io.sentinelops.gateway.model.TelemetryResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import software.amazon.awssdk.services.sqs.SqsClient;
import software.amazon.awssdk.services.sqs.model.GetQueueUrlRequest;
import software.amazon.awssdk.services.sqs.model.SendMessageRequest;

import java.time.Instant;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class TelemetryRoutingService {

    private static final Logger log = LoggerFactory.getLogger(TelemetryRoutingService.class);

    private final JdbcTemplate jdbcTemplate;
    private final SqsClient sqsClient;
    private final RestClient restClient;
    private final ObjectMapper objectMapper;
    private final SentinelProperties properties;
    private final MeterRegistry meterRegistry;

    private final Counter ingestedCounter;
    private final Counter sqsPublishedCounter;
    private final Counter errorCounter;
    private final Counter alertCounter;
    private final Timer requestTimer;

    public TelemetryRoutingService(
            JdbcTemplate jdbcTemplate,
            SqsClient sqsClient,
            RestClient restClient,
            ObjectMapper objectMapper,
            SentinelProperties properties,
            MeterRegistry meterRegistry
    ) {
        this.jdbcTemplate = jdbcTemplate;
        this.sqsClient = sqsClient;
        this.restClient = restClient;
        this.objectMapper = objectMapper;
        this.properties = properties;
        this.meterRegistry = meterRegistry;

        this.ingestedCounter = Counter.builder("sentinel_gateway_telemetry_ingested_total")
                .description("Total telemetry events ingested by Sentinel Gateway")
                .register(meterRegistry);
        this.sqsPublishedCounter = Counter.builder("sentinel_gateway_sqs_published_total")
                .description("Total telemetry messages published to SQS")
                .register(meterRegistry);
        this.errorCounter = Counter.builder("sentinel_gateway_errors_total")
                .description("Total downstream or processing errors in Sentinel Gateway")
                .register(meterRegistry);
        this.alertCounter = Counter.builder("sentinel_gateway_alerts_received_total")
                .description("Total webhook alerts received by Sentinel Gateway")
                .register(meterRegistry);
        this.requestTimer = Timer.builder("sentinel_gateway_request_duration")
                .description("Gateway telemetry processing duration")
                .publishPercentileHistogram(true)
                .register(meterRegistry);
    }

    public TelemetryResponse ingestTelemetry(TelemetryRequest req) {
        return requestTimer.record(() -> processTelemetry(req));
    }

    private TelemetryResponse processTelemetry(TelemetryRequest req) {
        String eventId = "evt-" + UUID.randomUUID().toString().substring(0, 12);
        Instant now = Instant.now();
        String mode = properties.getIntegration().getMode();

        jdbcTemplate.update(
                """
                INSERT INTO telemetry_events
                (event_id, service_name, host, cpu_usage, memory_usage, latency_ms, error_rate, status, source_mode)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                eventId,
                req.serviceName(),
                req.host(),
                req.cpuUsage(),
                req.memoryUsage(),
                req.latencyMs(),
                req.errorRate(),
                req.status(),
                mode
        );
        ingestedCounter.increment();

        boolean sqsQueued = publishToSqs(eventId, req, now);
        Map<String, Object> brainAnalysis = forwardToBrainApi(eventId, req);

        String routedTo = "brain-api";
        if ("external".equalsIgnoreCase(mode)
                && properties.getIntegration().getPayguardUpstreamUrl() != null
                && !properties.getIntegration().getPayguardUpstreamUrl().isBlank()) {
            routedTo = "payguard-upstream+brain-api";
            forwardToExternalPayguard(req);
        }

        return new TelemetryResponse(
                eventId,
                req.serviceName(),
                "accepted",
                routedTo,
                sqsQueued,
                now,
                brainAnalysis
        );
    }

    private boolean publishToSqs(String eventId, TelemetryRequest req, Instant timestamp) {
        if (!properties.getAws().isSqsEnabled()) {
            return false;
        }
        try {
            String queueUrl = sqsClient.getQueueUrl(GetQueueUrlRequest.builder()
                    .queueName(properties.getAws().getSqsQueueName())
                    .build()).queueUrl();

            Map<String, Object> message = new HashMap<>();
            message.put("eventId", eventId);
            message.put("serviceName", req.serviceName());
            message.put("host", req.host());
            message.put("cpuUsage", req.cpuUsage());
            message.put("memoryUsage", req.memoryUsage());
            message.put("latencyMs", req.latencyMs());
            message.put("errorRate", req.errorRate());
            message.put("status", req.status());
            message.put("timestamp", timestamp.toString());

            sqsClient.sendMessage(SendMessageRequest.builder()
                    .queueUrl(queueUrl)
                    .messageBody(objectMapper.writeValueAsString(message))
                    .build());
            sqsPublishedCounter.increment();
            return true;
        } catch (Exception ex) {
            log.warn("SQS publish skipped or failed for event {}: {}", eventId, ex.getMessage());
            return false;
        }
    }

    private Map<String, Object> forwardToBrainApi(String eventId, TelemetryRequest req) {
        String brainUrl = properties.getIntegration().getBrainApiUrl();
        if (brainUrl == null || brainUrl.isBlank()) {
            return Map.of("status", "skipped", "reason", "brainApiUrl not configured");
        }
        try {
            Map<String, Object> payload = Map.of(
                    "event_id", eventId,
                    "service_name", req.serviceName(),
                    "host", req.host(),
                    "cpu_usage", req.cpuUsage(),
                    "memory_usage", req.memoryUsage(),
                    "latency_ms", req.latencyMs(),
                    "error_rate", req.errorRate(),
                    "status", req.status()
            );
            Map<String, Object> result = restClient.post()
                    .uri(brainUrl + "/api/v1/analyze")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(payload)
                    .retrieve()
                    .body(new ParameterizedTypeReference<>() {});
            return result != null ? result : Map.of("status", "empty");
        } catch (Exception ex) {
            errorCounter.increment();
            log.warn("Brain API forwarding failed for event {}: {}", eventId, ex.getMessage());
            return Map.of("status", "deferred", "reason", "brain-api unreachable");
        }
    }

    private void forwardToExternalPayguard(TelemetryRequest req) {
        try {
            restClient.post()
                    .uri(properties.getIntegration().getPayguardUpstreamUrl() + "/api/v1/telemetry")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(req)
                    .retrieve()
                    .toBodilessEntity();
        } catch (Exception ex) {
            errorCounter.increment();
            log.warn("External PayGuard upstream forwarding failed: {}", ex.getMessage());
        }
    }

    public List<Map<String, Object>> listRecentTelemetry(int limit) {
        int safeLimit = Math.max(1, Math.min(limit, 100));
        return jdbcTemplate.query(
                "SELECT event_id, service_name, host, cpu_usage, memory_usage, latency_ms, error_rate, status, source_mode, received_at " +
                        "FROM telemetry_events ORDER BY id DESC LIMIT ?",
                (rs, rowNum) -> {
                    Map<String, Object> row = new HashMap<>();
                    row.put("eventId", rs.getString("event_id"));
                    row.put("serviceName", rs.getString("service_name"));
                    row.put("host", rs.getString("host"));
                    row.put("cpuUsage", rs.getDouble("cpu_usage"));
                    row.put("memoryUsage", rs.getDouble("memory_usage"));
                    row.put("latencyMs", rs.getDouble("latency_ms"));
                    row.put("errorRate", rs.getDouble("error_rate"));
                    row.put("status", rs.getString("status"));
                    row.put("sourceMode", rs.getString("source_mode"));
                    row.put("receivedAt", rs.getTimestamp("received_at").toInstant().toString());
                    return row;
                },
                safeLimit
        );
    }

    public Map<String, Object> handleAlertWebhook(AlertWebhookPayload payload) {
        alertCounter.increment();
        int stored = 0;
        if (payload.alerts() != null) {
            for (var item : payload.alerts()) {
                String alertId = "alt-" + UUID.randomUUID().toString().substring(0, 8);
                String alertName = item.labels() != null
                        ? item.labels().getOrDefault("alertname", "UnknownAlert")
                        : "UnknownAlert";
                String severity = item.labels() != null
                        ? item.labels().getOrDefault("severity", "warning")
                        : "warning";
                String summary = item.annotations() != null
                        ? item.annotations().getOrDefault("summary", item.annotations().getOrDefault("description", "Alert received"))
                        : "Alert received";

                jdbcTemplate.update(
                        "INSERT INTO webhook_alerts (alert_id, alert_name, severity, summary) VALUES (?, ?, ?, ?)",
                        alertId, alertName, severity, summary
                );
                stored++;
            }
        }
        forwardAlertToTriage(payload);
        return Map.of("status", "processed", "alertsStored", stored);
    }

    private void forwardAlertToTriage(AlertWebhookPayload payload) {
        String triageUrl = properties.getIntegration().getAiTriageUrl();
        if (triageUrl == null || triageUrl.isBlank()) {
            return;
        }
        try {
            String alertName = "PrometheusAlert";
            String severity = "warning";
            String description = "Alert webhook forwarded from Sentinel Gateway";
            if (payload.alerts() != null && !payload.alerts().isEmpty()) {
                var first = payload.alerts().get(0);
                if (first.labels() != null) {
                    alertName = first.labels().getOrDefault("alertname", alertName);
                    severity = first.labels().getOrDefault("severity", severity);
                }
                if (first.annotations() != null) {
                    description = first.annotations().getOrDefault("description",
                            first.annotations().getOrDefault("summary", description));
                }
            }
            Map<String, Object> triageReq = Map.of(
                    "alert_name", alertName,
                    "severity", severity,
                    "service", "sentinel-platform",
                    "description", description,
                    "labels", payload.commonLabels() != null ? payload.commonLabels() : Map.of()
            );
            restClient.post()
                    .uri(triageUrl + "/api/v1/triage/alert")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(triageReq)
                    .retrieve()
                    .toBodilessEntity();
        } catch (Exception ex) {
            log.warn("Forwarding alert to AI Triage failed: {}", ex.getMessage());
        }
    }

    public boolean isDatabaseHealthy() {
        try {
            Integer result = jdbcTemplate.queryForObject("SELECT 1", Integer.class);
            return result != null && result == 1;
        } catch (Exception ex) {
            return false;
        }
    }
}
