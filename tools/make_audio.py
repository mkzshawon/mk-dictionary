# Makes a male Bangla mp3 for the first meaning of every line in data/bangla.tsv
# Run from the project folder:  python tools/make_audio.py
import asyncio, hashlib, json, os, unicodedata
import edge_tts

VOICE = "bn-BD-PradeepNeural"

async def main():
    os.makedirs("audio", exist_ok=True)
    index = {}
    with open("data/bangla.tsv", encoding="utf-8-sig") as f:
        words = [c[3].split(";")[0].strip() for c in (l.rstrip("\n").split("\t") for l in f) if len(c) >= 4]
    for word in dict.fromkeys(unicodedata.normalize("NFC", w) for w in words if w):
        name = hashlib.sha1(word.encode()).hexdigest()[:12] + ".mp3"
        path = os.path.join("audio", name)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            await edge_tts.Communicate(word, VOICE).save(path + ".part")
            os.replace(path + ".part", path)
            print(name, "ok")
        index[word] = name
    with open("audio/index.json", "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)
    print(len(index), "audio files ready")

asyncio.run(main())
