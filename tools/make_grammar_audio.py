# Male Arabic mp3 for every form in the Grammar charts.  Run:  python tools/make_grammar_audio.py
import asyncio, hashlib, json, os, re
import edge_tts

FA, DA, KA, SU, FT, DT, KT = "\u064e", "\u064f", "\u0650", "\u0652", "\u064b", "\u064c", "\u064d"
ENDINGS = [DA+"و"+SU+"ن"+FA, FA+"ان"+KA, DT, KA+"ي"+SU+"ن"+FA, FA+"ي"+SU+"ن"+KA, FT+"ا", KT,
           FA+"ات"+DT, FA+"ت"+FA+"ان"+KA, FA+"ة"+DT, FA+"ات"+KT, FA+"ت"+FA+"ي"+SU+"ن"+KA, FA+"ة"+FT, FA+"ة"+KT]

async def main():
    index_path = "audio/ar/index.json"
    with open(index_path, encoding="utf-8") as f:
        done = json.load(f)
    with open("data/ism.tsv", encoding="utf-8-sig") as f:
        stems = [re.sub("[\u064b-\u0650\u0652]+$", "", l.split("\t")[0].strip()) for l in f if l.strip()]
    words = [s + e for s in stems for e in ENDINGS if s + e not in done]
    print(len(words), "forms to record")
    for i, word in enumerate(words, 1):
        name = hashlib.sha1(word.encode()).hexdigest()[:12] + ".mp3"
        try:
            await edge_tts.Communicate(word, "ar-SA-HamedNeural").save("audio/ar/" + name)
            done[word] = name
        except Exception as err:
            if os.path.exists("audio/ar/" + name):
                os.remove("audio/ar/" + name)
            print("failed (run again):", type(err).__name__)
        if i % 20 == 0 or i == len(words):
            with open(index_path, "w", encoding="utf-8") as f:
                json.dump(done, f, ensure_ascii=False)
            print(i, "/", len(words))

asyncio.run(main())
