"""Leave-one-word-out: for each mapped kanji, drop every town whose name contains the kanji's most frequent
two-character word (the kanji with its left or right neighbour, counted over municipalities), re-score, and repeat
once more (two words out). A pattern is 'robust' if z >= 3 after both removals."""
import json
import numpy as np, pandas as pd
from align import ROOT
from geo import base, score

a = pd.read_csv(ROOT / "data/aligned.csv", dtype={"code": str})
g = pd.read_csv(ROOT / "results/geo.csv")
g = g[g.z >= 3].sort_values("excess", ascending=False).head(60)
H = lambda c: "一" <= c <= "鿿"
rng = np.random.default_rng(1)


def records(k, drop):
    rec = []
    for r in a.itertuples():
        if k not in r.name or any(w in r.name for w in drop):
            continue
        for i, (ch, rd) in enumerate(zip(r.name, r.seg.split("|"))):
            if ch == k and not any(c.isdigit() for c in rd):
                rec.append((k, base(rd), r.code, r.pref, r.name[max(0, i - 1):i + 2]))
    return pd.DataFrame(rec, columns=["k", "r", "code", "pref", "ctx"])


def top_word(t, k, drop):
    cnt = {}
    for code, ctx in zip(t.code, t.ctx):
        i = ctx.index(k)
        for w in (ctx[max(0, i - 1):i + 1], ctx[i:i + 2]):
            if len(w) == 2 and all(H(c) for c in w) and w not in drop and not any(c in "町村区市" and c != k for c in w):
                cnt.setdefault(w, set()).add(code)
    return max(cnt, key=lambda w: len(cnt[w])) if cnt else None


rows = []
for row in g.itertuples():
    k, drop, zs = row.k, [], [row.z]
    for _ in range(2):
        t = records(k, drop)
        w = top_word(t, k, drop)
        if not w:
            break
        drop.append(w)
        t = records(k, drop)
        if t.code.nunique() < 20:
            zs.append(float("nan")); break
        u0, Hh, mu, sd, _ = score(t, rng, draws=200)
        zs.append(round((u0 - mu) / sd, 1))
    rows.append(dict(k=k, z=row.z, dropped="・".join(drop), z1=zs[1] if len(zs) > 1 else None, z2=zs[2] if len(zs) > 2 else None))
    print(rows[-1], flush=True)
r = pd.DataFrame(rows)
r["robust"] = (r.z1 >= 3) & (r.z2 >= 3)
r.to_csv(ROOT / "results/robust.csv", index=False)
print("robust", int(r.robust.sum()), "/", len(r), ":", "".join(r[r.robust].k), "| not:", "".join(r[~r.robust].k))
