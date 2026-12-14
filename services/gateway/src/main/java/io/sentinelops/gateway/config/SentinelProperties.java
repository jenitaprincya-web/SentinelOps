package io.sentinelops.gateway.config;

public class SentinelProperties {
    private Integration integration = new Integration();
    private Aws aws = new Aws();

    public Integration getIntegration() {
        return integration;
    }

    public void setIntegration(Integration integration) {
        this.integration = integration;
    }

    public Aws getAws() {
        return aws;
    }

    public void setAws(Aws aws) {
        this.aws = aws;
    }

    public static class Integration {
        private String mode = "local";
        private String payguardUpstreamUrl = "";
        private String brainApiUrl = "http://brain-api:8000";
        private String aiTriageUrl = "http://ai-triage:8090";
        private String webhookSecret = "";

        public String getMode() { return mode; }
        public void setMode(String mode) { this.mode = mode; }
        public String getPayguardUpstreamUrl() { return payguardUpstreamUrl; }
        public void setPayguardUpstreamUrl(String payguardUpstreamUrl) { this.payguardUpstreamUrl = payguardUpstreamUrl; }
        public String getBrainApiUrl() { return brainApiUrl; }
        public void setBrainApiUrl(String brainApiUrl) { this.brainApiUrl = brainApiUrl; }
        public String getAiTriageUrl() { return aiTriageUrl; }
        public void setAiTriageUrl(String aiTriageUrl) { this.aiTriageUrl = aiTriageUrl; }
        public String getWebhookSecret() { return webhookSecret; }
        public void setWebhookSecret(String webhookSecret) { this.webhookSecret = webhookSecret; }
    }

    public static class Aws {
        private String region = "us-east-1";
        private String endpointUrl = "";
        private String sqsQueueName = "sentinel-telemetry-queue";
        private boolean sqsEnabled = true;

        public String getRegion() { return region; }
        public void setRegion(String region) { this.region = region; }
        public String getEndpointUrl() { return endpointUrl; }
        public void setEndpointUrl(String endpointUrl) { this.endpointUrl = endpointUrl; }
        public String getSqsQueueName() { return sqsQueueName; }
        public void setSqsQueueName(String sqsQueueName) { this.sqsQueueName = sqsQueueName; }
        public boolean isSqsEnabled() { return sqsEnabled; }
        public void setSqsEnabled(boolean sqsEnabled) { this.sqsEnabled = sqsEnabled; }
    }
}
