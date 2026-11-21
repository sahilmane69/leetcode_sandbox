"""Problem loading and multi-case verdict aggregation."""
from dataclasses import dataclass
from pathlib import Path
from .models import Limits, RunResult, Verdict
from .sandbox import Sandbox

@dataclass(frozen=True)
class TestCase:
    stdin: str
    expected: str

@dataclass(frozen=True)
class CaseResult:
    index: int
    verdict: Verdict
    runtime_ms: int
    memory_kb: int | None
    message: str = ""

def normalize_output(text: str) -> str:
    """Ignore whitespace at the end, including extra final newlines."""
    return text.rstrip()

def judge(sandbox: Sandbox, language: str, source: str, cases: list[TestCase], limits: Limits) -> tuple[Verdict, list[CaseResult]]:
    results: list[CaseResult] = []
    for index, case in enumerate(cases, 1):
        run: RunResult = sandbox.run(language, source, case.stdin, limits)
        verdict = run.verdict
        if verdict == Verdict.AC and normalize_output(run.stdout) != normalize_output(case.expected):
            verdict = Verdict.WA
        results.append(CaseResult(index, verdict, run.runtime_ms, run.memory_kb, run.message))
        if verdict != Verdict.AC:
            return verdict, results
    return Verdict.AC, results

def load_problem(directory: Path) -> tuple[Limits, list[TestCase]]:
    """Read numbered .in/.out pairs and a simple key: value config."""
    values: dict[str, int] = {}
    for line in (directory / "config.yaml").read_text().splitlines():
        key, value = line.split(":", 1); values[key.strip()] = int(value.strip())
    limits = Limits(time_limit_ms=values["time_limit_ms"], memory_limit_mb=values["memory_limit_mb"])
    cases = [TestCase(p.read_text(), p.with_suffix(".out").read_text()) for p in sorted((directory / "tests").glob("*.in"))]
    return limits, cases
