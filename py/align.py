"""Split each town-name reading across its characters.
Readings per kanji from KANJIDIC2 (on, kun stem and full, nanori), in katakana, with rendaku on the first mora and a
final ッ for on-readings ending in ツ/チ/ク/キ. Kana in names map to themselves (ヶ/ケ → ケ/ガ/カ). 々 repeats.
A name is kept only if exactly one segmentation exists; at most one kanji may take an unlisted reading ('wild')."""
import csv, gzip, json, re, pathlib, functools
ROOT = pathlib.Path(__file__).resolve().parent.parent

H2K = {chr(c): chr(c + 0x60) for c in range(0x3041, 0x3097)}
def kata(s): return "".join(H2K.get(ch, ch) for ch in s)
NORM = str.maketrans({"ヂ": "ジ", "ヅ": "ズ", "ヲ": "オ", "ヶ": "ケ", "ヵ": "カ", "ヮ": "ワ"})
def norm(s): return s.translate(NORM)
DAK = dict(zip("カキクケコサシスセソタチツテトハヒフヘホ", "ガギグゲゴザジズゼゾダジズデドバビブベボ"))
HAN = dict(zip("ハヒフヘホ", "パピプペポ"))


def readings():
    p = ROOT / "data/readings.json"
    if p.exists():
        return {k: set(v) for k, v in json.loads(p.read_text()).items()}
    xml = gzip.open(pathlib.Path.home() / "projects/kage-lab/data/raw/kanjidic2.xml.gz", "rt", encoding="utf-8").read()
    R = {}
    for m in re.finditer(r"<character>(.*?)</character>", xml, re.S):
        c = m.group(1)
        lit = re.search(r"<literal>(.)</literal>", c).group(1)
        rs = set()
        for r in re.findall(r'<reading r_type="ja_on">([^<]*)</reading>', c):
            rs.add(norm(r))
        for r in re.findall(r'<reading r_type="ja_kun">([^<]*)</reading>', c) + re.findall(r"<nanori>([^<]*)</nanori>", c):
            r = kata(r.strip("-"))
            rs.add(norm(r.replace(".", ""))); rs.add(norm(r.split(".")[0]))
        rs.discard("")
        R[lit] = rs
    p.write_text(json.dumps({k: sorted(v) for k, v in R.items()}, ensure_ascii=False))
    return R


R = readings()


@functools.lru_cache(maxsize=None)
def variants(ch, first_free=True):
    base = set(R.get(ch, ()))
    out = set(base)
    for r in base:
        if r[0] in DAK: out.add(DAK[r[0]] + r[1:])
        if r[0] in HAN: out.add(HAN[r[0]] + r[1:])
        if len(r) >= 2 and r[-1] in "ツチクキ": out.add(r[:-1] + "ッ")
    return frozenset(out)


KANA_ALT = {"ケ": ("ケ", "ガ", "カ"), "ヶ": ("ケ", "ガ", "カ"), "ツ": ("ツ",), "ノ": ("ノ",)}


def align(name, reading, max_sol=2):
    """All segmentations (list of per-char readings), up to max_sol; 'wild' marks the one unlisted reading."""
    reading = norm(reading)
    n, L = len(name), len(reading)
    sols = []

    def rec(i, j, acc, wild):
        if len(sols) >= max_sol:
            return
        if i == n:
            if j == L: sols.append(list(acc))
            return
        ch = name[i]
        if "゠" <= ch <= "ヿ" or "぀" <= ch <= "ゟ":
            for k in KANA_ALT.get(norm(kata(ch)), (norm(kata(ch)),)):
                if reading.startswith(k, j):
                    acc.append(k); rec(i + 1, j + len(k), acc, wild); acc.pop()
            return
        cands = variants(name[i - 1]) if ch == "々" and i > 0 else variants(ch)
        for r in sorted(cands, key=len, reverse=True):
            if reading.startswith(r, j):
                acc.append(r); rec(i + 1, j + len(r), acc, wild); acc.pop()
        if not wild:
            for k in range(1, 5):
                if j + k <= L - (n - i - 1):
                    acc.append("*" + reading[j:j + k]); rec(i + 1, j + k, acc, True); acc.pop()

    rec(0, 0, [], False)
    # prefer solutions without a wild reading
    full = [s for s in sols if not any(r.startswith("*") for r in s)]
    return full if full else sols


CHOME = re.compile(r"[一二三四五六七八九十]+丁目$")


def rows():
    """Unique (city, town name) with reading and position; drops the 丁目 suffix and its number."""
    seen = {}
    with open(ROOT / "data/raw/latest.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            name, kana = r["大字町丁目名"], r["大字町丁目名カナ"]
            name = CHOME.sub("", name)
            kana = re.sub(r"\s*\d+$", "", kana).replace(" ", "")
            if not name or not kana or re.search(r"[0-9０-９A-Za-z]", name):
                continue
            key = (r["市区町村コード"], name)
            if key in seen:
                continue
            try:
                lat, lon = float(r["緯度"]), float(r["経度"])
            except ValueError:
                continue
            seen[key] = dict(pref=r["都道府県名"], city=r["市区町村名"], code=r["市区町村コード"], name=name, kana=kana, lat=lat, lon=lon)
    return list(seen.values())


if __name__ == "__main__":
    import collections
    rs = rows()
    print(len(rs), "unique towns")
    stat = collections.Counter()
    out = []
    for r in rs:
        s = align(r["name"], r["kana"])
        st = "unique" if len(s) == 1 else ("none" if not s else "ambiguous")
        stat[st] += 1
        if len(s) == 1:
            out.append(dict(r, seg="|".join(s[0])))
    print(stat)
    import pandas as pd
    pd.DataFrame(out).to_csv(ROOT / "data/aligned.csv", index=False)
    for r in out[:8] + out[50000:50008]:
        print(r["name"], r["kana"], r["seg"], r["pref"])
