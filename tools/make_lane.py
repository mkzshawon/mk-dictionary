# Lane's Lexicon (Alpheios/Perseus XML) -> data/lane/*.json.  Run:  python tools/make_lane.py
import glob, json, os, re, subprocess, tempfile, xml.etree.ElementTree as ET

LIMIT = 45 * 1024 * 1024          # GitHub warns above 50 MB
ABC = "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"
clean = lambda s: " ".join(s.split())

src = os.path.join(tempfile.gettempdir(), "lane-src")
if not os.path.exists(src):
    subprocess.run(["git", "clone", "--depth", "1", "https://github.com/alpheios-project/lan", src], check=True)

letters = {}
for path in sorted(glob.glob(os.path.join(src, "db/lexica/ara/lan/u*.xml"))):
    for div in ET.parse(path).iter("div2"):
        head = div.find("head")
        if div.get("type") != "root" or head is None:
            continue
        root = clean("".join(head.itertext()))
        if not root:
            continue
        first = re.sub("[أإآٱء]", "ا", root)[0]
        entries = [[e.get("key", ""), clean("".join(e.itertext()))] for e in div.iter("entryFree")]
        letters.setdefault(first, {}).setdefault(root, []).extend(entries)

os.makedirs("data/lane", exist_ok=True)
index, batch, size, n = {}, {}, 0, 1

def save():
    with open(f"data/lane/lane-{n}.json", "w", encoding="utf-8") as f:
        json.dump(batch, f, ensure_ascii=False, separators=(",", ":"))

# pack as many whole letters into each file as fit under LIMIT
for letter in sorted(letters, key=lambda c: ABC.index(c) if c in ABC else 99):
    s = len(json.dumps(letters[letter], ensure_ascii=False).encode())
    if batch and size + s > LIMIT:
        save(); batch, size, n = {}, 0, n + 1
    batch.update(letters[letter]); size += s
    index[letter] = f"lane-{n}.json"
save()
with open("data/lane/index.json", "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False)
for p in sorted(glob.glob("data/lane/lane-*.json")):
    print(p, round(os.path.getsize(p) / 1048576, 1), "MB")
print(sum(map(len, letters.values())), "roots")
