import re
from typing import List

ERROR_LINE_PATTERN = re.compile(
    r"(?i)(error|fatal|exception|traceback|failed|oomkilled|crashloopbackoff|exit code [1-9]|panic|timeout|refused|denied|assertionerror)"
)


def extract_relevant_sections(redacted_log: str, max_lines: int = 25) -> List[str]:
    if not redacted_log:
        return []

    lines = redacted_log.splitlines()
    selected_indices = set()

    for idx, line in enumerate(lines):
        if ERROR_LINE_PATTERN.search(line):
            for neighbor in range(max(0, idx - 1), min(len(lines), idx + 2)):
                selected_indices.add(neighbor)

    if not selected_indices:
        tail = [line.strip() for line in lines[-min(len(lines), 10):] if line.strip()]
        return tail[:max_lines]

    extracted = [lines[i].strip() for i in sorted(selected_indices) if lines[i].strip()]
    return extracted[:max_lines]
