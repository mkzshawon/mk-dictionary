# Male Arabic mp3 for the Lane headwords of chosen letters.  Run:  python tools/make_arabic_audio.py ك ل
import asyncio, hashlib, json, os, sys
import edge_tts

VOICE = "ar-SA-HamedNeural"

async def main(letters):
    os.makedirs("audio/ar", exist_ok=True)
    done = {}
    if os.path.exists("audio/ar/index.json"):
        with open("audio/ar/index.json", encoding="utf-8") as f:
            done = json.load(f)
    with open("data/lane/index.json", encoding="utf-8") as f:
        files = json.load(f)
    words = []
    for letter in letters:
        with open("data/lane/" + files[letter], encoding="utf-8") as f:
            for root, entries in json.load(f).items():
                if root.translate(str.maketrans("أإآٱء", "ااااا"))[0] == letter:
                    words += [e[0] for e in entries if e[0]]
    words = [w for w in dict.fromkeys(words) if w not in done]
    print(len(words), "words to record")
    for i, word in enumerate(words, 1):
        name = hashlib.sha1(word.encode()).hexdigest()[:12] + ".mp3"
        for attempt in range(5):
            try:
                await edge_tts.Communicate(word, VOICE).save("audio/ar/" + name)
                done[word] = name
                break
            except Exception as err:
                if os.path.exists("audio/ar/" + name):
                    os.remove("audio/ar/" + name)
                print("retry:", type(err).__name__)
                await asyncio.sleep(30)
        if i % 20 == 0 or i == len(words):
            with open("audio/ar/index.json", "w", encoding="utf-8") as f:
                json.dump(done, f, ensure_ascii=False)
            print(i, "/", len(words))

asyncio.run(main(sys.argv[1:] or ["ك"]))
