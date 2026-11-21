from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from judge_core.db import Base, engine, Session, Problem, TestCaseRow, Submission, Result
from judge_core.queueing import queue

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session() as db:
        for path in Path("problems").iterdir():
            if not path.is_dir(): continue
            slug = path.name
            if db.get(Problem, slug): continue
            vals = dict(line.split(":", 1) for line in (path/"config.yaml").read_text().splitlines())
            db.add(Problem(id=slug, title=slug.replace("-", " ").title(), statement=(path/"statement.md").read_text(), time_limit_ms=int(vals["time_limit_ms"]), memory_limit_mb=int(vals["memory_limit_mb"])))
            for inp in sorted((path/"tests").glob("*.in")): db.add(TestCaseRow(problem_id=slug, stdin=inp.read_text(), expected=inp.with_suffix(".out").read_text(), hidden=True))
        db.commit()
    yield
app = FastAPI(title="Mini Judge", lifespan=lifespan)
class SubmitBody(BaseModel): problem_id: str; language: str; source: str = Field(max_length=100_000)
@app.get("/problems")
def list_problems():
    with Session() as db: return [{"id":p.id,"title":p.title} for p in db.scalars(select(Problem)).all()]
@app.get("/problems/{problem_id}")
def get_problem(problem_id: str):
    with Session() as db:
        p=db.get(Problem,problem_id)
        if not p: raise HTTPException(404,"Problem not found")
        return {"id":p.id,"title":p.title,"statement":p.statement,"time_limit_ms":p.time_limit_ms,"memory_limit_mb":p.memory_limit_mb}
@app.post("/submissions", status_code=202)
def submit(body: SubmitBody):
    if body.language not in {"python","cpp"}: raise HTTPException(422,"Unsupported language")
    with Session() as db:
        if not db.get(Problem,body.problem_id): raise HTTPException(404,"Problem not found")
        sub=Submission(id=str(uuid4()),problem_id=body.problem_id,language=body.language,source=body.source,status="QUEUED"); db.add(sub); db.commit()
    try: queue.enqueue("judge_core.worker.process_submission", sub.id, job_timeout=300)
    except Exception as e:
        with Session() as db: s=db.get(Submission,sub.id); s.status="IE"; db.commit()
        raise HTTPException(503,"Queue unavailable") from e
    return {"id":sub.id,"status":sub.status}
@app.get("/submissions/{submission_id}")
def get_submission(submission_id: str):
    with Session() as db:
        s=db.get(Submission,submission_id)
        if not s: raise HTTPException(404,"Submission not found")
        r=db.scalar(select(Result).where(Result.submission_id==s.id))
        return {"id":s.id,"status":s.status,"verdict":r.verdict if r else None,"runtime_ms":r.runtime_ms if r else None,"memory_kb":r.memory_kb if r else None,"cases":r.cases if r else []}
