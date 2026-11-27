from pathlib import Path
from judge_core import NaiveSandbox, judge, load_problem

limits, cases = load_problem(Path("problems/a-plus-b"))
print(judge(NaiveSandbox(), "python", "a, b = map(int, input().split()); print(a+b)", cases, limits))
