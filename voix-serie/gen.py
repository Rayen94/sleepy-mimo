import asyncio, json, os, re, sys, difflib
import edge_tts

SRC = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

VOIX = {
    "tn": {
        "saad":   ("ar-TN-HediNeural", "+0Hz",  "+2%"),
        "atay":   ("ar-TN-HediNeural", "-6Hz",  "+8%"),
        "dellaa": ("ar-TN-HediNeural", "-24Hz", "-10%"),
        "asba":   ("ar-TN-ReemNeural", "+4Hz",  "+2%"),
        "hood":   ("ar-TN-ReemNeural", "-20Hz", "-6%"),
    },
    "ma": {
        "saad":   ("ar-MA-JamalNeural", "+0Hz",  "+2%"),
        "atay":   ("ar-MA-JamalNeural", "-6Hz",  "+8%"),
        "dellaa": ("ar-MA-JamalNeural", "-24Hz", "-10%"),
        "asba":   ("ar-MA-MounaNeural", "+4Hz",  "+2%"),
        "hood":   ("ar-MA-MounaNeural", "-20Hz", "-6%"),
    },
}

data = json.load(open(SRC, encoding="utf-8"))
voix = VOIX[data["dialecte"]]


async def main():
    for l in data["lignes"]:
        v, pitch, rate = voix[l["who"]]
        for essai in range(4):
            try:
                await edge_tts.Communicate(l["text"], v, rate=rate, pitch=pitch).save(f"{OUT}/{l['id']}.mp3")
                print("ok", l["id"], v)
                break
            except Exception as e:
                print("retry", l["id"], repr(e)[:200])
                await asyncio.sleep(3)

asyncio.run(main())

# Contrôle : transcription Whisper pour repérer les mots avalés ou déformés
def norm(s):
    s = re.sub(r"[ً-ْـ]", "", s)
    s = re.sub(r"[أإآ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[^ء-ي ]", " ", s).split()

rapport = []
try:
    from faster_whisper import WhisperModel
    m = WhisperModel("turbo", device="cpu", compute_type="int8")
    for l in data["lignes"]:
        segs, _ = m.transcribe(f"{OUT}/{l['id']}.mp3", language="ar", beam_size=5)
        t = " ".join(s.text for s in segs).strip()
        score = difflib.SequenceMatcher(None, " ".join(norm(l["text"])), " ".join(norm(t))).ratio()
        rapport.append({"id": l["id"], "who": l["who"], "score": round(score, 2), "entendu": t})
        print(l["id"], round(score, 2), t)
except Exception as e:
    print("whisper indisponible", repr(e)[:300])
json.dump(rapport, open(f"{OUT}/rapport.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
