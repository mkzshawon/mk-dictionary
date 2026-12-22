import re, json, gzip, sys

LINE = re.compile(r'^(\S+) (\S+) (?:\[\[(.*?)\]\]|\[(.*?)\]) /(.*)/\s*$')

def parse(line):
    m = LINE.match(line)
    if not m:
        return None
    trad, simp, v2, v1, body = m.groups()
    return {"trad": trad, "simp": simp,
            "pinyin": v2 if v2 is not None else v1,
            "en": body.split("/"), "bn": []}

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    op = gzip.open if src.endswith(".gz") else open
    with op(src, "rt", encoding="utf-8") as f:
        rows = [e for l in f if not l.startswith("#") and (e := parse(l))]

    def key(t, s, py):
        return t, s, py.replace(" ", "").replace("-", "")

    bn = {}
    with open("data/bangla.tsv", encoding="utf-8-sig") as f:
        for l in f:
            if l.strip():
                t, s, py, mean = l.rstrip("\n").split("\t")
                bn[key(t, s, py)] = mean.split(";")
    for e in rows:
        e["bn"] = bn.get(key(e["trad"], e["simp"], e["pinyin"]), [])
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    print(len(rows), "entries")
