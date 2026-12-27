# Builds data/japanese.tsv (JMdict) and data/german.tsv (FreeDict).  Run:  python tools/make_more.py
import io, json, sys, tarfile, urllib.request, xml.etree.ElementTree as ET

JA = "https://github.com/scriptin/jmdict-simplified/releases"
DE = "https://download.freedict.org/dictionaries/deu-eng/1.9-fd1/freedict-deu-eng-1.9-fd1.src.tar.xz"
NS = "{http://www.tei-c.org/ns/1.0}"
GERMAN_LIMIT = 100000      # single-word headwords, shortest first, so the browser stays fast
STARTER = {
 "japanese": "水|পানি|water;ご飯|ভাত|cooked rice;家|বাড়ি|house;父|বাবা|father;母|মা|mother;友達|বন্ধু|friend;学校|স্কুল|school;本|বই|book;日|দিন|day;夜|রাত|night;私|আমি|I;食べる|খাওয়া|to eat;飲む|পান করা|to drink;行く|যাওয়া|to go;来る|আসা|to come;ありがとう|ধন্যবাদ|thank you;はい|হ্যাঁ|yes;いいえ|না|no;猫|বিড়াল|cat;犬|কুকুর|dog",
 "german": "Wasser|পানি|water;Brot|রুটি|bread;Haus|বাড়ি|house;Vater|বাবা|father;Mutter|মা|mother;Freund|বন্ধু|friend;Schule|স্কুল|school;Buch|বই|book;Tag|দিন|day;Nacht|রাত|night;ich|আমি|I;essen|খাওয়া|to eat;trinken|পান করা|to drink;gehen|যাওয়া|to go;kommen|আসা|to come;danke|ধন্যবাদ|thank you;ja|হ্যাঁ|yes;nein|না|no;Katze|বিড়াল|cat;Hund|কুকুর|dog",
}
KANA = dict(zip(
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ",
    ("a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo "
     "ya yu yo ra ri ru re ro wa o n ga gi gu ge go za ji zu ze zo da ji zu de do ba bi bu be bo pa pi pu pe po").split()))

def romaji(kana):
    out, double = "", False
    for ch in kana:
        if "ァ" <= ch <= "ヶ":
            ch = chr(ord(ch) - 0x60)                 # katakana -> hiragana
        if ch == "っ":
            double = True
        elif ch in "ゃゅょ" and out.endswith("i"):
            out = out[:-1] + ("" if out[:-1].endswith(("sh", "ch", "j")) else "y") + "auo"["ゃゅょ".index(ch)]
        elif ch == "ー":
            out += out[-1:]
        else:
            s = KANA.get(ch, ch)
            out += (s[0] if double else "") + s
            double = False
    return out

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "mk-dictionary"})
    return urllib.request.urlopen(req, timeout=300)

def write(lang, words):
    """words: {word: (pronunciation, [english, ...])}; the starter words go first"""
    rows, used = [], set()
    for item in STARTER[lang].split(";"):
        w, bn, en = item.split("|")
        pron = words.get(w, ("", []))[0]
        rows.append([w, pron, bn, en])
        used.add(w)
    rows += [[w, p, "", "; ".join(e)] for w, (p, e) in words.items() if w not in used]
    with open(f"data/{lang}.tsv", "w", encoding="utf-8") as f:
        f.writelines("\t".join(c.replace("\t", " ").replace("\n", " ") for c in r) + "\n" for r in rows)
    print(len(rows), "words written to", f"data/{lang}.tsv")

def japanese():
    print("Japanese: downloading JMdict ...")
    tag = get(JA + "/latest").geturl().rsplit("/", 1)[-1].replace("%2B", "+")
    blob = get(f"{JA}/download/{tag}/jmdict-eng-common-{tag}.json.tgz").read()
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        data = json.load(tar.extractfile(tar.getmembers()[0]))
    words = {}
    for e in data["words"]:
        kana = e["kana"][0]["text"]
        usually_kana = "uk" in e["sense"][0].get("misc", [])
        word = e["kanji"][0]["text"] if e["kanji"] and not usually_kana else kana
        gloss = [g["text"].replace(";", ",") for s in e["sense"][:4] for g in s["gloss"][:2]]
        entry = words.setdefault(word, (f"{kana} {romaji(kana)}", []))
        entry[1].extend(g for g in gloss if g not in entry[1])
    write("japanese", words)
    with open("LICENSE-JAPANESE.txt", "w", encoding="utf-8") as f:
        f.write("Japanese data (data/japanese.tsv): JMdict/EDICT, property of the Electronic Dictionary Research\n"
                "and Development Group (EDRDG), used under its licence: https://www.edrdg.org/edrdg/licence.html\n"
                "JSON edition: https://github.com/scriptin/jmdict-simplified  (CC BY-SA 4.0)\n"
                "Modified: common words only, converted to TSV, romaji and a few Bangla meanings added.\n")

def german():
    print("German: downloading FreeDict (a large file, please wait) ...")
    words, notice = {}, ""
    with tarfile.open(fileobj=io.BytesIO(get(DE).read()), mode="r:xz") as tar:
        name = next((n for n in tar.getnames() if n.endswith(".tei")), None) or sys.exit("No TEI file found.")
        for _, el in ET.iterparse(tar.extractfile(name)):
            if el.tag == NS + "availability":
                notice = " ".join("".join(el.itertext()).split())
            if el.tag != NS + "entry":
                continue
            orth = el.find(f".//{NS}orth")
            quotes = ["".join(q.itertext()).strip().replace(";", ",") for c in el.iter(NS + "cit")
                      if c.get("type") == "trans" for q in c.findall(NS + "quote")]
            word = "".join(orth.itertext()).strip() if orth is not None else ""
            if word and " " not in word and quotes:
                pron = el.find(f".//{NS}pron")
                entry = words.setdefault(word, (pron.text or "" if pron is not None else "", []))
                entry[1].extend(q for q in dict.fromkeys(quotes) if q and q not in entry[1])
            el.clear()
    starters = [s.split("|")[0] for s in STARTER["german"].split(";")]
    chosen = sorted(words, key=lambda w: (w not in starters, len(w), w))[:GERMAN_LIMIT]
    write("german", {w: (words[w][0], words[w][1][:6]) for w in sorted(chosen, key=str.lower)})
    with open("LICENSE-GERMAN.txt", "w", encoding="utf-8") as f:
        f.write("German data (data/german.tsv): FreeDict German-English, based on the Ding dictionary\n"
                "(TU Chemnitz, Frank Richter). https://freedict.org/  https://dict.tu-chemnitz.de/\n"
                "Modified: single words only, converted to TSV, a few Bangla meanings added.\n\n"
                + (notice or "License: GPL") + "\n")

for job in (japanese, german):
    if len(sys.argv) > 1 and job.__name__ not in sys.argv[1:]:
        continue
    try:
        job()
    except Exception as err:
        print(job.__name__, "failed:", type(err).__name__, err)
