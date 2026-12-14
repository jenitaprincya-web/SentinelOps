import re
from dataclasses import dataclass
from typing import List, Tuple

REDACTION_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "private_key_block",
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
        "[REDACTED:PRIVATE_KEY]",
    ),
    (
        "aws_access_key",
        re.compile(r"\b(?:AKIA|ASIA|AROA|AIDA)[0-9A-Z]{16}\b"),
        "[REDACTED:AWS_ACCESS_KEY]",
    ),
    (
        "github_token",
        re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b"),
        "[REDACTED:GITHUB_TOKEN]",
    ),
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "[REDACTED:JWT]",
    ),
    (
        "bearer_token",
        re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9\-._~+/]+=*"),
        r"\1[REDACTED:TOKEN]",
    ),
    (
        "connection_string_password",
        re.compile(r"(?i)([a-z][a-z0-9+.-]*://[^:\s/]+:)([^@\s]+)(@)"),
        r"\1[REDACTED:DB_PASSWORD]\3",
    ),
    (
        "secret_assignment",
        re.compile(
            r"(?i)\b(aws_secret_access_key|secret_key|api_key|apikey|password|passwd|token|webhook_secret|client_secret)"
            r"(\s*[:=]\s*['\"]?)([^\s'\";,]+)(['\"]?)"
        ),
        r"\1\2[REDACTED:SECRET]\4",
    ),
    (
        "slack_token",
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        "[REDACTED:SLACK_TOKEN]",
    ),
]


@dataclass
class RedactionResult:
    redacted_text: str
    redaction_count: int
    matched_rules: List[str]


def redact_sensitive_data(text: str) -> RedactionResult:
    if not text:
        return RedactionResult(redacted_text="", redaction_count=0, matched_rules=[])

    current = text
    total_count = 0
    rules_hit: List[str] = []

    for rule_name, pattern, replacement in REDACTION_PATTERNS:
        current, count = pattern.subn(replacement, current)
        if count > 0:
            total_count += count
            rules_hit.append(rule_name)

    return RedactionResult(
        redacted_text=current,
        redaction_count=total_count,
        matched_rules=rules_hit,
    )
