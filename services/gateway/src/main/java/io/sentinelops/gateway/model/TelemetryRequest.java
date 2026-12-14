package io.sentinelops.gateway.model;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.Map;

public record TelemetryRequest(
        @NotBlank(message = "serviceName is required")
        String serviceName,

        @NotBlank(message = "host is required")
        String host,

        @NotNull @DecimalMin("0.0") @DecimalMax("100.0")
        Double cpuUsage,

        @NotNull @DecimalMin("0.0") @DecimalMax("100.0")
        Double memoryUsage,

        @NotNull @DecimalMin("0.0")
        Double latencyMs,

        @NotNull @DecimalMin("0.0") @DecimalMax("1.0")
        Double errorRate,

        @NotBlank(message = "status is required")
        String status,

        Map<String, Object> metadata
) {}
