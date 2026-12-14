package io.sentinelops.gateway;

import io.sentinelops.gateway.security.WebhookSignatureVerifier;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class WebhookSignatureTest {

    @Test
    void verifiesValidSignatureAndRejectsTamperedPayload() {
        String secret = "super-secret-key";
        String payload = "{\"alert\":\"HighErrorRate\"}";
        String sig = WebhookSignatureVerifier.computeSignature(payload, secret);

        assertTrue(WebhookSignatureVerifier.verify(payload, secret, sig));
        assertFalse(WebhookSignatureVerifier.verify("{\"alert\":\"Tampered\"}", secret, sig));
        assertFalse(WebhookSignatureVerifier.verify(payload, "", sig));
        assertFalse(WebhookSignatureVerifier.verify(payload, secret, null));
    }
}
