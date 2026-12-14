import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    ai_provider: str = os.getenv("AI_PROVIDER", "mock").lower()
    bedrock_enabled: bool = os.getenv("BEDROCK_ENABLED", "false").lower() == "true"
    bedrock_model_id: str = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")
    sentinel_brain_rca_url: str = os.getenv("SENTINEL_BRAIN_RCA_URL", "").strip()
    postgres_host: str = os.getenv("POSTGRES_HOST", "")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "sentinelops")
    postgres_user: str = os.getenv("POSTGRES_USER", "sentinel")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "")


def get_settings() -> Settings:
    return Settings()
