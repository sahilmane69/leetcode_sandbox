# Learning notes — Stage 1

The API/worker split and real security boundary are not implemented yet. `NaiveSandbox` launches a local subprocess and is **not safe for untrusted code**: there is no memory, process-count, filesystem, or network isolation. Only use it with code you trust. Stage 2 replaces this behind the `Sandbox` interface with Docker; an Isolate backend can be added later without changing judge aggregation.

The judge runs one case at a time and stops at the first failure. It normalizes output with `rstrip()`, which ignores trailing spaces and newlines while preserving meaningful internal whitespace. Runtime is wall-clock time, including process startup; memory is not measured yet. C++ is not supported in this stage.

The sample `heavy-sum` problem intentionally has a larger input and does not imply an optimized solution requirement yet.
