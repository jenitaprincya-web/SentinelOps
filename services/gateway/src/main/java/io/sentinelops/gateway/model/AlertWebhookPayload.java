package io.sentinelops.gateway.model;

import java.util.List;
import java.util.Map;

public record AlertWebhookPayload(
        String status,
        String receiver,
        List<AlertItem> alerts,
        Map<String, String> commonLabels,
        Map<String, String> commonAnnotations
) {
    public record AlertItem(
            String status,
            Map<String, String> labels,
            Map<String, String> annotations,
            String startsAt
    ) {}
}
