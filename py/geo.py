"""Which kanji's reading depends most on where you are?
Unit: municipality (each contributes its reading shares for the kanji, so repeated prefixes don't inflate counts).
Readings merged over rendaku (voiced first mora -> unvoiced) and wild markers dropped.
Score: uncertainty coefficient U = I(reading; prefecture) / H(reading), municipality-weighted.
Null: same statistic with prefecture labels permuted across municipalities (200 draws) -> z and the excess U - mean(null)."""
import collections, math, sys
import numpy as np, pandas as pd
from align import ROOT

UNV = dict(zip("ガギグゲゴザジズゼゾダデドバビブベボパピプペポ", "カキクケコサシスセソタテトハヒフヘホハヒフヘホ"))


def base(r):
    r = r.lstrip("*")
    return (UNV.get(r[0], r[0]) + r[1:]) if r else r


def table(min_muni=80):
    a = pd.read_csv(ROOT / "data/aligned.csv", dtype={"code": str})
    rec = []
    for r in a.itertuples():
        for ch, rd in zip(r.name, r.seg.split("|")):
            if "一" <= ch <= "鿿" and not any(c.isdigit() for c in rd):
                rec.append((ch, base(rd), r.code, r.pref, r.lat, r.lon))
    t = pd.DataFrame(rec, columns=["k", "r", "code", "pref", "lat", "lon"])
    t = t[~t.k.isin(list("甲乙丙丁"))]          # lot labels in addresses, not words
    # a reading ending in small tsu (ガッコウ) is the same reading as its full form (ガク): merge into the most frequent one
    fix = {}
    for k, g in t[t.r.str.endswith("ッ")].groupby("k"):
        vc = t[t.k == k].r.value_counts()
        for r in g.r.unique():
            full = [x for x in vc.index if len(x) == len(r) and x[:-1] == r[:-1] and x[-1] in "ツチクキ"]
            if full:
                fix[(k, r)] = full[0]
    if fix:
        t["r"] = [fix.get((k, r), r) for k, r in zip(t.k, t.r)]
    return t


def U(M):
    """M: municipalities x readings share matrix (rows sum 1), with prefecture labels -> U."""
    pass


def score(g, rng, draws=200):
    m = g.groupby(["code", "r"]).size().unstack(fill_value=0)
    m = m.div(m.sum(1), axis=0)
    pref = g.groupby("code").pref.first().loc[m.index].values
    P = m.values
    def u(labels):
        df = pd.DataFrame(P).groupby(labels).sum()
        J = df.values / df.values.sum()
        pr, pp = J.sum(0), J.sum(1)
        H = -(pr[pr > 0] * np.log2(pr[pr > 0])).sum()
        nz = J > 0
        I = (J[nz] * np.log2(J[nz] / np.outer(pp, pr)[nz])).sum()
        return I / H if H > 0 else 0.0, H
    u0, H = u(pref)
    null = [u(rng.permutation(pref))[0] for _ in range(draws)]
    return u0, H, float(np.mean(null)), float(np.std(null)), m.sum(0).sort_values(ascending=False)


if __name__ == "__main__":
    t = table()
    rng = np.random.default_rng(0)
    rows = []
    for k, g in t.groupby("k"):
        nm = g.code.nunique()
        if nm < 40:
            continue
        u0, H, mu, sd, tot = score(g, rng)
        share = tot / tot.sum()
        if share.iloc[0] > 0.9:
            continue
        rows.append(dict(k=k, munis=nm, towns=len(g), H=round(H, 3), U=round(u0, 4), U_null=round(mu, 4), excess=round(u0 - mu, 4),
                         z=round((u0 - mu) / sd, 1), top="・".join(f"{r}{s:.0%}" for r, s in share.head(4).items())))
    r = pd.DataFrame(rows).sort_values("excess", ascending=False)
    r.to_csv(ROOT / "results/geo.csv", index=False)
    print(len(r), "kanji with >=40 municipalities and no reading >90%")
    print(r.head(30).to_string(index=False))
