package io.sentinelops.gateway;

import io.sentinelops.gateway.security.WebhookSignatureVerifier;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class GatewayControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void healthEndpointReturnsUp() throws Exception {
        mockMvc.perform(get("/api/v1/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.service").value("sentinel-gateway"))
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.database").value("connected"));
    }

    @Test
    void telemetryIngestionAcceptsValidPayloadAndPersists() throws Exception {
        String payload = """
                {
                  "serviceName": "checkout-service",
                  "host": "eks-node-01",
                  "cpuUsage": 72.5,
                  "memoryUsage": 64.2,
                  "latencyMs": 145.0,
                  "errorRate": 0.02,
                  "status": "degraded"
                }
                """;

        mockMvc.perform(post("/api/v1/telemetry")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isAccepted())
                .andExpect(jsonPath("$.serviceName").value("checkout-service"))
                .andExpect(jsonPath("$.status").value("accepted"));

        mockMvc.perform(get("/api/v1/telemetry?limit=5"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].serviceName").value("checkout-service"));
    }

    @Test
    void telemetryRejectsInvalidMetrics() throws Exception {
        String invalidPayload = """
                {
                  "serviceName": "",
                  "host": "eks-node-01",
                  "cpuUsage": 150.0,
                  "memoryUsage": 50.0,
                  "latencyMs": 10.0,
                  "errorRate": 0.01,
                  "status": "ok"
                }
                """;

        mockMvc.perform(post("/api/v1/telemetry")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(invalidPayload))
                .andExpect(status().isBadRequest());
    }

    @Test
    void webhookRejectsInvalidSignatureAndAcceptsValidSignature() throws Exception {
        String body = """
                {
                  "status": "firing",
                  "receiver": "sentinel-webhook",
                  "alerts": [
                    {
                      "status": "firing",
                      "labels": {"alertname": "HighLatency", "severity": "critical"},
                      "annotations": {"summary": "p99 latency exceeded 500ms"}
                    }
                  ]
                }
                """;

        mockMvc.perform(post("/api/v1/webhooks/alerts")
                        .contentType(MediaType.APPLICATION_JSON)
                        .header("X-Sentinel-Signature-256", "sha256=invalid")
                        .content(body))
                .andExpect(status().isUnauthorized());

        String validSig = WebhookSignatureVerifier.computeSignature(body, "test-webhook-secret");
        mockMvc.perform(post("/api/v1/webhooks/alerts")
                        .contentType(MediaType.APPLICATION_JSON)
                        .header("X-Sentinel-Signature-256", validSig)
                        .content(body))
                .andExpect(status().isAccepted())
                .andExpect(jsonPath("$.status").value("processed"))
                .andExpect(jsonPath("$.alertsStored").value(1));
    }
}
