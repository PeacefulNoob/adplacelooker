"""Scrape export car listings from avto.net and mobile.de."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import re
import threading
import time
from urllib.parse import quote, unquote
from bs4 import BeautifulSoup

_mobile_lock = threading.Lock()

try:
    from curl_cffi import requests as cf_requests
except ImportError:
    import requests as cf_requests

HEADERS = {
    "Accept-Language": "sl-SI,sl;q=0.9,en-US;q=0.8,en;q=0.7,de;q=0.6",
    "Referer": "https://www.avto.net/",
}

# Default search window for export cars
DEFAULT_MIN_PRICE = 12000
DEFAULT_MAX_PRICE = 19000
DEFAULT_MIN_YEAR = 2017
DEFAULT_MAX_KM = 150000

COCKPIT_RE = re.compile(
    r"virtual|cockpit|virtu|digital\s*cock|volldigital|kombiinstrument",
    re.I,
)
CAMERA_RE = re.compile(
    r"kamera|camera|\bcam\b|\brfk\b|rear.?cam|park.?cam|r[uü]ckfahr|parking.?cam",
    re.I,
)
SENSORS_RE = re.compile(
    r"senzor|sensor|\bpdc\b|park.?sense|parking.?sensor|einparkhilfe|park.?assist",
    re.I,
)

VOZILA = [
    {
        "id": "tiguan",
        "name": "VW Tiguan",
        "avto_znamka": "Volkswagen",
        "avto_model": "Tiguan",
        "mobile_ms": "25200;54",
        "match": ("tiguan",),
    },
    {
        "id": "kodiaq",
        "name": "Škoda Kodiaq",
        "avto_znamka": "Skoda",
        "avto_model": "Kodiaq",
        "mobile_ms": "22900;19",
        "match": ("kodiaq",),
    },
    {
        "id": "stelvio",
        "name": "Alfa Romeo Stelvio",
        "avto_znamka": "Alfa Romeo",
        "avto_model": "Stelvio",
        "mobile_ms": "900;30",
        "match": ("stelvio",),
    },
    {
        "id": "tarraco",
        "name": "Seat Tarraco",
        "avto_znamka": "Seat",
        "avto_model": "Tarraco",
        "mobile_ms": "22500;17",
        "match": ("tarraco",),
    },
    {
        "id": "xc60",
        "name": "Volvo XC60",
        "avto_znamka": "Volvo",
        "avto_model": "XC60",
        "mobile_ms": "25100;40",
        "match": ("xc60", "xc 60"),
    },
    {
        "id": "rav4",
        "name": "Toyota RAV4",
        "avto_znamka": "Toyota",
        "avto_model": "RAV4",
        "mobile_ms": "24100;28",
        "match": ("rav4", "rav 4"),
    },
]

VOZILA_BY_ID = {v["id"]: v for v in VOZILA}


def parse_cijena(tekst):
    if not tekst:
        return None
    tekst = re.sub(r"[.,]\d{2}(?=\D*$)", "", tekst)
    broj = re.sub(r"[^\d]", "", tekst)
    return int(broj) if broj else None


def _get(url, referer=None, timeout=25):
    headers = dict(HEADERS)
    if referer:
        headers["Referer"] = referer
    # curl_cffi chrome impersonation bypasses Cloudflare on avto.net
    try:
        r = cf_requests.get(
            url, headers=headers, timeout=timeout, impersonate="chrome124"
        )
    except TypeError:
        r = cf_requests.get(url, headers=headers, timeout=timeout)
    return r


def _html(resp):
    """avto.net serves windows-1250; curl_cffi may mislabel it as utf-8."""
    raw = resp.content
    for enc in ("windows-1250", "utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _avto_search_url(znamka, model, page, min_price, max_price, min_year,
                     max_km=None, cockpit=False, camera=False, sensors=False):
    # Listed (with VAT) price can be higher than export — widen the site filter.
    listed_max = max(int(max_price * 1.35), max_price + 8000)
    params = [
        f"znamka={quote(znamka)}",
        f"model={quote(model)}",
        f"cenaMin={min_price}",
        f"cenaMax={listed_max}",
        f"letnikMin={min_year}",
        "letnikMax=2090",
        "KAT=1010000000",
        f"stran={page}",
    ]
    if max_km:
        params += ["kmMIN=0", f"kmMAX={int(max_km)}"]
    # Form field names from avto.net search.asp (best-effort on results.asp)
    if cockpit:
        params.append("VirtualCockpit=1")
    if camera:
        params.append("ParKam=1")
    if sensors:
        params.append("ParkSense=1")
    return "https://www.avto.net/Ads/results.asp?" + "&".join(params)


def matches_equipment(text, cockpit=False, camera=False, sensors=False):
    if not (cockpit or camera or sensors):
        return True
    t = text or ""
    if cockpit and not COCKPIT_RE.search(t):
        return False
    if camera and not CAMERA_RE.search(t):
        return False
    if sensors and not SENSORS_RE.search(t):
        return False
    return True


def _parse_avto_row(row, tip_name):
    link_el = row.select_one('a[href*="details.asp"]')
    if not link_el:
        return None
    href = link_el.get("href", "")
    if href.startswith("../"):
        href = "https://www.avto.net/Ads/" + href.replace("../Ads/", "")
    elif href.startswith("/"):
        href = "https://www.avto.net" + href
    elif not href.startswith("http"):
        href = "https://www.avto.net/Ads/" + href.lstrip("./")

    naziv_el = row.select_one(".GO-Results-Naziv")
    naslov = naziv_el.get_text(" ", strip=True) if naziv_el else ""
    if not naslov:
        dm = re.search(r"display=([^&]+)", href)
        if dm:
            naslov = unquote(dm.group(1).replace("+", " "))
    if not naslov:
        naslov = link_el.get_text(" ", strip=True)
    naslov = re.sub(r"\s+", " ", naslov).strip() or tip_name

    price_block = row.select_one(".GO-Results-Price") or row.select_one(".GO-Results-Top-Price")
    price_text = price_block.get_text(" ", strip=True) if price_block else row.get_text(" ", strip=True)

    export_m = re.search(
        r"(?:oz\.\s*)?([\d.\s]+)\s*€\s*Export",
        price_text,
        re.IGNORECASE,
    )
    if not export_m:
        # Only keep cars that advertise an export price.
        return None

    cijena_num = parse_cijena(export_m.group(1))
    cijena = f"{export_m.group(1).strip()} € Export"

    data_el = row.select_one(".GO-Results-Data-Top") or row.select_one(".GO-Results-Data")
    data_txt = data_el.get_text("\n", strip=True) if data_el else ""
    year = None
    ym = re.search(r"\b(20\d{2}|19\d{2})\b", data_txt)
    if ym:
        year = int(ym.group(1))
    km = None
    km_m = re.search(r"([\d.\s]+)\s*km", data_txt, re.I)
    if km_m:
        km = parse_cijena(km_m.group(1))

    img_el = row.select_one("img")
    slika = ""
    if img_el:
        slika = img_el.get("data-src") or img_el.get("src") or ""
        if slika.startswith("//"):
            slika = "https:" + slika

    return {
        "sajt": "Avto.net",
        "tip": tip_name,
        "naslov": naslov,
        "cijena": cijena,
        "cijena_num": cijena_num,
        "godiste": year,
        "km": km,
        "lokacija": "Slovenija",
        "link": href,
        "slika": slika,
        "vrijeme": None,
        "export": True,
    }


def scrape_avto_net(vozilo, stranice=2, min_price=DEFAULT_MIN_PRICE,
                    max_price=DEFAULT_MAX_PRICE, min_year=DEFAULT_MIN_YEAR,
                    max_km=None, cockpit=False, camera=False, sensors=False):
    results = []
    try:
        _get("https://www.avto.net/", timeout=15)
    except Exception:
        pass

    for page in range(1, stranice + 1):
        url = _avto_search_url(
            vozilo["avto_znamka"], vozilo["avto_model"], page,
            min_price, max_price, min_year,
            max_km=max_km, cockpit=cockpit, camera=camera, sensors=sensors,
        )
        try:
            r = _get(url, referer="https://www.avto.net/")
            if r.status_code != 200:
                print(f"[Avto.net/{vozilo['id']}] HTTP {r.status_code}")
                break
            soup = BeautifulSoup(_html(r), "html.parser")
            rows = soup.select(".GO-Results-Row")
            if not rows:
                break
            for row in rows:
                try:
                    item = _parse_avto_row(row, vozilo["name"])
                except Exception as e:
                    print(f"[Avto.net parse] {e}")
                    continue
                if not item:
                    continue
                if item["cijena_num"] is not None:
                    if item["cijena_num"] < min_price or item["cijena_num"] > max_price:
                        continue
                if item.get("godiste") and item["godiste"] < min_year:
                    continue
                if max_km and item.get("km") is not None and item["km"] > max_km:
                    continue
                if not matches_equipment(
                    item.get("naslov"), cockpit=cockpit, camera=camera, sensors=sensors
                ):
                    continue
                results.append(item)
            time.sleep(0.4)
        except Exception as e:
            print(f"[Avto.net/{vozilo['id']}] Greška: {e}")
            break
    return results


def mobile_search_url(vozilo, min_price=DEFAULT_MIN_PRICE,
                      max_price=DEFAULT_MAX_PRICE, min_year=DEFAULT_MIN_YEAR,
                      max_km=None, cockpit=False, camera=False, sensors=False):
    # SPA expects encoded ms/p/fr (semicolon/colon) and isSearchRequest for SRP.
    params = [
        "vc=Car",
        "dam=false",
        "isSearchRequest=true",
        "fe=EXPORT",
        f"ms={quote(vozilo['mobile_ms'])}",
        f"p={quote(f'{int(min_price)}:{int(max_price)}')}",
        f"fr={quote(f'{int(min_year)}:')}",
    ]
    if cockpit:
        params.append("fe=DIGITAL_COCKPIT")
    if camera:
        params.append("pa=REAR_VIEW_CAM")
    if sensors:
        params.append("pa=REAR_SENSORS")
    if max_km:
        params.append(f"ml={quote(f':{int(max_km)}')}")
    return "https://www.mobile.de/s/auto?" + "&".join(params)


def _dismiss_mobile_consent(page):
    for sel in (
        '[data-testid="mde-consent-accept-btn"]',
        'button:has-text("Alle akzeptieren")',
        'button:has-text("Akzeptieren")',
        'button:has-text("Accept all")',
        'button:has-text("Accept")',
    ):
        try:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible(timeout=1500):
                loc.click(timeout=2000)
                page.wait_for_timeout(500)
                return
        except Exception:
            continue


def _abs_mobile_url(href):
    if not href:
        return ""
    if href.startswith("http"):
        return href
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return "https://www.mobile.de" + href
    return "https://www.mobile.de/" + href


def _parse_mobile_card_text(vozilo, naslov, meta, href, slika,
                            min_price, max_price, min_year, max_km,
                            cockpit, camera, sensors):
    low = (naslov or "").lower()
    if not any(m in low for m in vozilo["match"]):
        # title sometimes only in link text elsewhere — allow match in meta
        if not any(m in (meta or "").lower() for m in vozilo["match"]):
            return None

    price_m = re.search(
        r"((?:\d{1,3}(?:[.\s]\d{3})+|\d+)\s*€)",
        meta or "",
    )
    cijena = price_m.group(1).strip() if price_m else ""
    cijena_num = parse_cijena(cijena) if cijena else None

    year = None
    ym = re.search(r"\b(?:EZ\s*)?(?:0?[1-9]|1[0-2])?/?(20\d{2})\b", meta or "")
    if ym:
        year = int(ym.group(1))
    else:
        ym = re.search(r"\b(20\d{2})\b", meta or "")
        if ym:
            year = int(ym.group(1))

    km = None
    km_m = re.search(r"([\d.\s]+)\s*km", meta or "", re.I)
    if km_m:
        km = parse_cijena(km_m.group(1))

    if cijena_num is not None and (cijena_num < min_price or cijena_num > max_price):
        return None
    if year is not None and year < min_year:
        return None
    if max_km and km is not None and km > max_km:
        return None
    if not matches_equipment(
        f"{naslov} {meta}", cockpit=cockpit, camera=camera, sensors=sensors
    ):
        return None

    return {
        "sajt": "mobile.de",
        "tip": vozilo["name"],
        "naslov": (naslov or vozilo["name"])[:160],
        "cijena": cijena,
        "cijena_num": cijena_num,
        "godiste": year,
        "km": km,
        "lokacija": "Njemačka",
        "link": _abs_mobile_url(href),
        "slika": slika or "",
        "vrijeme": None,
        "export": True,
    }


def _extract_mobile_from_dom(page, vozilo, min_price, max_price, min_year, max_km,
                             cockpit, camera, sensors):
    results = []
    selectors = [
        "[data-testid='result-listing']",
        "[data-testid='chat-srp-card']",
        "article[data-testid*='result']",
        ".cBox-body--resultitem",
        "article.listing",
    ]
    cards = []
    for sel in selectors:
        cards = page.query_selector_all(sel)
        if cards:
            break
    if not cards:
        # Fallback: detail links rendered by SPA
        for a in page.query_selector_all(
            'a[href*="/fahrzeuge/details.html"], a[href*="/auto-inserat/"], a[href*="details.html"]'
        )[:50]:
            href = a.get_attribute("href") or ""
            naslov = (a.inner_text() or "").strip()
            item = _parse_mobile_card_text(
                vozilo, naslov, naslov, href, "",
                min_price, max_price, min_year, max_km,
                cockpit, camera, sensors,
            )
            if item:
                results.append(item)
        return results

    for card in cards:
        try:
            a = (
                card.query_selector('a[href*="/fahrzeuge/details.html"]')
                or card.query_selector('a[href*="/auto-inserat/"]')
                or card.query_selector('a[href*="details.html"]')
                or card.query_selector("a[href]")
            )
            if not a:
                continue
            href = a.get_attribute("href") or ""
            title_el = (
                card.query_selector("h2")
                or card.query_selector("h3")
                or card.query_selector("[class*='title']")
                or a
            )
            naslov = (title_el.inner_text() or "").strip()
            meta = (card.inner_text() or "").strip()
            img_el = card.query_selector("img")
            slika = ""
            if img_el:
                slika = img_el.get_attribute("src") or img_el.get_attribute("data-src") or ""
            item = _parse_mobile_card_text(
                vozilo, naslov, meta, href, slika,
                min_price, max_price, min_year, max_km,
                cockpit, camera, sensors,
            )
            if item:
                results.append(item)
        except Exception as e:
            print(f"[mobile.de parse] {e}")
            continue
    return results


def _extract_mobile_from_json(payload, vozilo, min_price, max_price, min_year, max_km,
                              cockpit, camera, sensors, out, depth=0):
    if depth > 6 or len(out) > 80:
        return
    if isinstance(payload, list):
        for el in payload:
            _extract_mobile_from_json(
                el, vozilo, min_price, max_price, min_year, max_km,
                cockpit, camera, sensors, out, depth + 1,
            )
        return
    if not isinstance(payload, dict):
        return

    title = (
        payload.get("shortTitle")
        or payload.get("title")
        or payload.get("makeModelDescription")
        or payload.get("heading")
        or ""
    )
    url = (
        payload.get("relativeUrl")
        or payload.get("url")
        or payload.get("vipUrl")
        or payload.get("seoUrl")
        or ""
    )
    price = payload.get("price") or payload.get("priceGross")
    if price is None and isinstance(payload.get("priceInfo"), dict):
        price = payload["priceInfo"].get("price")
    if title and url and isinstance(url, str) and (
        "detail" in url or "inserat" in url or url.startswith("/")
    ):
        meta_bits = [str(title)]
        if price is not None:
            meta_bits.append(f"{price} €" if not str(price).endswith("€") else str(price))
        for key in ("attr", "attributes", "contact"):
            val = payload.get(key)
            if isinstance(val, dict):
                meta_bits.append(" ".join(str(v) for v in val.values() if v))
        img = ""
        for key in ("previewImage", "image", "thumbnail", "img"):
            val = payload.get(key)
            if isinstance(val, str):
                img = val
                break
            if isinstance(val, dict):
                img = val.get("src") or val.get("url") or ""
                if img:
                    break
        item = _parse_mobile_card_text(
            vozilo, str(title), " ".join(meta_bits), url, img,
            min_price, max_price, min_year, max_km,
            cockpit, camera, sensors,
        )
        if item:
            out.append(item)

    for val in payload.values():
        if isinstance(val, (dict, list)):
            _extract_mobile_from_json(
                val, vozilo, min_price, max_price, min_year, max_km,
                cockpit, camera, sensors, out, depth + 1,
            )


def _scrape_mobile_with_page(page, vozilo, min_price, max_price, min_year,
                             max_km, cockpit, camera, sensors):
    url = mobile_search_url(
        vozilo, min_price, max_price, min_year,
        max_km=max_km, cockpit=cockpit, camera=camera, sensors=sensors,
    )
    captured = []

    def on_response(resp):
        try:
            if resp.status != 200:
                return
            ct = (resp.headers.get("content-type") or "").lower()
            if "json" not in ct and "javascript" not in ct:
                return
            rurl = resp.url.lower()
            if not any(k in rurl for k in ("search", "srp", "listing", "result", "api", "ads")):
                return
            data = resp.json()
            captured.append(data)
        except Exception:
            return

    page.on("response", on_response)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        _dismiss_mobile_consent(page)
        try:
            page.wait_for_selector(
                "[data-testid='result-listing'], "
                "[data-testid='chat-srp-card'], "
                "a[href*='/fahrzeuge/details.html'], "
                "a[href*='/auto-inserat/']",
                timeout=25000,
            )
        except Exception:
            page.wait_for_timeout(4000)
        _dismiss_mobile_consent(page)
        page.wait_for_timeout(1500)

        results = _extract_mobile_from_dom(
            page, vozilo, min_price, max_price, min_year, max_km,
            cockpit, camera, sensors,
        )
        if not results and captured:
            for payload in captured:
                _extract_mobile_from_json(
                    payload, vozilo, min_price, max_price, min_year, max_km,
                    cockpit, camera, sensors, results,
                )
        print(f"[mobile.de/{vozilo['id']}] {len(results)} oglasa")
        return results
    except Exception as e:
        print(f"[mobile.de/{vozilo['id']}] Greška: {e}")
        return []
    finally:
        try:
            page.remove_listener("response", on_response)
        except Exception:
            pass


def scrape_mobile_de(vozilo, stranice=1, min_price=DEFAULT_MIN_PRICE,
                     max_price=DEFAULT_MAX_PRICE, min_year=DEFAULT_MIN_YEAR,
                     max_km=None, cockpit=False, camera=False, sensors=False):
    """Render mobile.de SPA with Chromium; plain HTTP HTML has no listings."""
    return scrape_mobile_models(
        [vozilo], min_price=min_price, max_price=max_price, min_year=min_year,
        max_km=max_km, cockpit=cockpit, camera=camera, sensors=sensors,
    )


def scrape_mobile_models(vozila, min_price=DEFAULT_MIN_PRICE,
                         max_price=DEFAULT_MAX_PRICE, min_year=DEFAULT_MIN_YEAR,
                         max_km=None, cockpit=False, camera=False, sensors=False):
    if not vozila:
        return []
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[mobile.de] playwright nije instaliran")
        return []

    results = []
    with _mobile_lock:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-blink-features=AutomationControlled",
                ],
            )
            context = browser.new_context(
                locale="de-DE",
                viewport={"width": 1440, "height": 960},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
            )
            page = context.new_page()
            try:
                for v in vozila:
                    results += _scrape_mobile_with_page(
                        page, v, min_price, max_price, min_year,
                        max_km, cockpit, camera, sensors,
                    )
            finally:
                browser.close()
    return results


def scrape_cars(model_ids=None, stranice=2,
                min_price=DEFAULT_MIN_PRICE, max_price=DEFAULT_MAX_PRICE,
                min_year=DEFAULT_MIN_YEAR, sources=None,
                max_km=None, cockpit=False, camera=False, sensors=False):
    if model_ids:
        vozila = [VOZILA_BY_ID[i] for i in model_ids if i in VOZILA_BY_ID]
    else:
        vozila = list(VOZILA)

    sources = sources or ["avto", "mobile"]
    filt = dict(
        max_km=max_km, cockpit=cockpit, camera=camera, sensors=sensors,
    )
    all_results = []
    search_links = [
        {
            "id": v["id"],
            "name": v["name"],
            "avto": _avto_search_url(
                v["avto_znamka"], v["avto_model"], 1, min_price, max_price, min_year,
                **filt,
            ),
            "mobile": mobile_search_url(v, min_price, max_price, min_year, **filt),
        }
        for v in vozila
    ]

    avto_jobs = vozila if "avto" in sources else []
    mobile_jobs = vozila if "mobile" in sources else []

    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {}
        for v in avto_jobs:
            futs[pool.submit(
                scrape_avto_net, v, stranice, min_price, max_price, min_year,
                **filt,
            )] = ("avto", v["id"])
        if mobile_jobs:
            futs[pool.submit(
                scrape_mobile_models, mobile_jobs, min_price, max_price, min_year,
                **filt,
            )] = ("mobile", "batch")

        for fut in as_completed(futs):
            kind, vid = futs[fut]
            try:
                all_results += fut.result()
            except Exception as e:
                print(f"[{kind}/{vid}] Greška: {e}")

    seen = set()
    unique = []
    for o in all_results:
        key = o.get("link") or o.get("naslov")
        if key and key not in seen:
            seen.add(key)
            unique.append(o)

    return unique, search_links
