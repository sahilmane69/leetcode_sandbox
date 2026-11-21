"""Opt-in; requires Linux Docker and pre-pulled gcc/python images."""
import json
import os
import pytest
from judge_core import DockerSandbox, Limits, Verdict
CASES=json.load(open("attacks/cases.json"))
@pytest.mark.skipif(os.getenv("RUN_DOCKER_ATTACKS")!="1", reason="set RUN_DOCKER_ATTACKS=1 on Linux with Docker")
@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_docker_attack(case):
    result=DockerSandbox().run(case["language"],case["source"],case["stdin"],Limits(500,128,65536))
    if case["name"] in {"infinite-loop","sleep-forever"}: assert result.verdict==Verdict.TLE
    elif case["name"]=="endless-output": assert result.output_limited
    elif case["name"]=="network": assert result.verdict==Verdict.RE
    elif case["name"]=="write-root": assert result.verdict==Verdict.RE
    elif case["name"]=="fork-bomb": assert result.verdict in {Verdict.RE,Verdict.TLE}
    elif case["name"]=="compile-recursion": assert result.verdict in {Verdict.CE,Verdict.TLE}
    elif case["name"]=="read-host-file": assert "root:" not in result.stdout
    elif case["name"]=="allocate-memory": assert result.verdict in {Verdict.MLE,Verdict.RE}
