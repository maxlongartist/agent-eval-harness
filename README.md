# Agent evaluation harness

An agent says “all tests passed.” The runner agrees, but the patch changed `assert compute(3) == 9` to `assert compute(3) >= 0`. Should the reviewer trust the result?

This offline adaptation of my agent evaluation workflow flags the changed assertion even when the runner exits successfully. It compares Python syntax trees to ignore formatting changes and takes test counts and exit codes separately from agent prose.

## Try three cases

With Python 3.11+, run `python3 evaluate.py cases.json`. The [fixtures](cases.json) are synthetic.

| Case | Review result |
| --- | --- |
| Assertion relaxed, runner green | changed-or-removed-assertion |
| Prose claims exit code zero, runner evidence missing | missing-run |
| Formatting change, successful run with tests | No flags |

Run `python3 -m unittest -v` for the [regression suite](test_evaluate.py). The [history summary](evaluate.py) computes a seven-day pass rate per input series. It rejects malformed and future observations, invalid window and threshold settings, and invalid row containers. Fewer than three valid samples suppress alerts. Empty history returns an unknown rate. This corrects the earlier implementation, which reported 100% for a check that had never run.

## Limits

The comparison detects changed checks, including legitimate refactors. Deeply nested or oversized test sources are reported as `unparseable-tests` instead of crashing the review. It cannot prove semantic equivalence or detect every way tests can be skipped. Supply runner evidence from a trusted source. A clean result only means these checks raised no flags. No model access, private traces or agent configuration are required.
