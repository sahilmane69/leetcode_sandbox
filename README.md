# Mini Judge

Learning project: a FastAPI API queues submissions; a separate RQ worker judges hidden test cases in isolated Docker containers; React/Vite/Monaco provides a small coding UI.

## Run the stack

Requirements: Docker Compose v2. From this directory:

```sh
docker compose up --build
```

Open [http://localhost:5173](http://localhost:5173). API docs are at [http://localhost:8000/docs](http://localhost:8000/docs). The worker needs access to the Docker socket to launch execution containers. On Docker Desktop, use the documented socket path or a Linux host; execution protections rely on Linux Docker controls.

## Database migrations

Compose API currently initializes tables from SQLAlchemy metadata for easy first boot. To apply Alembic migrations manually in the API container:

```sh
docker compose exec api alembic upgrade head
```

## Verify

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
RUN_DOCKER_ATTACKS=1 python -m pytest tests/test_attacks.py -v
```

The attack suite requires Linux Docker, images `python:3.12-alpine` and `gcc:14`, and runs potentially disruptive inputs inside constrained containers. See [NOTES.md](NOTES.md) for the threat model and known limitations. `NaiveSandbox` is unsafe and must only run trusted code.
