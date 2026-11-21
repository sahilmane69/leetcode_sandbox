"""Sandbox interface and deliberately unsafe local development backend."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from .models import Limits, RunResult, Verdict

class Sandbox(ABC):
    @abstractmethod
    def run(self, language: str, source: str, stdin: str, limits: Limits) -> RunResult: ...

class NaiveSandbox(Sandbox):
    """Local-only backend. It is NOT a security boundary; use Docker in Stage 2."""
    def run(self, language: str, source: str, stdin: str, limits: Limits) -> RunResult:
        if language != "python":
            return RunResult(Verdict.CE, message=f"Unsupported language: {language}")
        started = time.monotonic()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "main.py"
            path.write_text(source)
            try:
                proc = subprocess.Popen([sys.executable, "-I", str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    out, err = proc.communicate(stdin, timeout=limits.time_limit_ms / 1000)
                except subprocess.TimeoutExpired:
                    proc.kill(); proc.communicate()
                    return RunResult(Verdict.TLE, runtime_ms=limits.time_limit_ms, message="Time limit exceeded")
            except OSError as exc:
                return RunResult(Verdict.IE, message=str(exc))
        elapsed = int((time.monotonic() - started) * 1000)
        if len(out.encode()) > limits.output_limit_bytes:
            out = out.encode()[:limits.output_limit_bytes].decode(errors="replace")
            return RunResult(Verdict.RE, out, err, elapsed, message="Output limit exceeded")
        return RunResult(Verdict.AC if proc.returncode == 0 else Verdict.RE, out, err, elapsed, message=f"exit={proc.returncode}" if proc.returncode else "")
