# Mini Judge — Stage 1

Python-only judge core with a local development runner. See [NOTES.md](NOTES.md) for security and design notes.

Verify: `python -m pytest`

Try it:
```python
from pathlib import Path
from judge_core import NaiveSandbox, judge, load_problem
limits, cases = load_problem(Path("problems/a-plus-b"))
print(judge(NaiveSandbox(), "python", "a, b = map(int, input().split()); print(a+b)", cases, limits))
```
