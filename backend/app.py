from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import re
import time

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


# ─── REALITICA ───────────────────────────────
def scrape_realitica(tip="plac", stranice=2):
    results = []
    if tip == "plac":
        type_param = "Land"
        tip_name = "Plac"
    else:
        type_param = "Home"
        tip_name = "Kuća"

    for page in range(1, stranice + 1):
        cur_page = page - 1
        url = (
            "https://www.realitica.com/?"
            f"cur_page={cur_page}&type={type_param}&for=Prodaja&lng=hr&pZpa=Crna+Gora"
        )
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
            time.sleep(0.8)
        except Exception as e:
            print(f"[Realitica] Greška: {e}")
    return results


# ─── ESTITOR ─────────────────────────────────
def scrape_estitor(tip="plac", stranice=2):
    results = []
    tip_url  = "plac"   if tip == "plac" else "kuca"
    tip_name = "Plac"   if tip == "plac" else "Kuća"
    base = f"https://estitor.com/me/nekretnine/namjena-prodaja/tip-{tip_url}"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}/strana-{page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
            time.sleep(0.8)
        except Exception as e:
            print(f"[Estitor] Greška: {e}")
    return results


# ─── OGLASI.RS ───────────────────────────────
def scrape_oglasi_rs(tip="plac", stranice=2):
    results = []
    if tip == "plac":
        url_seg  = "prodaja-placeva"
        tip_name = "Plac"
    else:
        url_seg  = "prodaja-kuca"
        tip_name = "Kuća"
    base = f"https://www.oglasi.rs/nekretnine/{url_seg}/drzava/crna-gora"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}?p={page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
                })
            time.sleep(0.8)
        except Exception as e:
            print(f"[Oglasi.rs] Greška: {e}")
    return results


# ─── PAZAR3 ──────────────────────────────────
def scrape_pazar3(tip="plac", stranice=2):
    results = []
    if tip == "plac":
        url_seg  = "placevi-njive-farme"
        tip_name = "Plac"
    else:
        url_seg  = "kuce-i-vile"
        tip_name = "Kuća"
    base = f"https://www.pazar3.me/oglasi/nekretnine/{url_seg}"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}?page={page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
            time.sleep(0.8)
        except Exception as e:
            print(f"[Pazar3] Greška: {e}")
    return results


# ─── FRESHESTATE ─────────────────────────────
def scrape_freshestate(tip="plac", stranice=2):
    results = []
    tip_param = "plac" if tip == "plac" else "kuca"
    tip_name = "Plac" if tip == "plac" else "Kuća"
    base = "https://freshestate.me/pretraga/"

    for page in range(1, stranice + 1):
        url = (
            f"{base}?namjena=prodaja&tip={tip_param}&grad=all&dio_grada=all"
            f"&broj_soba=all&cijena_od=&cijena_do=&limit=15&strana={page}"
        )
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
            time.sleep(0.8)
        except Exception as e:
            print(f"[Freshestate] Greška: {e}")
    return results


# ─── PATULJAK ────────────────────────────────
def scrape_patuljak(tip="plac", stranice=2):
    results = []
    seg = "zemljista" if tip == "plac" else "kuce"
    tip_name = "Plac" if tip == "plac" else "Kuća"
    base = f"https://patuljak.me/c/{seg}/namjena-prodaja"

    for page in range(stranice):
        url = base if page == 0 else f"{base}/strana-{page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
            time.sleep(0.8)
        except Exception as e:
            print(f"[Patuljak] Greška: {e}")
    return results


# ─── OGLASI.ME ───────────────────────────────
def scrape_oglasi_me(tip="plac", stranice=2):
    results = []
    seg = "zemljiste" if tip == "plac" else "kuce"
    tip_name = "Plac" if tip == "plac" else "Kuća"
    base = f"https://oglasi.me/nekretnine/{seg}"

    for page in range(1, stranice + 1):
        url = base if page == 1 else f"{base}/all/{page}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")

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
            time.sleep(0.8)
        except Exception as e:
            print(f"[Oglasi.me] Greška: {e}")
    return results


# ─── API ENDPOINTS ───────────────────────────
@app.route("/api/scrape", methods=["GET"])
def scrape():
    max_cijena_param = request.args.get("max_cijena", "")
    min_kvadratura_param = request.args.get("min_kvadratura", "")
    max_kvadratura_param = request.args.get("max_kvadratura", "")
    lokacija_param   = request.args.get("lokacija", "").lower().strip()
    tip_param        = request.args.get("tip", "sve")   # "plac", "kuca", "sve"
    stranice         = int(request.args.get("stranice", "2"))

    max_cijena = int(max_cijena_param) if max_cijena_param.isdigit() else None
    min_kvadratura = int(min_kvadratura_param) if min_kvadratura_param.isdigit() else None
    max_kvadratura = int(max_kvadratura_param) if max_kvadratura_param.isdigit() else None

    all_results = []

    if tip_param in ("plac", "sve"):
        all_results += scrape_realitica("plac", stranice)
        all_results += scrape_estitor("plac", stranice)
        all_results += scrape_oglasi_rs("plac", stranice)
        all_results += scrape_pazar3("plac", stranice)
        all_results += scrape_freshestate("plac", stranice)
        all_results += scrape_patuljak("plac", stranice)
        all_results += scrape_oglasi_me("plac", stranice)

    if tip_param in ("kuca", "sve"):
        all_results += scrape_realitica("kuca", stranice)
        all_results += scrape_estitor("kuca", stranice)
        all_results += scrape_oglasi_rs("kuca", stranice)
        all_results += scrape_pazar3("kuca", stranice)
        all_results += scrape_freshestate("kuca", stranice)
        all_results += scrape_patuljak("kuca", stranice)
        all_results += scrape_oglasi_me("kuca", stranice)

    # Filter cijena
    if max_cijena:
        filtered = []
        for o in all_results:
            cn = o.get("cijena_num")
            if cn is None or cn <= max_cijena:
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

    return jsonify({
        "ukupno": len(unique),
        "oglasi": unique,
    })


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
