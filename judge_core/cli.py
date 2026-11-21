"""Judge one source file against an on-disk problem."""
import argparse
from pathlib import Path
from .judge import judge, load_problem
from .sandbox import DockerSandbox

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem", type=Path); parser.add_argument("source", type=Path); parser.add_argument("--language", choices=["python", "cpp"], required=True)
    args = parser.parse_args(); limits, cases = load_problem(args.problem)
    verdict, results = judge(DockerSandbox(), args.language, args.source.read_text(), cases, limits)
    print(verdict.value)
    for result in results: print(f"case {result.index}: {result.verdict.value} {result.runtime_ms}ms {result.memory_kb or '-'}KB")
    raise SystemExit(0 if verdict.value == "AC" else 1)
if __name__ == "__main__": main()
