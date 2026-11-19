from flask import Flask, jsonify, request
from flask_cors import CORS
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import re
import time

from cars import (
    VOZILA, scrape_cars,
    DEFAULT_MIN_PRICE, DEFAULT_MAX_PRICE, DEFAULT_MIN_YEAR, DEFAULT_MAX_KM,
)
from tech import scrape_tech, TOP_N as TECH_TOP_N

app = Flask(__name__)
CORS(app)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "bs,hr,sr;q=0.9,en;q=0.8",
}

def parse_cijena(tekst):
    if not tekst:
        return None
    # ukloni decimale (npr. ",00" ili ".00" na kraju) prije čišćenja separatora hiljada
    tekst = re.sub(r"[.,]\d{2}(?=\D*$)", "", tekst)
    broj = re.sub(r"[^\d]", "", tekst)
    return int(broj) if broj else None


MESECI = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "maj": 5, "jun": 6,
    "jul": 7, "avg": 8, "sep": 9, "okt": 10, "nov": 11, "dec": 12,
}


def parse_vrijeme(tekst, now=None):
    # Vrati unix vrijeme objave (sekunde) da se oglasi mogu porediti.
    # Relativni tekst ("prije 3 h", "prije 2 dana") racuna unazad od sada.
    # "12 okt 17:56" nema godinu: ako taj dan jos nije prosao ove godine, uzima se prosli godina.
    if not tekst:
        return None
    now = now or datetime.now()
    raw = str(tekst).strip()
    t = raw.lower()
    for a, b in (("č", "c"), ("ć", "c"), ("š", "s"), ("ž", "z"), ("đ", "dj")):
        t = t.replace(a, b)

    iso = raw.replace("Z", "+00:00")
    if re.match(r"\d{4}-\d{2}-\d{2}", iso):
        try:
            return int(datetime.fromisoformat(iso).timestamp())
        except ValueError:
            pass

    m = re.search(r"(\d{1,2})[./](\d{1,2})[./](\d{2,4})(?:\D+(\d{1,2}):(\d{2}))?", raw)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        try:
            return int(datetime(y, mo, d, int(m.group(4) or 0), int(m.group(5) or 0)).timestamp())
        except ValueError:
            pass

    m = re.search(r"\b(danas|juce|jucer|yesterday|today)\b(?:\D+(\d{1,2}):(\d{2}))?", t)
    if m:
        hh = int(m.group(2)) if m.group(2) else now.hour
        mm = int(m.group(3)) if m.group(3) else (0 if m.group(2) else now.minute)
        base = now if m.group(1) in ("danas", "today") else now - timedelta(days=1)
        try:
            return int(base.replace(hour=hh, minute=mm, second=0, microsecond=0).timestamp())
        except ValueError:
            pass

    m = re.search(r"\b(\d{1,2})\s+([a-z]{3,})(?:\s+(\d{4}))?\s+(\d{1,2}):(\d{2})", t)
    if m:
        mon = MESECI.get(m.group(2)[:3])
        if mon:
            year = int(m.group(3)) if m.group(3) else now.year
            try:
                dt = datetime(year, mon, int(m.group(1)), int(m.group(4)), int(m.group(5)))
                if not m.group(3) and dt > now + timedelta(days=1):
                    dt = dt.replace(year=year - 1)
                return int(dt.timestamp())
            except ValueError:
                pass

    m = re.search(
        r"(\d+)\s*(h|min|minut\w*|sat\w*|cas\w*|dan\w*|sedmic\w*|nedel\w*|nedjel\w*|mjesec\w*|mesec\w*|godin\w*)",
        t,
    )
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit == "h" or unit.startswith(("sat", "cas")):
            delta = timedelta(hours=n)
        elif unit.startswith("min"):
            delta = timedelta(minutes=n)
        elif unit.startswith("dan"):
            delta = timedelta(days=n)
        elif unit.startswith(("sedmic", "nedel", "nedjel")):
            delta = timedelta(weeks=n)
        elif unit.startswith(("mjes", "mes")):
            delta = timedelta(days=n * 30)
        else:
            delta = timedelta(days=n * 365)
        return int((now - delta).timestamp())

    return None


def parse_kvadratura(tekst):
    if not tekst:
        return None
    t = tekst.replace("\xa0", " ")

    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:ha|hektar)", t, re.IGNORECASE)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 10000)

    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:ari|ara|are)\b", t, re.IGNORECASE)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 100)

    m = re.search(r"(\d[\d.,\s]*\d|\d)\s*m\s*[²2]", t, re.IGNORECASE)
    if m:
        broj = re.sub(r"[.,\s]", "", m.group(1))
        return int(broj) if broj else None

    return None


TIPOVI = {
    "plac": {
        "name": "Plac",
        "realitica": "Land",
        "estitor": "plac",
        "oglasi_rs": "prodaja-placeva",
        "pazar3": "placevi-njive-farme",
        "freshestate": "plac",
        "patuljak": "zemljista",
        "oglasi_me": "zemljiste",
    },
    "kuca": {
        "name": "Kuća",
        "realitica": "Home",
        "estitor": "kuca",
        "oglasi_rs": "prodaja-kuca",
        "pazar3": "kuce-i-vile",
        "freshestate": "kuca",
        "patuljak": "kuce",
        "oglasi_me": "kuce",
    },
    "stan": {
        "name": "Stan",
        "realitica": "Apartment",
        "estitor": "stan",
        "oglasi_rs": "prodaja-stanova",
        "pazar3": "stanovi",
        "freshestate": "stan",
        "patuljak": "stanovi",
        "oglasi_me": "stanovi",
    },
}

IZDAVANJE_RE = re.compile(
    r"izdavanj|izdaje|iznajm|rentir|\brent\b|for\s+rent|\bnajam\b|"
    r"na\s+dan\b|/ ?mjes|/ ?mesec|mjese[cč]n|mese[cč]n|"
    r"€\s*mjesec|eur\s*/?\s*mjes",
    re.IGNORECASE,
)

KUPUJEM_RE = re.compile(r"\bkupujem\b", re.IGNORECASE)


def je_izdavanje(oglas):
    tekst = f"{oglas.get('naslov') or ''} {oglas.get('cijena') or ''}"
    if IZDAVANJE_RE.search(tekst):
        return True
    if KUPUJEM_RE.search(oglas.get("naslov") or ""):
        return True
    return False


# ─── REALITICA ───────────────────────────────
def scrape_realitica(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    type_param = meta["realitica"]
    tip_name = meta["name"]

    for page in range(1, stranice + 1):
        cur_page = page - 1
        url = (
            "https://www.realitica.com/?"
            f"cur_page={cur_page}&type={type_param}&for=Prodaja&lng=hr&pZpa=Crna+Gora"
        )
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for o in soup.select('div[style*="padding:15px 10px"]'):
                link = ""
                naslov = "—"
                for a in o.select('a[href*="/listing/"]'):
                    txt = a.get_text(strip=True)
                    link = a["href"]
                    if txt and txt != "Detaljno":
                        naslov = txt
                        break

                cijena = ""
                for strong in o.find_all("strong"):
                    txt = strong.get_text(strip=True)
                    if "€" in txt:
                        cijena = txt

                lokacija = ""
                for text in o.find_all(string=True):
                    if "Crna Gora" in text:
                        lokacija = text.strip().rstrip(",").strip()
                        break

                img_el = o.select_one("div.thumb_div img")
                slika = img_el["src"] if img_el else ""
                if slika and not slika.startswith("http"):
                    slika = "https://www.realitica.com" + slika

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Realitica",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(naslov),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": None,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Realitica] Greška: {e}")
    return results


# ─── ESTITOR ─────────────────────────────────
def scrape_estitor(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    tip_url = meta["estitor"]
    tip_name = meta["name"]
    base = f"https://estitor.com/me/nekretnine/namjena-prodaja/tip-{tip_url}"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}/strana-{page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for card in soup.select("article.estate-card"):
                o = card.select_one("div.content") or card
                link_el = o.select_one('a[href*="/nekretnine/"]')
                link = link_el["href"] if link_el else ""
                if link and not link.startswith("http"):
                    link = "https://estitor.com" + link

                naslov_el = o.select_one("h3")
                naslov = naslov_el.get_text(strip=True) if naslov_el else "—"

                cijena_el = o.select_one("p.price")
                cijena = cijena_el.get_text(strip=True) if cijena_el else ""

                lokacija_el = o.select_one("div.location")
                lokacija = ""
                if lokacija_el:
                    parts = [a.get_text(strip=True).rstrip(",").strip() for a in lokacija_el.select("a")]
                    lokacija = ", ".join(p for p in parts if p)

                img_el = card.select_one("img")
                slika = img_el["src"] if img_el else ""

                vrijeme_el = card.select_one("div.time span")
                vrijeme = vrijeme_el.get_text(strip=True) if vrijeme_el else None

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Estitor",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(naslov),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": vrijeme,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Estitor] Greška: {e}")
    return results


# ─── OGLASI.RS ───────────────────────────────
def scrape_oglasi_rs(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    url_seg = meta["oglasi_rs"]
    tip_name = meta["name"]
    base = f"https://www.oglasi.rs/nekretnine/{url_seg}/drzava/crna-gora"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}?p={page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for o in soup.select("div.fpogl-holder.advert_list_item_normalan"):
                link_el = o.select_one("a.fpogl-list-title")
                link = link_el["href"] if link_el else ""
                if link and not link.startswith("http"):
                    link = "https://www.oglasi.rs" + link

                naslov_el = o.select_one("h2[itemprop=name]")
                naslov = naslov_el.get_text(strip=True) if naslov_el else "—"

                cijena_el = o.select_one("span.text-price")
                cijena = cijena_el.get_text(strip=True) if cijena_el else ""

                cat_links = o.select("a[itemprop=category]")
                lokacija = ""
                if cat_links:
                    last = cat_links[-1].get_text(strip=True)
                    if not last.lower().startswith(("prodaja", "nekretnine")):
                        lokacija = last

                img_el = o.select_one("a.fpogl-list-image img")
                slika = img_el["src"] if img_el else ""

                vrijeme_el = o.find("time")
                vrijeme = vrijeme_el.get_text(strip=True) if vrijeme_el else None
                vrijeme_iso = vrijeme_el.get("datetime") if vrijeme_el else None

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Oglasi.rs",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(naslov),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": vrijeme,
                    "vrijeme_iso": vrijeme_iso,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Oglasi.rs] Greška: {e}")
    return results


# ─── PAZAR3 ──────────────────────────────────
def scrape_pazar3(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    url_seg = meta["pazar3"]
    tip_name = meta["name"]
    base = f"https://www.pazar3.me/oglasi/nekretnine/{url_seg}/prodaja-prodajem-na-prodaju"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}?page={page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for o in soup.select('div[class*="row-listing"]'):
                link_el = o.select_one("h2 a.Link_vis")
                link = link_el["href"] if link_el else ""
                if link and not link.startswith("http"):
                    link = "https://www.pazar3.me" + link

                naslov = link_el.get_text(strip=True) if link_el else "—"

                cijena_el = o.select_one("p.list-price")
                cijena = cijena_el.get_text(strip=True) if cijena_el else ""

                loc_links = o.select("div.title.span-col-title > a.link-html.nobold")
                lokacija = loc_links[-1].get_text(strip=True) if loc_links else ""

                img_el = o.select_one("img.img-polaroid")
                slika = ""
                if img_el:
                    slika = img_el.get("data-src") or img_el.get("src") or ""

                vrijeme_el = o.select_one("div.title.span-col-title > span.pull-right")
                vrijeme = vrijeme_el.get_text(strip=True) if vrijeme_el else None

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Pazar3.me",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(naslov),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": vrijeme,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Pazar3] Greška: {e}")
    return results


# ─── FRESHESTATE ─────────────────────────────
def scrape_freshestate(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    tip_param = meta["freshestate"]
    tip_name = meta["name"]
    base = "https://freshestate.me/pretraga/"

    for page in range(1, stranice + 1):
        url = (
            f"{base}?namjena=prodaja&tip={tip_param}&grad=all&dio_grada=all"
            f"&broj_soba=all&cijena_od=&cijena_do=&limit=15&strana={page}"
        )
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for card in soup.select("div.card.card-nekretnina-wide"):
                link = card.get("data-link", "")

                a = card.select_one("a.card-nekretnina-title")
                naslov = a.get_text(strip=True) if a else "—"

                cijena_el = card.select_one("p.card-nekretnina-price")
                cijena = cijena_el.get_text(strip=True) if cijena_el else ""

                lokacija = ""
                lm = re.search(r"/nekretnine/prodaja/([^/]+)/", link)
                if lm:
                    lokacija = lm.group(1).replace("_", " ").title()

                img_el = card.select_one("img.card-nekretnina-wide-img")
                slika = ""
                if img_el:
                    slika = img_el.get("data-lazy-src") or img_el.get("src") or ""

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Freshestate",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(naslov),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": None,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Freshestate] Greška: {e}")
    return results


# ─── PATULJAK ────────────────────────────────
def scrape_patuljak(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    seg = meta["patuljak"]
    tip_name = meta["name"]
    base = f"https://patuljak.me/c/{seg}/namjena-prodaja"

    for page in range(stranice):
        url = base if page == 0 else f"{base}/strana-{page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for card in soup.select("div[class*='product__v--l0']"):
                a = card.select_one("a[itemprop=url]")
                link = a.get("href", "") if a else ""
                if link and not link.startswith("http"):
                    link = "https://patuljak.me" + link

                h5 = card.select_one("h5[itemprop=name]")
                naslov = h5.get_text(strip=True) if h5 else "—"

                cijena_el = card.select_one("div.product__v--l1---tag_price")
                cijena = cijena_el.get_text(strip=True) if cijena_el else ""

                loc_lis = card.select("ul.product__v--l1---right li")
                lokacija = loc_lis[-1].get_text(strip=True) if loc_lis else ""

                img_el = card.select_one("img[itemprop=image]")
                slika = ""
                if img_el:
                    slika = img_el.get("data-src") or img_el.get("src") or ""
                if slika and not slika.startswith("http"):
                    slika = "https://patuljak.me" + slika

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Patuljak",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(naslov),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": None,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Patuljak] Greška: {e}")
    return results


# ─── OGLASI.ME ───────────────────────────────
def scrape_oglasi_me(tip="plac", stranice=2):
    results = []
    meta = TIPOVI.get(tip, TIPOVI["plac"])
    seg = meta["oglasi_me"]
    tip_name = meta["name"]
    base = f"https://oglasi.me/nekretnine/{seg}"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}/all/{page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "lxml")

            for card in soup.select("div.oglasi-item-tekst"):
                tekst_el = card.select_one("div.oglasi-item-tekst-tekst")
                tekst = tekst_el.get_text(" ", strip=True) if tekst_el else ""
                if "Tip oglasa : Prodaja" not in tekst:
                    continue

                a = card.select_one("a.oglasi-item-heading")
                link = a.get("href", "") if a else ""
                if link and not link.startswith("http"):
                    link = "https://oglasi.me" + link

                h3 = a.select_one("h3") if a else None
                naslov = h3.get_text(strip=True) if h3 else "—"

                cijena_el = card.select_one("div.cena p")
                cijena = cijena_el.get_text(strip=True) if cijena_el else ""

                loc_el = card.select_one("div.oglasi-mesto p")
                lokacija = loc_el.get_text(strip=True) if loc_el else ""

                img_el = card.select_one("div.oglas-item-slika img")
                slika = img_el.get("src", "") if img_el else ""

                vrijeme_el = card.select_one("div.oglasi-vreme")
                vrijeme = vrijeme_el.get_text(strip=True) if vrijeme_el else None

                if naslov == "—" and not cijena:
                    continue

                results.append({
                    "sajt": "Oglasi.me",
                    "tip": tip_name,
                    "naslov": naslov,
                    "cijena": cijena,
                    "cijena_num": parse_cijena(cijena),
                    "kvadratura": parse_kvadratura(tekst),
                    "lokacija": lokacija,
                    "link": link,
                    "slika": slika,
                    "vrijeme": vrijeme,
                })
            time.sleep(0.3)
        except Exception as e:
            print(f"[Oglasi.me] Greška: {e}")
    return results


# ─── API ENDPOINTS ───────────────────────────
@app.route("/api/scrape", methods=["GET"])
def scrape():
    min_cijena_param = request.args.get("min_cijena", "")
    max_cijena_param = request.args.get("max_cijena", "")
    min_kvadratura_param = request.args.get("min_kvadratura", "")
    max_kvadratura_param = request.args.get("max_kvadratura", "")
    lokacija_param   = request.args.get("lokacija", "").lower().strip()
    tip_param        = request.args.get("tip", "sve")
    stranice         = int(request.args.get("stranice", "2"))

    min_cijena = int(min_cijena_param) if min_cijena_param.isdigit() else None
    max_cijena = int(max_cijena_param) if max_cijena_param.isdigit() else None
    min_kvadratura = int(min_kvadratura_param) if min_kvadratura_param.isdigit() else None
    max_kvadratura = int(max_kvadratura_param) if max_kvadratura_param.isdigit() else None

    all_results = []
    tipovi = ["plac", "kuca", "stan"] if tip_param == "sve" else [tip_param]
    scrapers = [
        scrape_realitica,
        scrape_estitor,
        scrape_oglasi_rs,
        scrape_pazar3,
        scrape_freshestate,
        scrape_patuljak,
        scrape_oglasi_me,
    ]

    jobs = [(fn, t) for t in tipovi if t in TIPOVI for fn in scrapers]
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(fn, t, stranice): (fn.__name__, t) for fn, t in jobs}
        for fut in as_completed(futs):
            name, t = futs[fut]
            try:
                all_results += fut.result()
            except Exception as e:
                print(f"[{name}/{t}] Greška: {e}")

    all_results = [o for o in all_results if not je_izdavanje(o)]

    if min_cijena is not None or max_cijena is not None:
        filtered = []
        for o in all_results:
            cn = o.get("cijena_num")
            if cn is None:
                filtered.append(o)
                continue
            if min_cijena is not None and cn < min_cijena:
                continue
            if max_cijena is not None and cn > max_cijena:
                continue
            filtered.append(o)
        all_results = filtered

    # Filter kvadratura placa
    if min_kvadratura or max_kvadratura:
        filtered = []
        for o in all_results:
            kv = o.get("kvadratura")
            if kv is None:
                filtered.append(o)
                continue
            if min_kvadratura and kv < min_kvadratura:
                continue
            if max_kvadratura and kv > max_kvadratura:
                continue
            filtered.append(o)
        all_results = filtered

    # Filter lokacija
    if lokacija_param:
        all_results = [
            o for o in all_results
            if lokacija_param in o.get("lokacija", "").lower()
            or lokacija_param in o.get("naslov", "").lower()
        ]

    # Deduplicate by link
    seen = set()
    unique = []
    for o in all_results:
        key = o.get("link") or o.get("naslov")
        if key and key not in seen:
            seen.add(key)
            unique.append(o)

    for o in unique:
        o["vrijeme_ts"] = parse_vrijeme(o.pop("vrijeme_iso", None) or o.get("vrijeme"))

    return jsonify({
        "ukupno": len(unique),
        "oglasi": unique,
    })


@app.route("/api/cars/models", methods=["GET"])
def cars_models():
    return jsonify({
        "models": [{"id": v["id"], "name": v["name"]} for v in VOZILA],
        "defaults": {
            "min_cijena": DEFAULT_MIN_PRICE,
            "max_cijena": DEFAULT_MAX_PRICE,
            "min_godiste": DEFAULT_MIN_YEAR,
            "max_km": DEFAULT_MAX_KM,
            "export": True,
        },
    })


@app.route("/api/cars", methods=["GET"])
def cars():
    min_cijena_param = request.args.get("min_cijena", str(DEFAULT_MIN_PRICE))
    max_cijena_param = request.args.get("max_cijena", str(DEFAULT_MAX_PRICE))
    min_godiste_param = request.args.get("min_godiste", str(DEFAULT_MIN_YEAR))
    max_km_param = request.args.get("max_km", str(DEFAULT_MAX_KM))
    stranice = int(request.args.get("stranice", "2"))
    models_param = request.args.get("models", "")
    sources_param = request.args.get("sources", "avto,mobile")
    cockpit = request.args.get("cockpit", "").lower() in ("1", "true", "yes")
    camera = request.args.get("camera", "").lower() in ("1", "true", "yes")
    sensors = request.args.get("sensors", "").lower() in ("1", "true", "yes")

    min_cijena = int(min_cijena_param) if min_cijena_param.isdigit() else DEFAULT_MIN_PRICE
    max_cijena = int(max_cijena_param) if max_cijena_param.isdigit() else DEFAULT_MAX_PRICE
    min_godiste = int(min_godiste_param) if min_godiste_param.isdigit() else DEFAULT_MIN_YEAR
    max_km = int(max_km_param) if max_km_param.isdigit() else None
    model_ids = [m.strip() for m in models_param.split(",") if m.strip()] or None
    sources = [s.strip() for s in sources_param.split(",") if s.strip()]

    oglasi, search_links = scrape_cars(
        model_ids=model_ids,
        stranice=stranice,
        min_price=min_cijena,
        max_price=max_cijena,
        min_year=min_godiste,
        sources=sources,
        max_km=max_km,
        cockpit=cockpit,
        camera=camera,
        sensors=sensors,
    )

    for o in oglasi:
        o["vrijeme_ts"] = parse_vrijeme(o.pop("vrijeme_iso", None) or o.get("vrijeme"))

    return jsonify({
        "ukupno": len(oglasi),
        "oglasi": oglasi,
        "search_links": search_links,
        "filteri": {
            "min_cijena": min_cijena,
            "max_cijena": max_cijena,
            "min_godiste": min_godiste,
            "max_km": max_km,
            "cockpit": cockpit,
            "camera": camera,
            "sensors": sensors,
            "export": True,
        },
    })


@app.route("/api/tech", methods=["GET"])
def tech():
    query = (request.args.get("q") or request.args.get("query") or "").strip()
    min_cijena_param = request.args.get("min_cijena", "0")
    max_cijena_param = request.args.get("max_cijena", "999999")
    top_n_param = request.args.get("top", str(TECH_TOP_N))

    min_cijena = int(min_cijena_param) if min_cijena_param.isdigit() else 0
    max_cijena = int(max_cijena_param) if max_cijena_param.isdigit() else 999999
    top_n = int(top_n_param) if top_n_param.isdigit() else TECH_TOP_N
    top_n = max(1, min(top_n, 20))

    if not query:
        return jsonify({"error": "Unesi šta tražiš (npr. mašinica za brijanje)."}), 400

    oglasi, search_links = scrape_tech(
        query=query,
        min_price=min_cijena,
        max_price=max_cijena,
        top_n=top_n,
    )
    for i, o in enumerate(oglasi, start=1):
        o["tip"] = f"Top {i}"

    return jsonify({
        "ukupno": len(oglasi),
        "oglasi": oglasi,
        "search_links": search_links,
        "filteri": {
            "q": query,
            "min_cijena": min_cijena,
            "max_cijena": max_cijena,
            "top": top_n,
        },
    })


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "app": "swiss-tool-app"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
