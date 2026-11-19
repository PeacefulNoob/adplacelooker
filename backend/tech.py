"""Scrape local CG tech shops and return top matches for a query."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote, urljoin
import re
from bs4 import BeautifulSoup

try:
    from curl_cffi import requests as cf_requests
except ImportError:
    import requests as cf_requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "sr-ME,sr;q=0.9,bs;q=0.8,hr;q=0.7,en;q=0.6",
}

TOP_N = 5
DEFAULT_MIN_PRICE = 0
DEFAULT_MAX_PRICE = 999999


def parse_cijena(tekst):
    if not tekst:
        return None
    tekst = re.sub(r"[.,]\d{2}(?=\D*$)", "", str(tekst))
    broj = re.sub(r"[^\d]", "", tekst)
    return int(broj) if broj else None


def _get(url, referer=None, timeout=25):
    headers = dict(HEADERS)
    if referer:
        headers["Referer"] = referer
    try:
        return cf_requests.get(
            url, headers=headers, timeout=timeout, impersonate="chrome124"
        )
    except TypeError:
        return cf_requests.get(url, headers=headers, timeout=timeout)


def _abs(base, href):
    if not href:
        return ""
    return urljoin(base, href)


def _prices_from_text(text):
    text = re.sub(r"\s+", " ", (text or "").replace("\xa0", " "))
    text = re.sub(r"[−\-–]\s*\d{1,2}\s*%", " ", text)
    text = re.sub(r"\b\d{1,2}\s*%", " ", text)
    text = re.sub(r"(\d)\s+([.,])\s*(\d)", r"\1\2\3", text)
    # TehnoPlus split cents: "39 00 €" → "39,00 €"
    text = re.sub(r"\b(\d{1,5})\s+(\d{2})\s*€", r"\1,\2 €", text)
    # Drop installment noise: "6 RATA x 4.86€"
    text = re.sub(r"\d+\s*RATA\s*x\s*[\d.,]+\s*€", " ", text, flags=re.I)

    found = []
    for m in re.finditer(r"(\d{1,5}[.,]\d{1,2})\s*€", text):
        n = parse_cijena(m.group(1))
        if n is not None and 5 <= n <= 100000:
            found.append(n)
    if found:
        return found
    for m in re.finditer(r"(\d{1,5})\s*€", text):
        n = parse_cijena(m.group(1))
        if n is not None and 5 <= n <= 100000:
            found.append(n)
    return found


def _norm(s):
    s = (s or "").lower()
    for a, b in (("č", "c"), ("ć", "c"), ("š", "s"), ("ž", "z"), ("đ", "dj")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_STOP = {
    "za", "i", "od", "sa", "na", "u", "se", "the", "for", "a", "an", "to", "of",
    "sa", "ili", "koji", "koja",
}


def relevance(title, query):
    t = _norm(title)
    tokens = [
        x for x in _norm(query).split()
        if len(x) > 2 and x not in _STOP
    ]
    if not tokens:
        tokens = [x for x in _norm(query).split() if len(x) > 1]
    if not tokens:
        return 0
    hit = sum(1 for tok in tokens if tok in t)
    score = hit / len(tokens)
    # Require at least one meaningful token (≥4 chars) when query has one
    strong = [x for x in tokens if len(x) >= 4]
    if strong and not any(tok in t for tok in strong):
        return 0
    return score


def scrape_tehnoplus(query, limit=24):
    url = f"https://tehnoplus.me/pretraga?q={quote(query)}"
    out = []
    try:
        r = _get(url, referer="https://tehnoplus.me/")
        if r.status_code != 200:
            print(f"[TehnoPlus] HTTP {r.status_code}")
            return out
        soup = BeautifulSoup(r.text, "html.parser")
        seen = set()
        for a in soup.select('a[href*="/artikli/"]'):
            href = a.get("href", "")
            if href in seen:
                continue
            raw = a.get_text(" ", strip=True)
            prices = _prices_from_text(raw)
            if not prices:
                # one level up only — avoid grabbing the whole grid
                parent = a.parent
                if parent:
                    prices = _prices_from_text(parent.get_text(" ", strip=True))
            if not prices:
                continue
            price = min(prices)
            title = re.sub(r"\s*SKU:.*$", "", raw).strip()
            title = re.sub(r"\s*[-−]?\s*\d+\s*%", "", title).strip()
            title = re.sub(r"\s+\d[\d\s.,]*€.*$", "", title).strip()
            title = re.sub(r"\s+\d{1,5}\s+\d{2}\s*$", "", title).strip()
            if len(title) < 6:
                continue
            seen.add(href)
            img = ""
            wrap = a.parent or a
            img_el = wrap.select_one("img") if hasattr(wrap, "select_one") else None
            if img_el:
                img = img_el.get("src") or img_el.get("data-src") or ""
            out.append({
                "sajt": "TehnoPlus",
                "naslov": title[:160],
                "cijena": f"{price} €",
                "cijena_num": price,
                "link": _abs("https://tehnoplus.me/", href),
                "slika": _abs("https://tehnoplus.me/", img) if img else "",
                "lokacija": "Crna Gora",
            })
            if len(out) >= limit:
                break
    except Exception as e:
        print(f"[TehnoPlus] {e}")
    return out


def scrape_multicom(query, limit=24):
    url = f"https://www.multicom.me/pretraga?q={quote(query)}"
    out = []
    try:
        r = _get(url, referer="https://www.multicom.me/")
        if r.status_code != 200:
            print(f"[Multicom] HTTP {r.status_code}")
            return out
        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select(".product-card, .card.product-card, .product-grid .card")
        if not cards:
            cards = []
            for a in soup.select('a[href^="/a/"]'):
                card = a.find_parent(class_=re.compile(r"card|product", re.I))
                if card and card not in cards:
                    cards.append(card)
        seen = set()
        for card in cards:
            a = card.select_one('a[href^="/a/"], a[href*="/a/"]')
            if not a:
                continue
            href = a.get("href", "")
            if href in seen:
                continue
            title = a.get_text(" ", strip=True) or card.select_one(".card-title")
            if hasattr(title, "get_text"):
                title = title.get_text(" ", strip=True)
            if not title or len(title) < 4:
                continue
            text = card.get_text(" ", strip=True)
            prices = _prices_from_text(text)
            # Prefer sale / sa popustom style lowest reasonable price
            price = min(prices) if prices else None
            if price is None:
                continue
            seen.add(href)
            img = ""
            img_el = card.select_one("img")
            if img_el:
                img = img_el.get("src") or img_el.get("data-src") or ""
            out.append({
                "sajt": "Multicom",
                "naslov": title[:160],
                "cijena": f"{price} €",
                "cijena_num": price,
                "link": _abs("https://www.multicom.me/", href),
                "slika": _abs("https://www.multicom.me/", img) if img else "",
                "lokacija": "Crna Gora",
            })
            if len(out) >= limit:
                break
    except Exception as e:
        print(f"[Multicom] {e}")
    return out


def scrape_tehnomax(query, limit=24):
    url = f"https://www.tehnomax.me/pretraga?q={quote(query)}"
    out = []
    try:
        r = _get(url, referer="https://www.tehnomax.me/")
        if r.status_code != 200 or "Just a moment" in r.text[:2000]:
            print(f"[Tehnomax] blocked or HTTP {r.status_code}")
            return out
        soup = BeautifulSoup(r.text, "html.parser")
        seen = set()
        for a in soup.select("a[href]"):
            href = a.get("href", "")
            title = a.get_text(" ", strip=True)
            if len(title) < 8:
                continue
            if not re.search(r"/[a-z0-9-]+/[a-z0-9-]+", href) and "product" not in href.lower():
                # skip nav
                if href.count("/") < 3:
                    continue
            parent = a
            for _ in range(5):
                if parent.parent:
                    parent = parent.parent
            prices = _prices_from_text(parent.get_text(" ", strip=True))
            if not prices:
                continue
            if href in seen:
                continue
            # skip pure category links without price nearby meaningfully
            if "uporedite" in title.lower() or title.isupper() and len(title) < 40:
                continue
            seen.add(href)
            price = min(prices)
            img = ""
            img_el = parent.select_one("img")
            if img_el:
                img = img_el.get("src") or ""
            out.append({
                "sajt": "Tehnomax",
                "naslov": title[:160],
                "cijena": f"{price} €",
                "cijena_num": price,
                "link": _abs("https://www.tehnomax.me/", href),
                "slika": _abs("https://www.tehnomax.me/", img) if img else "",
                "lokacija": "Crna Gora",
            })
            if len(out) >= limit:
                break
    except Exception as e:
        print(f"[Tehnomax] {e}")
    return out


def _scrape_opencart(name, base, query, limit=24):
    url = f"{base}/index.php?route=product/search&search={quote(query)}"
    out = []
    try:
        r = _get(url, referer=base + "/")
        if r.status_code != 200:
            print(f"[{name}] HTTP {r.status_code}")
            return out
        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select(
            ".product-thumb, .product-layout, .product-grid .product-item, "
            ".product-list .product-item, .product-card, .product"
        )
        seen = set()
        for card in cards:
            a = card.select_one("a[href]")
            if not a:
                continue
            href = a.get("href", "")
            title_el = card.select_one(".caption a, h4 a, .name a, a")
            title = (title_el or a).get_text(" ", strip=True)
            if len(title) < 5 or href in seen:
                continue
            prices = _prices_from_text(card.get_text(" ", strip=True))
            if not prices:
                continue
            seen.add(href)
            price = min(prices)
            img = ""
            img_el = card.select_one("img")
            if img_el:
                img = img_el.get("src") or img_el.get("data-src") or ""
            out.append({
                "sajt": name,
                "naslov": title[:160],
                "cijena": f"{price} €",
                "cijena_num": price,
                "link": _abs(base + "/", href),
                "slika": _abs(base + "/", img) if img else "",
                "lokacija": "Crna Gora",
            })
            if len(out) >= limit:
                break
        # Fallback: any product links with price nearby
        if not out:
            for a in soup.select("a[href*='/p/'], a[href*='product_id='], a[href*='/product/']"):
                href = a.get("href", "")
                title = a.get_text(" ", strip=True)
                if len(title) < 6 or href in seen:
                    continue
                parent = a.parent
                for _ in range(4):
                    if parent and parent.parent:
                        parent = parent.parent
                prices = _prices_from_text(parent.get_text(" ", strip=True) if parent else "")
                if not prices:
                    continue
                seen.add(href)
                price = min(prices)
                out.append({
                    "sajt": name,
                    "naslov": title[:160],
                    "cijena": f"{price} €",
                    "cijena_num": price,
                    "link": _abs(base + "/", href),
                    "slika": "",
                    "lokacija": "Crna Gora",
                })
                if len(out) >= limit:
                    break
    except Exception as e:
        print(f"[{name}] {e}")
    return out


def scrape_pc_gamer(query, limit=24):
    return _scrape_opencart("PC Gamer", "https://pc-gamer.me", query, limit)


def scrape_tehnoplanet(query, limit=24):
    return _scrape_opencart("Tehnoplanet", "https://tehnoplanet.me", query, limit)


SCRAPERS = [
    scrape_tehnoplus,
    scrape_multicom,
    scrape_tehnomax,
    scrape_pc_gamer,
    scrape_tehnoplanet,
]


def search_links(query):
    q = quote(query)
    return [
        {"id": "tehnoplus", "name": "TehnoPlus", "url": f"https://tehnoplus.me/pretraga?q={q}"},
        {"id": "multicom", "name": "Multicom", "url": f"https://www.multicom.me/pretraga?q={q}"},
        {"id": "tehnomax", "name": "Tehnomax", "url": f"https://www.tehnomax.me/pretraga?q={q}"},
        {"id": "pcgamer", "name": "PC Gamer", "url": f"https://pc-gamer.me/index.php?route=product/search&search={q}"},
        {"id": "tehnoplanet", "name": "Tehnoplanet", "url": f"https://tehnoplanet.me/index.php?route=product/search&search={q}"},
    ]


def _collect(query):
    all_items = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futs = {pool.submit(fn, query): fn.__name__ for fn in SCRAPERS}
        for fut in as_completed(futs):
            name = futs[fut]
            try:
                all_items += fut.result()
            except Exception as e:
                print(f"[{name}] {e}")
    return all_items


def _rank(all_items, query, min_price, max_price, top_n):
    filtered = []
    seen = set()
    for item in all_items:
        key = (item.get("sajt"), item.get("link"))
        if key in seen:
            continue
        seen.add(key)
        n = item.get("cijena_num")
        if n is None:
            continue
        if n < min_price or n > max_price:
            continue
        score = relevance(item.get("naslov", ""), query)
        if score <= 0:
            continue
        item = dict(item)
        item["score"] = round(score, 3)
        item["tip"] = item["sajt"]
        filtered.append(item)
    filtered.sort(key=lambda x: (-x["score"], x["cijena_num"] or 10**9))
    return filtered[: max(1, int(top_n))]


def scrape_tech(query, min_price=DEFAULT_MIN_PRICE, max_price=DEFAULT_MAX_PRICE, top_n=TOP_N):
    query = (query or "").strip()
    if not query:
        return [], search_links("")

    all_items = _collect(query)
    top = _rank(all_items, query, min_price, max_price, top_n)

    # Fallback: last meaningful word ("mašinica za brijanje" → brijanje)
    if len(top) < top_n:
        tokens = [
            x for x in _norm(query).split()
            if len(x) >= 4 and x not in _STOP
        ]
        if tokens:
            key = tokens[-1]
            if key != _norm(query):
                extra = _collect(key)
                merged = all_items + extra
                top = _rank(merged, query, min_price, max_price, top_n)
                if len(top) < top_n:
                    top = _rank(merged, key, min_price, max_price, top_n)

    return top, search_links(query)
