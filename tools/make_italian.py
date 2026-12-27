# Downloads FreeDict Italian-English and writes data/italian.tsv.  Run:  python tools/make_italian.py
import io, json, sys, tarfile, urllib.request, xml.etree.ElementTree as ET

DB = "https://freedict.org/freedict-database.json"
FALLBACK = "https://download.freedict.org/dictionaries/ita-eng/2026.12.07/freedict-ita-eng-2026.12.07.src.tar.xz"
NS = "{http://www.tei-c.org/ns/1.0}"
STARTER = """ciao|হ্যালো|hello; hi
grazie|ধন্যবাদ|thank you
sì|হ্যাঁ|yes
no|না|no
acqua|পানি|water
pane|রুটি|bread
casa|বাড়ি|house; home
padre|বাবা|father
madre|মা|mother
fratello|ভাই|brother
sorella|বোন|sister
amico|বন্ধু|friend
scuola|স্কুল|school
libro|বই|book
penna|কলম|pen
porta|দরজা|door
sole|সূর্য|sun
luna|চাঁদ|moon
giorno|দিন|day
notte|রাত|night
io|আমি|I
tu|তুমি|you
noi|আমরা|we
latte|দুধ|milk
riso|ভাত|rice
pesce|মাছ|fish
mangiare|খাওয়া|to eat
bere|পান করা|to drink
andare|যাওয়া|to go
venire|আসা|to come"""

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "mk-dictionary"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def source_url():
    try:
        for d in json.loads(get(DB)):
            if d.get("name") == "ita-eng":
                return next(x["URL"] for x in d["releases"] if x["platform"] == "src")
    except Exception as err:
        print("using the known address:", type(err).__name__)
    return FALLBACK

def text(el):
    return " ".join("".join(el.itertext()).split())

print("Downloading ...")
with tarfile.open(fileobj=io.BytesIO(get(source_url())), mode="r:xz") as tar:
    name = next((n for n in tar.getnames() if n.endswith(".tei")), None) or sys.exit("No TEI file found.")
    root = ET.parse(tar.extractfile(name)).getroot()

words = {}
for entry in root.iter(NS + "entry"):
    orth = entry.find(f".//{NS}orth")
    pron = entry.find(f".//{NS}pron")
    quotes = [text(q) for c in entry.iter(NS + "cit") if c.get("type") == "trans" for q in c.findall(NS + "quote")]
    if orth is None or not quotes:
        continue
    w = words.setdefault(text(orth), [text(pron) if pron is not None else "", {}])
    w[1].update(dict.fromkeys(q for q in quotes if q))

own = [l.split("|") for l in STARTER.split("\n")]
known = {w for w, _, _ in own}
rows = [[w, words.get(w, [""])[0], bn, en] for w, bn, en in own]
rows += [[w, p, "", "; ".join(q)] for w, (p, q) in words.items() if w not in known]
with open("data/italian.tsv", "w", encoding="utf-8") as f:
    f.writelines("\t".join(c.replace("\t", " ") for c in r) + "\n" for r in rows)

notice = root.find(f".//{NS}availability")
with open("LICENSE-ITALIAN.txt", "w", encoding="utf-8") as f:
    f.write("Italian data (data/italian.tsv): FreeDict Italian-English (from WikDict / Wiktionary).\n"
            "https://freedict.org/  https://www.wikdict.com/\nModified: converted to TSV; Bangla added to a few words.\n\n"
            + (text(notice) if notice is not None else "License: CC BY-SA") + "\n")
print(len(rows), "words written to data/italian.tsv")
