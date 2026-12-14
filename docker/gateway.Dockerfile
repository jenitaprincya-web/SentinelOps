# syntax=docker/dockerfile:1
# Stage 1: Build Spring Boot fat JAR
FROM maven:3.9.9-eclipse-temurin-21-alpine AS builder
WORKDIR /build

COPY services/gateway/pom.xml ./pom.xml
COPY services/gateway/src ./src
RUN --mount=type=cache,target=/root/.m2 mvn -B -DskipTests package

# Stage 2: Minimal non-root JRE runtime
FROM eclipse-temurin:21-jre-alpine AS runtime
WORKDIR /app

RUN addgroup -g 10001 sentinel && \
    adduser -D -u 10001 -G sentinel sentinel && \
    apk add --no-cache wget

COPY --from=builder /build/target/sentinel-gateway-*.jar /app/app.jar
RUN chown -R sentinel:sentinel /app

USER sentinel:sentinel
EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=25s --retries=5 \
  CMD wget -q --spider http://localhost:8080/actuator/health || exit 1

ENTRYPOINT ["java", "-XX:+UseContainerSupport", "-XX:MaxRAMPercentage=75.0", "-jar", "/app/app.jar"]
