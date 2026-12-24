#!/usr/bin/env python3
"""Sealed "burza" za Tidbyt. Cijene: TCGCSV (TCGplayer, USD), jednom dnevno.
  python3 burza.py --objavi   (na Macu: salje na tvoj GitHub, JAVNO)
  python3 burza.py --build    (radi ga GitHub svaki dan)
"""
import base64, csv, datetime as dt, glob, json, os, re, subprocess, sys, time, urllib.request

MAPA = os.path.dirname(os.path.abspath(__file__))
API = "https://tcgcsv.com/tcgplayer/3/"
ARHIVA = "https://tcgcsv.com/archive/tcgplayer/prices-%s.ppmd.7z"
DANI = [30, 27, 24, 21, 18, 14, 10, 7, 4, 1]
ZADANO = [["30th Celebration", "30th Celebration Elite Trainer Box", 2, 120.71], ["Astral Radiance", "Astral Radiance Premium Checklane Blister [Feraligatr]", 1, 28.53], ["Black Bolt", "Black Bolt Elite Trainer Box", 1, 162.4], ["Brilliant Stars", "Brilliant Stars Premium Checklane Blister [Hydreigon]", 3, 24.99], ["Brilliant Stars", "Brilliant Stars Premium Checklane Blister [Salamence]", 1, 17.45], ["Cosmic Eclipse", "Cosmic Eclipse Booster Box", 2, 4623.64], ["Crimson Invasion", "Crimson Invasion 3 Pack Blister [Lucario]", 1, 60.0], ["Detective Pikachu", "Detective Pikachu Case File", 1, 141.0], ["Fossil", "Fossil Booster Pack [Unlimited Edition]", 3, 343.7], ["Fusion Strike", "Fusion Strike Premium Checklane Blister [Rillaboom]", 2, 24.99], ["Jungle", "Jungle Booster Pack [Unlimited Edition]", 3, 335.22], ["Mega Evolution", "Mega Evolution Booster Box Case", 1, 1953.19], ["Paradox Rift", "Paradox Rift Single Pack Blister [Pineco]", 1, 10.89], ["Paradox Rift", "Paradox Rift Single Pack Blister [Sinistea]", 4, 10.84], ["Pitch Black", "Pitch Black Booster Box Case", 1, 990.33], ["Silver Tempest", "Silver Tempest Booster Pack", 1, 14.89], ["SV: 151", "151: Alakazam ex Collection", 5, 117.3], ["SV: 151", "151 Binder Collection", 5, 203.4], ["SV: 151", "151 Poster Collection", 17, 76.06], ["SV: 151", "151: Zapdos ex Collection", 7, 107.73], ["Triumphant", "Triumphant Blister Pack", 3, 1228.73], ["White Flare", "White Flare Booster Bundle", 6, 86.16], ["White Flare", "White Flare Tech Sticker Collection", 2, 41.4]]

WORKFLOW = '''name: karte
on:
  workflow_dispatch:
  schedule:
    - cron: "30 21 * * *"
permissions:
  contents: write
jobs:
  burza:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: which 7z || (sudo apt-get update && sudo apt-get install -y p7zip-full)
      - run: curl -sSfL https://github.com/tidbyt/pixlet/releases/download/v0.34.0/pixlet_0.34.0_linux_amd64.tar.gz | tar xz pixlet
      - run: python3 -m pip install --break-system-packages pillow || python3 -m pip install pillow
      - run: python3 burza.py --build
      - run: |
          git config user.name karte-bot
          git config user.email karte-bot@users.noreply.github.com
          git add karte.webp povijest.json mapa.json izvjestaj.txt
          git diff --cached --quiet || git commit -m "update"
          git push
'''

# ---------- zajednicko ----------
def broj(s):
    try:
        return float(re.sub(r"[^0-9.\-]", "", str(s or "")))
    except ValueError:
        return 0.0

def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("é", "e")).strip()

def citaj(ime, zadano):
    try:
        with open(ime) as f:
            return json.load(f)
    except Exception:
        return zadano

# ---------- Mac ----------
def stavke_iz_csv():
    files = []
    for d in (MAPA, os.path.expanduser("~/Downloads")):
        files += glob.glob(os.path.join(d, "*sealed*.csv"))
    if not files:
        return ZADANO
    put = max(files, key=os.path.getmtime)
    print("CSV:", put)
    out = []
    with open(put, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            st = next((x for x in r if x and x.startswith("Market Price")), None)
            c = broj(r.get("Price Override")) or broj(r.get(st) if st else "")
            kol = int(broj(r.get("Quantity")))
            if (r.get("Watchlist") or "").lower() != "true" and c > 0 and kol > 0 and not (r.get("Card Number") or "").strip():
                out.append([r["Set"].strip(), r["Product Name"].strip(), kol, c])
    return out

def objavi():
    izlaz = os.path.join(MAPA, "github")
    if not os.path.isdir(os.path.join(izlaz, ".git")):
        sys.exit("Folder 'github' not found. Run this inside tidbyt-karte.")
    def run(*a, check=True):
        return subprocess.run(a, cwd=izlaz, check=check)
    git = ("git", "-c", "user.name=karte", "-c", "user.email=karte@users.noreply.github.com")
    run("git", "fetch", "-q")
    run("git", "reset", "-q", "--hard", "origin/main")
    os.makedirs(os.path.join(izlaz, ".github", "workflows"), exist_ok=True)
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        kod = f.read()
    stavke = stavke_iz_csv()
    for ime, tekst in (("burza.py", kod), ("sealed.json", json.dumps(stavke)),
                       (os.path.join(".github", "workflows", "karte.yml"), WORKFLOW),
                       (".gitignore", "pixlet\nkarte.star\narh/\n*.7z\n")):
        with open(os.path.join(izlaz, ime), "w", encoding="utf-8") as f:
            f.write(tekst)
    run("git", "add", "-A")
    run(*git, "commit", "-q", "-m", "sealed burza", check=False)
    run("git", "push", "-q")
    run("gh", "workflow", "run", "karte.yml", check=False)
    print("Sent %d sealed products. The display updates in a few minutes." % len(stavke))

# ---------- GitHub ----------
def dohvati(url):
    time.sleep(0.15)
    req = urllib.request.Request(url, headers={"User-Agent": "tidbyt-karte/1.0.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def api(put):
    return json.loads(dohvati(API + put))["results"]

def ime_seta(g):
    return norm(re.sub(r"^[A-Z0-9]+(:| -) ", "", g))

def nadji(stavka, grupe, cache):
    """Spaja proizvod iz CSV-a s TCGplayer proizvodom: ime + provjera cijene."""
    set_, ime, _, csv_c = stavka
    s = norm(set_.split(": ")[-1])
    kand = [g for g in grupe if ime_seta(g["name"]) == s] or [g for g in grupe if s in ime_seta(g["name"])]
    trazim = set(norm(ime).split())
    bez = trazim - {"unlimited", "edition"}
    najbolji = None
    for g in kand:
        gid = g["groupId"]
        if gid not in cache:
            cache[gid] = (api("%d/products" % gid), api("%d/prices" % gid))
        proizvodi, cijene = cache[gid]
        for p in proizvodi:
            if any(e.get("name") == "Number" for e in p.get("extendedData", [])) or "code card" in p["name"].lower():
                continue
            t = set(norm(p["name"]).split())
            slicnost = max(len(x & t) / len(x | t) for x in (trazim, bez))
            for c in cijene:
                m = c.get("marketPrice") or 0
                if c["productId"] != p["productId"] or not m or slicnost < 0.6 or not 0.6 <= m / csv_c <= 1.6:
                    continue
                ocjena = (slicnost, -abs(m / csv_c - 1))
                if not najbolji or ocjena > najbolji[0]:
                    najbolji = (ocjena, {"pid": p["productId"], "gid": gid, "sub": c["subTypeName"],
                                         "slika": p.get("imageUrl") or "", "tcg": p["name"]})
    return najbolji[1] if najbolji else None

def povijest_dopuni(povijest, mapa, danas):
    potrebne = {(m["gid"], m["pid"], m["sub"]) for m in mapa.values()}
    for d in DANI:
        dan = (danas - dt.timedelta(days=d)).isoformat()
        stari = povijest.get(dan)
        if stari is not None and all(str(p) in stari for _, p, _ in potrebne):
            continue
        try:
            os.makedirs("arh", exist_ok=True)
            put = os.path.join("arh", dan + ".7z")
            with open(put, "wb") as f:
                f.write(dohvati(ARHIVA % dan))
            subprocess.run(["7z", "x", "-y", "-oarh", put, "-ir!prices"], check=True, stdout=subprocess.DEVNULL)
        except Exception as e:
            print("no archive for", dan, e)
            continue
        zapis = povijest.setdefault(dan, {})
        for gid, pid, sub in potrebne:
            try:
                with open(os.path.join("arh", dan, "3", str(gid), "prices")) as f:
                    for c in json.load(f)["results"]:
                        if c["productId"] == pid and c["subTypeName"] == sub and c.get("marketPrice"):
                            zapis[str(pid)] = c["marketPrice"]
            except Exception:
                pass

def novac(x):
    return (("{:,.0f}" if x >= 1000 else "{:.2f}" if x < 100 else "{:.0f}").format(x)) + "$"

def posto(p):
    if p is None:
        return "--"
    return "0.0%" if abs(p) < 0.05 else "%+.1f%%" % p

def boja(p):
    return "#888" if p is None or abs(p) < 0.05 else ("#3d5" if p > 0 else "#f44")

def kratko(set_, ime):
    s = set_.split(": ")[-1]
    n = re.sub(r"\[(Unlimited Edition)\]", "", ime)
    n = n.replace(s, "").strip(" :")
    for a, b in (("Premium Checklane Blister", "Blister"), ("Single Pack Blister", "Blister"), ("3 Pack Blister", "3pk"),
                 ("Elite Trainer Box", "ETB"), ("Booster Box Case", "Case"), ("Booster Bundle", "Bundle"),
                 ("Booster Box", "Box"), ("Booster Pack", "Pack"), ("Blister Pack", "Blister"), (" Collection", "")):
        n = n.replace(a, b)
    m = re.search(r"\[(.+?)\]", n)
    if m:
        n = m.group(1)
    elif " ex" in n:
        n = n.replace(" ex", "")
    n = n.strip()
    if n in ("", "ETB", "Pack", "Box", "Case", "Bundle", "Blister", "3pk"):
        n = (s[:9 - len(n)].strip() + " " + n).strip()
    return s, n

# (red 1, red 2 za veliki ekran, naziv na listi do 16 znakova)
NAZIVI = {
 "30th Celebration Elite Trainer Box": ("30th Celeb", "ETB", "30th Celeb ETB"),
 "Astral Radiance Premium Checklane Blister [Feraligatr]": ("Astral Rad", "Feraligatr", "Astr. Feraligatr"),
 "Black Bolt Elite Trainer Box": ("Black Bolt", "ETB", "Black Bolt ETB"),
 "Brilliant Stars Premium Checklane Blister [Hydreigon]": ("Brill Star", "Hydreigon", "Brill. Hydreigon"),
 "Brilliant Stars Premium Checklane Blister [Salamence]": ("Brill Star", "Salamence", "Brill. Salamence"),
 "Cosmic Eclipse Booster Box": ("Cosmic Ecl", "BB", "Cosmic Ecl. BB"),
 "Crimson Invasion 3 Pack Blister [Lucario]": ("Crimson In", "Lucario 3p", "Crimson Lucario"),
 "Detective Pikachu Case File": ("Detective", "Case File", "Detective Case"),
 "Fossil Booster Pack [Unlimited Edition]": ("Fossil", "Pack", "Fossil Pack"),
 "Fusion Strike Premium Checklane Blister [Rillaboom]": ("Fusion Str", "Rillaboom", "Fusion Rillaboom"),
 "Jungle Booster Pack [Unlimited Edition]": ("Jungle", "Pack", "Jungle Pack"),
 "Mega Evolution Booster Box Case": ("Mega Evo", "BB Case", "Mega Evo BB Case"),
 "Paradox Rift Single Pack Blister [Pineco]": ("Paradox", "Pineco", "Paradox Pineco"),
 "Paradox Rift Single Pack Blister [Sinistea]": ("Paradox", "Sinistea", "Paradox Sinistea"),
 "Pitch Black Booster Box Case": ("PitchBlack", "BB Case", "PitchBlk BB Case"),
 "Silver Tempest Booster Pack": ("Silver Tmp", "Pack", "Silver Temp Pack"),
 "151: Alakazam ex Collection": ("151", "Alakazam", "151 Alakazam"),
 "151 Binder Collection": ("151", "Binder", "151 Binder"),
 "151 Poster Collection": ("151", "Poster", "151 Poster"),
 "151: Zapdos ex Collection": ("151", "Zapdos", "151 Zapdos"),
 "Triumphant Blister Pack": ("Triumphant", "Blister", "Triumph. Blister"),
 "White Flare Booster Bundle": ("WhiteFlare", "Bundle", "WhiteFlare Bndl"),
 "White Flare Tech Sticker Collection": ("WhiteFlare", "Tech Stick", "WhiteFlare Tech"),
}
SETOVI = {"30th Celebration": "30th Celeb.", "Astral Radiance": "Astral Rad.", "Brilliant Stars": "Brill. Stars",
          "Cosmic Eclipse": "Cosmic Ecl.", "Crimson Invasion": "Crimson Inv.", "Detective Pikachu": "Detective P.",
          "Fusion Strike": "Fusion Strk", "Silver Tempest": "Silver Temp.", "Mega Evolution": "Mega Evo"}

def boja_cijene(p):
    return "#fd0" if p is None or abs(p) < 0.05 else boja(p)

# Pokemon uz proizvod: prvo po imenu proizvoda, inace maskota seta
PO_IMENU = {"Feraligatr": 160, "Hydreigon": 635, "Salamence": 373, "Lucario": 448, "Rillaboom": 812,
            "Pineco": 204, "Sinistea": 854, "Alakazam": 65, "Zapdos": 145, "Poster": 150, "Binder": 151}
PO_SETU = {"30th": 25, "Black Bolt": 644, "White Flare": 643, "Cosmic Eclipse": 493, "Detective": 25,
           "Fossil": 142, "Jungle": 123, "Mega Evolution": 448, "Pitch Black": 491, "Silver Tempest": 249,
           "Triumphant": 94, "151": 151}

def pokemon_za(set_, ime):
    for tablica, gdje in ((PO_IMENU, ime), (PO_SETU, set_ + " " + ime)):
        for k, v in tablica.items():
            if k.lower() in gdje.lower():
                return v
    return 25

def sprite(pid, sirina, visina):
    for put in ("versions/generation-v/black-white/animated/%d.gif", "other/showdown/%d.gif", "%d.png"):
        try:
            data = dohvati(SPRITE + put % pid)
        except Exception:
            continue
        if data[:3] == b"GIF":
            w, h = int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
        else:
            w, h = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        f = min(sirina / w, visina / h)
        return [base64.b64encode(data).decode(), max(1, int(w * f)), max(1, int(h * f))]
    print("no sprite", pid)
    return None

# Tidbyt s ovim firmwareom mijenja boje (crveno -> zeleno -> plavo), pa ih unaprijed okrenemo
ZAMJENA_BOJA = True

def okreni_boje(put):
    from PIL import Image
    im = Image.open(put)
    slike, trajanja = [], []
    for i in range(im.n_frames):
        im.seek(i)
        im.load()
        r, g, b = im.convert("RGB").split()
        slike.append(Image.merge("RGB", (g, b, r)))
        trajanja.append(im.info.get("duration", 100))
    slike[0].save(put, "WEBP", save_all=True, append_images=slike[1:], duration=trajanja, loop=0, lossless=True)

def nazivi(set_, ime):
    if ime in NAZIVI:
        return NAZIVI[ime]
    s, n = kratko(set_, ime)
    return (s[:10], n[:10], (s + " " + n)[:16])

SPRITE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/"
# najljepsi za ekran (PokeAPI brojevi); svaki dan druga cetiri
PARADA = [6, 25, 94, 249, 150, 384, 197, 448, 145, 65, 149, 151, 144, 146, 250, 196]

def parada(danas):
    out = []
    for i in range(4):
        pid = PARADA[(danas.toordinal() * 4 + i) % len(PARADA)]
        try:
            data = dohvati(SPRITE + "versions/generation-v/black-white/animated/%d.gif" % pid)
            w, h = int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
            f = min(32 / w, 32 / h)
            out.append([base64.b64encode(data).decode(), max(1, int(w * f)), max(1, int(h * f))])
        except Exception as e:
            print("no sprite", pid, e)
    return out

STAR = r"""
load("encoding/base64.star", "base64")
load("render.star", "render")
D = json.decode(PODACI)

def txt(s, c = "#fff"):
    return render.Text(s, font = "tom-thumb", color = c)

def graf(g, w, h, c):
    if len(g) < 2:
        return render.Box(width = w, height = h)
    return render.Plot(data = [(float(i), float(v)) for i, v in enumerate(g)], width = w, height = h, color = c)

def ukupno():
    u = D["u"]
    return render.Column(children = [
        render.Row(expanded = True, main_align = "space_between", children = [txt("SEALED", "#6cf"), txt(u["d7"], u["b7"])]),
        render.Text(u["c"], font = "6x13", color = u["cb"]),
        graf(u["g"], 64, 13, u["b7"]),
    ])

def mover(m):
    p = m["pk"]
    art = render.Box(width = 22, height = 32, child = render.Image(src = base64.decode(p[0]), width = p[1], height = p[2])) if p else render.Box(width = 22, height = 32)
    return render.Row(children = [art, render.Padding(pad = (2, 0, 0, 0), child = render.Column(children = [
        txt(m["n"]),
        txt(m["n2"]),
        txt(m["c"], m["cb"]),
        txt(m["d7"], m["b7"]),
        graf(m["g"], 40, 8, m["b7"]),
    ]))])

def red(lijevo, desno, c):
    return render.Box(width = 64, height = 6, child = render.Row(expanded = True, main_align = "space_between", children = [txt(lijevo[:12]), txt(desno, c)]))

def stavka(r):
    return render.Column(children = [
        txt(r[0][:16]),
        render.Box(width = 64, height = 8, child = render.Row(expanded = True, main_align = "space_between", children = [txt(r[1], r[4]), txt(r[2], r[3])])),
    ])

def par_pokemona(p):
    return render.Row(children = [render.Box(width = 32, height = 32, child = render.Image(src = base64.decode(x[0]), width = x[1], height = x[2])) for x in p])

def main():
    P = D["parada"]
    frames = [ukupno()] * 25
    for m in D["movers"]:
        frames += [mover(m)] * 20
    frames += [render.Column(children = [txt("SETS 7D %", "#6cf"), render.Box(width = 1, height = 2)] + [red(s[0], s[1], s[2]) for s in D["setovi"]])] * 25
    if P[:2]:
        frames += [par_pokemona(P[:2])] * 15
    L = D["lista"]
    stranice = (len(L) + 1) // 2
    for i in range(stranice):
        par = [stavka(r) for r in L[i * 2:i * 2 + 2]]
        frames += [render.Column(children = [par[0], render.Box(width = 64, height = 4)] + par[1:])] * 25  # 2.5 s per page
    if P[2:]:
        frames += [par_pokemona(P[2:])] * 15
    return render.Root(delay = 100, show_full_animation = True, child = render.Animation(children = frames))
"""

def build():
    stavke = citaj("sealed.json", [])
    mapa = citaj("mapa.json", {})
    povijest = citaj("povijest.json", {})
    povijest.pop("sada", None); povijest.pop("prije", None)
    danas = dt.datetime.now(dt.timezone.utc).date()
    grupe, cache = api("groups"), {}
    for st in stavke:
        kljuc = st[0] + "|" + st[1]
        if kljuc not in mapa:
            try:
                m = nadji(st, grupe, cache)
                if m:
                    mapa[kljuc] = m
            except Exception as e:
                print("match failed", st[1], e)
    for gid in {m["gid"] for m in mapa.values()}:
        if gid not in cache:
            cache[gid] = (None, api("%d/prices" % gid))
    povijest_dopuni(povijest, mapa, danas)

    def stara(pid, dana):
        granica = (danas - dt.timedelta(days=dana)).isoformat()
        for dan in sorted((d for d in povijest if d <= granica), reverse=True):
            if pid in povijest[dan]:
                return povijest[dan][pid]
        return None

    redovi, izvjestaj = [], []
    for set_, ime, kol, csv_c in stavke:
        m = mapa.get(set_ + "|" + ime)
        cijena, pid = csv_c, None
        if m:
            for c in cache[m["gid"]][1]:
                if c["productId"] == m["pid"] and c["subTypeName"] == m["sub"] and c.get("marketPrice"):
                    cijena, pid = c["marketPrice"], str(m["pid"])
        if pid:
            povijest.setdefault(danas.isoformat(), {})[pid] = cijena
        s, n = kratko(set_, ime)
        r = {"set": s, "pk": pokemon_za(set_, ime), "l": nazivi(set_, ime), "kol": kol, "c": cijena, "s7": None, "s30": None, "g": [], "m": m if pid else None}
        if pid:
            r["s7"], r["s30"] = stara(pid, 7), stara(pid, 30)
            r["g"] = [povijest[d][pid] for d in sorted(povijest) if pid in povijest[d]]
        r["p7"] = (cijena / r["s7"] - 1) * 100 if r["s7"] else None
        redovi.append(r)
        izvjestaj.append("%s | %s | %s | csv %.2f | now %.2f | 7d %s" % ("OK " if pid else "NOT FOUND", ime, m["tcg"] if pid else "-", csv_c, cijena, posto(r["p7"])))

    def promjena(lista, polje):
        a = sum(r["c"] * r["kol"] for r in lista if r[polje])
        b = sum(r[polje] * r["kol"] for r in lista if r[polje])
        return (a / b - 1) * 100 if b else None

    movers = []
    for r in sorted((r for r in redovi if r["p7"] is not None), key=lambda r: -abs(r["p7"]))[:4]:
        movers.append({"n": r["l"][0], "n2": r["l"][1], "pk": sprite(r["pk"], 22, 32), "c": novac(r["c"]), "cb": boja_cijene(r["p7"]),
                       "d7": posto(r["p7"]), "b7": boja(r["p7"]), "g": r["g"]})
    setovi = []
    for s in {r["set"] for r in redovi}:
        p = promjena([r for r in redovi if r["set"] == s], "s7")
        if p is not None:
            setovi.append((p, s))
    setovi = [[SETOVI.get(s, s), "%+.0f" % p, boja(p)] for p, s in sorted(setovi, reverse=True)[:4]]
    dani = sorted(povijest)
    zbroj = []
    for d in dani:
        zbroj.append(sum(povijest[d].get(str(r["m"]["pid"]), r["c"]) * r["kol"] if r["m"] else r["c"] * r["kol"] for r in redovi))
    p7 = promjena(redovi, "s7")
    podaci = {"u": {"c": novac(sum(r["c"] * r["kol"] for r in redovi)), "d7": posto(p7), "b7": boja(p7), "cb": boja_cijene(p7), "g": zbroj},
              "movers": movers, "setovi": setovi, "parada": parada(danas),
              "lista": [[r["l"][2], novac(r["c"]), posto(r["p7"]), boja(r["p7"]), boja_cijene(r["p7"])]
                        for r in sorted(redovi, key=lambda r: -(r["p7"] if r["p7"] is not None else -999))]}
    kod = 'load("encoding/json.star", "json")\nPODACI = %s\n' % json.dumps(json.dumps(podaci)) + STAR
    with open("karte.star", "w") as f:
        f.write(kod)
    subprocess.run(["./pixlet", "render", "karte.star", "-d", "60000", "-o", "karte.webp"], check=True)
    if ZAMJENA_BOJA:
        okreni_boje("karte.webp")
    for ime, sadrzaj in (("povijest.json", povijest), ("mapa.json", mapa)):
        with open(ime, "w") as f:
            json.dump(sadrzaj, f)
    with open("izvjestaj.txt", "w") as f:
        f.write("\n".join(izvjestaj) + "\n")
    print("\n".join(izvjestaj))

if __name__ == "__main__":
    if "--build" in sys.argv:
        build()
    elif "--objavi" in sys.argv:
        objavi()
    else:
        print(__doc__)
