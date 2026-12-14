package io.sentinelops.gateway.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.DefaultCredentialsProvider;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.sqs.SqsClient;

import java.net.URI;

@Configuration
public class GatewayConfig {

    @Bean
    @ConfigurationProperties(prefix = "sentinel")
    public SentinelProperties sentinelProperties() {
        return new SentinelProperties();
    }

    @Bean
    public RestClient restClient() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(3000);
        factory.setReadTimeout(5000);
        return RestClient.builder()
                .requestFactory(factory)
                .build();
    }

    @Bean
    public SqsClient sqsClient(SentinelProperties props) {
        var awsProps = props.getAws();
        var builder = SqsClient.builder()
                .region(Region.of(awsProps.getRegion()));

        if (awsProps.getEndpointUrl() != null && !awsProps.getEndpointUrl().isBlank()) {
            builder.endpointOverride(URI.create(awsProps.getEndpointUrl()))
                    .credentialsProvider(StaticCredentialsProvider.create(
                            AwsBasicCredentials.create("test", "test")
                    ));
        } else {
            builder.credentialsProvider(DefaultCredentialsProvider.create());
        }
        return builder.build();
    }
}
