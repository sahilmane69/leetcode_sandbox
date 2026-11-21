"""Shared types for execution and judging."""
from dataclasses import dataclass
from enum import StrEnum

class Verdict(StrEnum):
    AC = "AC"
    WA = "WA"
    TLE = "TLE"
    MLE = "MLE"
    RE = "RE"
    CE = "CE"
    IE = "IE"

@dataclass(frozen=True)
class Limits:
    time_limit_ms: int = 1000
    memory_limit_mb: int = 256
    output_limit_bytes: int = 1_000_000

@dataclass(frozen=True)
class RunResult:
    verdict: Verdict
    stdout: str = ""
    stderr: str = ""
    runtime_ms: int = 0
    memory_kb: int | None = None
    message: str = ""
    output_limited: bool = False
