import json, subprocess, urllib.request

VARIJANTE = {"holofoil": "holofoil", "normal": "normal", "reverseholofoil": "reverse-holofoil"}

def novac(x, v):
    return (("{:,.0f}" if x >= 1000 else "{:.2f}").format(x)) + v

def nova_cijena(k):
    """TCGplayer market cijena; ako nije pouzdana, ostaje ona iz CSV-a."""
    if not k["id"] or not k["ungraded"] or k["valuta"] != "$":
        return k["csv"]
    try:
        req = urllib.request.Request("https://api.tcgdex.net/v2/en/cards/" + k["id"], headers={"User-Agent": "tidbyt-karte"})
        with urllib.request.urlopen(req, timeout=20) as r:
            tp = (json.load(r).get("pricing") or {}).get("tcgplayer") or {}
        c = float((tp.get(VARIJANTE.get(k["var"], "")) or {}).get("marketPrice") or 0)
    except Exception as e:
        print(k["ime"], "- no live price:", e)
        return k["csv"]
    # prevelika razlika najcesce znaci krivo spojenu kartu
    if c <= 0 or not k["csv"] / 3 <= c <= k["csv"] * 3:
        print(k["ime"], "- live price missing or suspicious:", c)
        return k["csv"]
    print(k["ime"], k["csv"], "->", c)
    return c

d = json.load(open("podaci.json"))
karte, ukupno = [], d["ukupno"]
for k in d["karte"]:
    c = nova_cijena(k)
    ukupno += (c - k["csv"]) * k["kol"]
    karte.append({"ime": k["ime"], "cijena": novac(c, k["valuta"]), "img": k["img"], "spr": k["spr"], "sw": k["sw"], "sh": k["sh"]})
try:
    s = json.load(open("stanje.json"))
    prije = s["prije"] if abs(s["sada"] - ukupno) < 0.005 else s["sada"]
except Exception:
    prije = ukupno
promjena = ""
if abs(ukupno - prije) >= 0.005:
    promjena = ("+" if ukupno > prije else "-") + novac(abs(ukupno - prije), d["valuta"])
kod = open("predlozak.txt").read()
kod = kod.replace("json_karte", json.dumps(karte)).replace("json_ukupno", json.dumps(novac(ukupno, d["valuta"]))).replace("json_promjena", json.dumps(promjena))
open("karte.star", "w").write(kod)
subprocess.run(["./pixlet", "render", "karte.star", "-d", "30000", "-o", "karte.webp"], check=True)
json.dump({"sada": ukupno, "prije": prije}, open("stanje.json", "w"))
