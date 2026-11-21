"""Data-driven language recipes. Commands are argv templates, never shell strings."""
LANGUAGES = {
    "python": {"image": "python:3.12-alpine", "compile_cmd": None, "run_cmd": ["python3", "-I", "/work/main.py"], "extension": ".py"},
    "cpp": {"image": "gcc:14", "compile_cmd": ["g++", "-std=c++17", "-O2", "/work/main.cpp", "-o", "/tmp/main"], "run_cmd": ["/tmp/main"], "extension": ".cpp"},
}
