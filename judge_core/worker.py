"""RQ worker task: fetch cases, invoke sandbox, persist result."""
import os
from .db import Session, Submission, TestCaseRow, Result
from .judge import TestCase, judge
from .models import Limits
from .sandbox import DockerSandbox

def process_submission(submission_id: str) -> None:
    with Session() as db:
        sub = db.get(Submission, submission_id)
        if not sub: return
        sub.status = "RUNNING"; db.commit()
        try:
            problem = db.get(__import__("judge_core.db", fromlist=["Problem"]).Problem, sub.problem_id)
            rows = db.query(TestCaseRow).filter_by(problem_id=sub.problem_id).order_by(TestCaseRow.id).all()
            verdict, cases = judge(DockerSandbox(), sub.language, sub.source, [TestCase(r.stdin, r.expected) for r in rows], Limits(problem.time_limit_ms, problem.memory_limit_mb))
            db.add(Result(submission_id=sub.id, verdict=verdict.value, runtime_ms=max((c.runtime_ms for c in cases), default=0), cases=[{"index": c.index, "verdict": c.verdict.value, "runtime_ms": c.runtime_ms, "message": c.message} for c in cases]))
            sub.status = verdict.value
        except Exception as exc:
            sub.status = "IE"; db.add(Result(submission_id=sub.id, verdict="IE", cases=[{"message": str(exc)[:500]}]))
        db.commit()
