from judge_core import Limits, NaiveSandbox, TestCase, Verdict, judge, normalize_output

def test_trailing_whitespace_is_ignored():
    assert normalize_output("ok \n\n") == "ok"

def test_multiple_cases_and_wrong_answer():
    verdict, results = judge(NaiveSandbox(), "python", "print(sum(map(int, input().split())))", [TestCase("2 3\n", "5\n"), TestCase("1 1\n", "3\n")], Limits())
    assert verdict == Verdict.WA
    assert [r.verdict for r in results] == [Verdict.AC, Verdict.WA]

def test_timeout():
    verdict, _ = judge(NaiveSandbox(), "python", "while True: pass", [TestCase("", "")], Limits(time_limit_ms=50))
    assert verdict == Verdict.TLE
