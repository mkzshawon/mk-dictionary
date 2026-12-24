# Male Arabic mp3 for Lane headwords.  All letters:  python tools/make_arabic_audio.py all
# Chosen letters:  python tools/make_arabic_audio.py ك ل
import asyncio, hashlib, json, os, sys
import edge_tts

VOICE = "ar-SA-HamedNeural"
PARALLEL = 5          # lower this if "retry" messages keep appearing
INDEX = "audio/ar/index.json"

def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

async def main(letters):
    os.makedirs("audio/ar", exist_ok=True)
    done = load(INDEX) if os.path.exists(INDEX) else {}
    files = load("data/lane/index.json")
    if letters == ["all"]:
        letters = list(files)
    plain = str.maketrans("أإآٱء", "ااااا")
    words = {}
    for name in sorted({files[c] for c in letters if c in files}):
        for root, entries in load("data/lane/" + name).items():
            if root.translate(plain)[0] in letters:
                words.update((e[0], 1) for e in entries if e[0] and e[0] not in done)
    total, count = len(words), 0
    print(total, "words to record")
    queue = iter(words)

    def save_index():
        with open(INDEX + ".part", "w", encoding="utf-8") as f:
            json.dump(done, f, ensure_ascii=False)
        os.replace(INDEX + ".part", INDEX)

    async def worker():
        nonlocal count
        for word in queue:
            name = hashlib.sha1(word.encode()).hexdigest()[:12] + ".mp3"
            path = "audio/ar/" + name
            for attempt in range(4):
                try:
                    if not (os.path.exists(path) and os.path.getsize(path)):
                        await edge_tts.Communicate(word, VOICE).save(path + ".part")
                        os.replace(path + ".part", path)
                    done[word] = name
                    break
                except Exception as err:
                    print("retry:", type(err).__name__)
                    await asyncio.sleep(20 * (attempt + 1))
            count += 1
            if count % 50 == 0:
                save_index()
                print(count, "/", total)

    try:
        await asyncio.gather(*(worker() for _ in range(PARALLEL)))
    finally:
        save_index()
        if os.path.exists("audio/ar"):
            for f in os.listdir("audio/ar"):
                if f.endswith(".part"):
                    os.remove("audio/ar/" + f)
    missing = sum(w not in done for w in words)
    print("finished;", missing, "words failed (run again to retry them)")

asyncio.run(main(sys.argv[1:] or ["all"]))
