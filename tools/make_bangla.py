# Machine-translates the English meanings of data/arabic.tsv into Bangla.
# Run:  python tools/make_bangla.py      (safe to stop and run again)
import json, os, time
from deep_translator import GoogleTranslator

OUT = "data/bangla_gloss.json"
done = {}
if os.path.exists(OUT):
    with open(OUT, encoding="utf-8") as f:
        done = json.load(f)
words = {}
with open("data/arabic.tsv", encoding="utf-8-sig") as f:
    for line in f:
        cols = line.rstrip("\n").split("\t")
        if len(cols) == 4:
            for g in cols[3].split(";")[:4]:
                g = g.strip().lower()
                if g and g not in done:
                    words[g] = 1
todo = list(words)
print(len(todo), "meanings to translate")
tr = GoogleTranslator(source="en", target="bn")

def save():
    with open(OUT + ".part", "w", encoding="utf-8") as f:
        json.dump(done, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT + ".part", OUT)

def translate(batch):
    for attempt in range(4):
        try:
            out = (tr.translate("\n".join(batch)) or "").split("\n")
            if len(out) == len(batch):
                done.update((a, b.strip()) for a, b in zip(batch, out))
            elif len(batch) > 1:            # lines got merged: split the batch
                translate(batch[:len(batch) // 2])
                translate(batch[len(batch) // 2:])
            return
        except Exception as err:
            print("retry:", type(err).__name__)
            time.sleep(20 * (attempt + 1))

batch, size, count = [], 0, 0
for i, g in enumerate(todo):
    batch.append(g)
    size += len(g) + 1
    if size > 3000 or i == len(todo) - 1:
        translate(batch)
        count += len(batch)
        batch, size = [], 0
        save()
        print(count, "/", len(todo))
        time.sleep(1)
print("finished;", sum(g not in done for g in todo), "failed (run again to retry them)")
