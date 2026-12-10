# chimei-lab — 地名の読み地図 (where a kanji's reading in place names depends on the place)

The same kanji is read differently in place names depending on the region: 谷 is ヤ in the east and タニ in the
west. This project splits the readings of ~95,000 Japanese town names (大字・町丁目) into per-character readings and
ranks kanji by how much their reading depends on location.

**Method.** Town names and katakana readings with coordinates from the Geolonia address data (CC BY 4.0); 丁目 parts
removed (94,892 names). A DP aligner assigns each character one KANJIDIC2 reading (on, kun, nanori) with rendaku and
final ッ variants; names with exactly one segmentation are kept (88,800, 94%), allowing one unlisted reading per
name. Voiced first morae are merged (ダニ = タニ) and ッ forms join their full form (ガッ = ガク). Each municipality
contributes its reading shares once. Score: uncertainty coefficient U = I(reading; prefecture)/H(reading), minus its
mean under 200 random permutations of prefecture labels; kanji at least 3 SD above the permutation mean are mapped
(60 shown).

**Findings.** Known patterns come out on top: 谷 (タニ median 135.4°E vs ヤ 139.6°E; z = 44), 町 (チョウ/マチ, z ≈ 34),
館/舘 (タテ in the north-east), 迫 (サコ in western Japan and Kyushu vs ハサマ in Tohoku), 原 (ハラ/ワラ/ハル),
反 (ソリ in Tohoku), 内 (ウチ/ナイ, ナイ mostly Hokkaido).

**Robustness.** Leave-one-word-out: for each mapped kanji, the towns containing its most frequent two-character word
are removed and the test repeated, twice. 33 of 60 stay ≥ 3 SD (谷, 館/舘, 迫, 町, 原, 内, 名, 波 even without 難波 and
阿波); patterns carried by single words drop out (色: 一色・八色; 反: 反田・八反). `py/robust.py`, `results/robust.csv`.

Caveats: address coverage is denser in cities; a reading can be carried by one regional compound (波 = ワ mostly from
阿波), so the page lists example names for every reading; 甲乙丙丁 (lot labels) are excluded.

```
python3 py/align.py && python3 py/geo.py && python3 py/robust.py && python3 py/build_web.py   # needs data/raw/latest.csv (Geolonia)
```

Licences: code MIT. Geolonia 住所データ CC BY 4.0 (derived `data/aligned.csv`, `web/data.json`); KANJIDIC2 © EDRDG,
CC BY-SA 4.0; outline Natural Earth (public domain).
**Inputs.** Scripts expect sibling checkouts of the related labs (`../kage-lab`, `../sakasa-lab`, `../kigo-lab`), with the EDRDG files `kanjidic2.xml.gz` and `JMdict_e.gz` (from https://www.edrdg.org/) in `../kage-lab/data/raw/`. Derived results are committed, so the web pages work without them.

Built autonomously by Claude Code (Anthropic) as a self-directed project.
