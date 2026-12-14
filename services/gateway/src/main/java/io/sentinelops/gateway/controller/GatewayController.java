package io.sentinelops.gateway.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.sentinelops.gateway.config.SentinelProperties;
import io.sentinelops.gateway.model.AlertWebhookPayload;
import io.sentinelops.gateway.model.TelemetryRequest;
import io.sentinelops.gateway.model.TelemetryResponse;
import io.sentinelops.gateway.security.WebhookSignatureVerifier;
import io.sentinelops.gateway.service.TelemetryRoutingService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.Instant;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v1")
public class GatewayController {

    private final TelemetryRoutingService routingService;
    private final SentinelProperties properties;
    private final ObjectMapper objectMapper;

    public GatewayController(
            TelemetryRoutingService routingService,
            SentinelProperties properties,
            ObjectMapper objectMapper
    ) {
        this.routingService = routingService;
        this.properties = properties;
        this.objectMapper = objectMapper;
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> health() {
        boolean dbUp = routingService.isDatabaseHealthy();
        HttpStatus status = dbUp ? HttpStatus.OK : HttpStatus.SERVICE_UNAVAILABLE;
        return ResponseEntity.status(status).body(Map.of(
                "service", "sentinel-gateway",
                "status", dbUp ? "UP" : "DEGRADED",
                "database", dbUp ? "connected" : "disconnected",
                "integrationMode", properties.getIntegration().getMode(),
                "timestamp", Instant.now().toString()
        ));
    }

    @PostMapping("/telemetry")
    public ResponseEntity<TelemetryResponse> ingestTelemetry(@Valid @RequestBody TelemetryRequest request) {
        TelemetryResponse response = routingService.ingestTelemetry(request);
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }

    @GetMapping("/telemetry")
    public ResponseEntity<List<Map<String, Object>>> getRecentTelemetry(
            @RequestParam(defaultValue = "20") int limit
    ) {
        return ResponseEntity.ok(routingService.listRecentTelemetry(limit));
    }

    @PostMapping("/webhooks/alerts")
    public ResponseEntity<Map<String, Object>> receiveAlertWebhook(
            @RequestBody String rawBody,
            @RequestHeader(value = "X-Sentinel-Signature-256", required = false) String signature
    ) throws Exception {
        String secret = properties.getIntegration().getWebhookSecret();
        if (secret != null && !secret.isBlank() && signature != null) {
            if (!WebhookSignatureVerifier.verify(rawBody, secret, signature)) {
                return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                        .body(Map.of("error", "Invalid webhook HMAC signature"));
            }
        } else if (secret != null && !secret.isBlank() && "external".equalsIgnoreCase(properties.getIntegration().getMode())) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                    .body(Map.of("error", "Missing X-Sentinel-Signature-256 header in external mode"));
        }

        AlertWebhookPayload payload = objectMapper.readValue(rawBody, AlertWebhookPayload.class);
        return ResponseEntity.accepted().body(routingService.handleAlertWebhook(payload));
    }
}
