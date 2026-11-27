"""Sandbox interface and deliberately unsafe local development backend."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import subprocess
import threading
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

class DockerSandbox(Sandbox):
    """Per-step Docker isolation. Requires a Linux daemon for meaningful limits."""
    def __init__(self, docker: str = "docker") -> None:
        self.docker = docker

    def _container(
        self,
        image: str,
        command: list[str],
        limits: Limits,
        stdin: str,
        mount: str | None = None,
        *,
        mount_read_only: bool = True,
    ) -> RunResult:
        import os, signal
        started = time.monotonic()
        argv = [self.docker, "run", "--rm", "-i", "--network", "none", "--memory", f"{limits.memory_limit_mb}m", "--memory-swap", f"{limits.memory_limit_mb}m", "--pids-limit", "64", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534", "--tmpfs", f"/tmp:rw,noexec,nosuid,size={limits.memory_limit_mb}m"]
        if mount:
            mode = "ro" if mount_read_only else "rw"
            argv += ["-v", f"{mount}:/work:{mode}"]
        argv += [image, *command]
        try:
            proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, bufsize=0)
        except OSError as exc:
            return RunResult(Verdict.IE, message=str(exc))
        # Reader threads keep both pipes moving; stdin is also fed concurrently so large requests cannot block the timer.
        chunks = {"out": bytearray(), "err": bytearray()}; exceeded = threading.Event()
        def drain(pipe, key):
            while True:
                data = pipe.read(8192)
                if not data: break
                target = chunks[key]; remaining = limits.output_limit_bytes - len(target)
                if len(data) > remaining:
                    exceeded.set()
                    # Do not let a program keep consuming CPU after its output
                    # has already exceeded the judge's hard cap.
                    try: os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                if remaining > 0: target.extend(data[:remaining])
        def feed():
            try:
                proc.stdin.write(stdin.encode()); proc.stdin.close()
            except (BrokenPipeError, OSError): pass
        readers = [threading.Thread(target=drain, args=(proc.stdout, "out"), daemon=True), threading.Thread(target=drain, args=(proc.stderr, "err"), daemon=True)]
        feeder = threading.Thread(target=feed, daemon=True)
        for thread in readers: thread.start()
        feeder.start()
        try:
            proc.wait(timeout=limits.time_limit_ms / 1000)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            try: proc.wait(timeout=2)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            return RunResult(Verdict.TLE, runtime_ms=limits.time_limit_ms, message="Wall time limit exceeded")
        finally:
            feeder.join(timeout=1)
        for thread in readers: thread.join(timeout=2)
        elapsed = int((time.monotonic() - started) * 1000)
        out = chunks["out"].decode(errors="replace"); err = chunks["err"].decode(errors="replace")
        if exceeded.is_set(): return RunResult(Verdict.RE, out, err, elapsed, message="Output limit exceeded", output_limited=True)
        if proc.returncode == 125:
            return RunResult(
                Verdict.IE, out, err, elapsed,
                message="Docker could not start the execution container. Check Docker Desktop and pull the runner image.",
            )
        return RunResult(Verdict.AC if proc.returncode == 0 else Verdict.RE, out, err, elapsed, message=f"exit={proc.returncode}" if proc.returncode else "")

    def run(self, language: str, source: str, stdin: str, limits: Limits) -> RunResult:
        from .languages import LANGUAGES
        import os
        import tempfile
        recipe = LANGUAGES.get(language)
        if recipe is None: return RunResult(Verdict.CE, message=f"Unsupported language: {language}")
        with tempfile.TemporaryDirectory() as directory:
            # The execution user is the unprivileged uid 65534, not the host
            # user that created this temporary directory. Make only this
            # throwaway directory traversable; it is never mounted from the
            # repository or the host home directory.
            os.chmod(directory, 0o777 if recipe["compile_cmd"] else 0o755)
            source_path = Path(directory) / ("main" + recipe["extension"])
            source_path.write_text(source)
            os.chmod(source_path, 0o644)
            if recipe["compile_cmd"]:
                compile_limits = Limits(limits.time_limit_ms, limits.memory_limit_mb, limits.output_limit_bytes)
                compiled = self._container(
                    recipe["image"], recipe["compile_cmd"], compile_limits, "", directory,
                    mount_read_only=False,
                )
                if compiled.verdict != Verdict.AC:
                    return RunResult(Verdict.CE if compiled.verdict == Verdict.RE else compiled.verdict, stderr=compiled.stderr, runtime_ms=compiled.runtime_ms, message=compiled.message)
                os.chmod(directory, 0o755)
                os.chmod(Path(directory) / "main", 0o755)
            return self._container(recipe["image"], recipe["run_cmd"], limits, stdin, directory)

class IsolateSandbox(Sandbox):
    """Future backend placeholder; requires Linux Isolate/cgroups integration."""
    def run(self, language: str, source: str, stdin: str, limits: Limits) -> RunResult:
        return RunResult(Verdict.IE, message="IsolateSandbox is not implemented")
