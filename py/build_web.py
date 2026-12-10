"""web/data.json: per kanji (>=40 municipalities, top reading <=90%), municipality points with reading counts,
example town names per reading, and the geographic score; plus the Japan outline (Natural Earth, from kigo-lab)."""
import json, pathlib, sys
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from align import ROOT
from geo import table

t = table()
g = pd.read_csv(ROOT / "results/geo.csv")
g = g[g.z >= 3].sort_values("excess", ascending=False).head(60)
mun = t.groupby("code")[["lat", "lon"]].mean().round(2)
a = pd.read_csv(ROOT / "data/aligned.csv", dtype={"code": str})
K = {}
for row in g.itertuples():
    x = t[t.k == row.k]
    rs = list(x.r.value_counts().index[:4])
    pts = []
    for code, gg in x.groupby("code"):
        vc = gg.r.value_counts()
        pts.append([float(mun.loc[code, "lat"]), float(mun.loc[code, "lon"])] + [int(vc.get(r, 0)) for r in rs] + [int(vc.sum() - sum(vc.get(r, 0) for r in rs))])
    K[row.k] = dict(r=rs, p=pts, U=row.U, ex=row.excess, z=row.z, n=row.munis)
# example names per reading: one per prefecture, prefectures where the reading is most frequent first
from geo import base
cand = {}
for r in a.itertuples():
    for ch, sg in zip(r.name, r.seg.split("|")):
        if ch in K:
            b = base(sg)
            if b in K[ch]["r"]:
                cand.setdefault((ch, b), []).append((r.pref, r.name, r.kana))
for (ch, b), lst in cand.items():
    cnt = pd.Series([p for p, _, _ in lst]).value_counts()
    seen, ex = set(), []
    for pref in cnt.index:
        for p, n, kn in lst:
            if p == pref and pref not in seen:
                seen.add(pref); ex.append([n, kn, p]); break
        if len(ex) >= 5:
            break
    K[ch].setdefault("e", {})[b] = ex
rb = pd.read_csv(ROOT / "results/robust.csv").set_index("k")
for k in K:
    if k in rb.index:
        K[k]["rb"] = bool(rb.loc[k, "robust"]); K[k]["dw"] = rb.loc[k, "dropped"]
japan = json.loads((ROOT.parent / "kigo-lab/web/data.json").read_text())["japan"]
order = list(K)
out = dict(K=K, order=order, japan=japan, towns=int(len(a)))
(ROOT / "web/data.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print(len(K), "kanji;", len(json.dumps(out, ensure_ascii=False).encode()) // 1024, "KB; top:", "".join(order[:30]))
