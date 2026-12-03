"""Experiment 1: the EUR 10,000 rule reproduces the paper's Figures 3 and 4.

Figure 3 (one exchange): blacklisted address sends 5,000 + 6,000 to User 1,
500 to User 2 and 2,000 to User 3. Only User 1 is flagged.
Figure 4 (two exchanges): exchange 2 adds 7,000 to User 2 and 3,000 + 5,000
to User 3. Users 1 and 3 are flagged once totals are shared by PID.
"""
import pandas as pd

from detectors import b0, b1


def table(transfers, F_known=1e9):
    rows = []
    for exch, user, amounts in transfers:
        rows.append(dict(exch=exch, pid=f"P{user}", X=float(sum(amounts)), F_known=F_known))
    df = pd.DataFrame(rows)
    df["X_V2"] = df.groupby("pid").X.transform("sum")
    return df


def test_figure3():
    df = table([(1, 1, [5000, 6000]), (1, 2, [500]), (1, 3, [2000])])
    assert list(df.pid[b0(df)]) == ["P1"]


def test_figure4():
    df = table([(1, 1, [5000, 6000]), (1, 2, [500]), (1, 3, [2000]),
                (2, 2, [7000]), (2, 3, [3000, 5000])])
    # per exchange: only User 1
    assert sorted(set(df.pid[b0(df)])) == ["P1"]
    # shared by PID: Users 1 and 3 (User 3 totals exactly 10,000, so the rule must use >=)
    assert sorted(set(df.pid[b1(df)])) == ["P1", "P3"]
    # with a strict '>' as written in the paper's text, User 3 would not be flagged
    assert not (df.X_V2[df.pid == "P3"] > 10_000).any()


def test_small_fraud_threshold():
    # F below 10,000: the threshold becomes F itself
    df = table([(1, 1, [3000]), (1, 2, [1500])], F_known=3000)
    assert list(df.pid[b0(df)]) == ["P1"]


if __name__ == "__main__":
    test_figure3(); test_figure4(); test_small_fraud_threshold()
    print("Experiment 1: Figures 3 and 4 reproduced (3 tests passed)")
