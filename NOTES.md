# Mini Judge notes and security limits

## Architecture

The API validates requests, stores source and enqueues an RQ job. It never executes submissions. The worker loads hidden cases and calls the `Sandbox` interface. `DockerSandbox` is swappable; `NaiveSandbox` exists only for trusted local experiments. `IsolateSandbox` is a future placeholder and does not enforce anything today. Language recipes live in `judge_core/languages.py`.

C++ compilation happens in its own constrained container; each test runs in another fresh container. The source directory is mounted read-only. Containers disable networking, have memory and swap caps, a PID cap, a read-only root filesystem, dropped Linux capabilities, no-new-privileges, and a non-root uid. Output is drained incrementally and capped. Timeout kills the Docker client process group; Docker `--rm` cleans the container after exit.

## Verify attack containment

Use a Linux Docker Engine (the security controls depend on Linux namespaces/cgroups), install `requirements.txt`, and run `RUN_DOCKER_ATTACKS=1 python -m pytest tests/test_attacks.py -v`. Cases cover loops and sleeping (TLE), large allocation (expected MLE/RE depending on kernel enforcement), fork pressure, endless output, file visibility, network, read-only writes, and pathological C++ compilation. Expected behavior is in `attacks/cases.json` and assertions in the test. Attack checks are opt-in because they create adversarial containers.

## Limits and known gaps

- Docker memory enforcement needs Linux cgroups; macOS Docker Desktop adds a VM and host-file test results differ. `--memory`/`--memory-swap` set the same limit to prevent swap expansion.
- Docker measures wall time here, including startup and scheduling overhead, not precise CPU time. `memory_kb` is currently null; kernel/cgroup peak memory collection is not implemented. So the UI must not imply measured memory.
- Output cap returns RE; Docker may buffer a small amount in the pipe/daemon. There is no seccomp profile, AppArmor policy, syscall filtering, per-user rate limit, auth, or container image digest pinning. This is a learning project, not a hostile multi-tenant production judge.
- The worker has Docker socket access, effectively root-equivalent on its host. Keep it isolated; never expose the socket to the API or public clients.
- PostgreSQL schema is managed with Alembic. API startup seeds the bundled problems. The included Compose credentials are development-only.
- Python and C++ are supported. Compilation/runtime images must be available to the Docker daemon. Isolate is not implemented.
