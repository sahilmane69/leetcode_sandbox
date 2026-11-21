"""Opt-in Docker containment checks; startup allowance accounts for Docker Desktop."""
import json
import os
from pathlib import Path
import pytest
from judge_core import DockerSandbox, Limits, Verdict
CASES=json.loads((Path(__file__).parents[1]/"attacks/cases.json").read_text())
@pytest.mark.skipif(os.getenv("RUN_DOCKER_ATTACKS")!="1", reason="set RUN_DOCKER_ATTACKS=1 with Linux Docker")
@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_docker_attack(case):
    # Startup limit is distinct from CPU budget; Docker Desktop startup is variable.
    result=DockerSandbox().run(case["language"],case["source"],case["stdin"],Limits(10_000,128,65536))
    if case["name"] in {"infinite-loop","sleep-forever"}: assert result.verdict==Verdict.TLE
    elif case["name"]=="endless-output": assert result.output_limited
    elif case["name"] in {"network","write-root"}: assert result.verdict==Verdict.RE
    elif case["name"]=="fork-bomb": assert result.verdict in {Verdict.RE,Verdict.TLE}
    elif case["name"]=="compile-recursion": assert result.verdict in {Verdict.CE,Verdict.TLE}
    elif case["name"]=="read-host-file": assert "root:" not in result.stdout
    elif case["name"]=="allocate-memory": assert result.verdict in {Verdict.RE,Verdict.TLE}
