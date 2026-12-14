package io.sentinelops.gateway.model;

import java.time.Instant;
import java.util.Map;

public record TelemetryResponse(
        String eventId,
        String serviceName,
        String status,
        String routedTo,
        boolean sqsQueued,
        Instant receivedAt,
        Map<String, Object> brainAnalysis
) {}
