from playwright.sync_api import sync_playwright
from urllib.parse import quote, unquote
from cars import VOZILA, parse_cijena, matches_equipment
import re
v=next(x for x in VOZILA if x["id"]=="tiguan")
ms=quote(v["mobile_ms"])
url=f"https://www.mobile.de/fr/voiture/recherche.html?dam=false&fe=EXPORT&fr={quote('2017:')}&isSearchRequest=true&ms={ms}&p={quote('12000:19000')}&vc=Car&ml={quote(':150000')}"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser=p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    page=browser.new_page(locale="fr-FR", viewport={"width":1440,"height":960}, user_agent=UA)
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    for sel in ['button:has-text("Accepter")','button:has-text("Tout accepter")','button:has-text("Einverstanden")']:
        try: page.locator(sel).first.click(timeout=2000, force=True); break
        except: pass
    page.evaluate("() => { const el=document.getElementById('mde-consent-modal-container'); if(el) el.remove(); document.querySelectorAll('dialog').forEach(d=>d.remove()); }")
    page.wait_for_selector("[data-testid='listing-title-card-view']", timeout=20000)
    page.wait_for_timeout(1000)
    titles=page.query_selector_all("[data-testid='listing-title-card-view']")
    print("cards", len(titles))
    results=[]
    for t in titles:
        try:
            # climb to card root
            card = t.evaluate_handle("el => el.closest('article, li, section, div[class]')").as_element()
            root = card or t
            a = root.query_selector("a[href*='d%C3%A9tails.html'], a[href*='details.html'], a[href*='d?tails.html']") or t.query_selector("a") or t
            # title link often wraps title
            if not a or not (a.get_attribute("href") or ""):
                a = page.query_selector(f"a[href*='d?tails'], a[href*='d%C3%A9tails']")
            href = ""
            # find href near title
            href = t.evaluate("el => { const a=el.closest('a') || el.querySelector('a') || (el.parentElement && el.parentElement.querySelector('a')); return a ? a.href : ''; }")
            naslov = (t.inner_text() or "").strip()
            price_el = root.query_selector("[data-testid='main-price-label'], [data-testid='price-label']")
            cijena = (price_el.inner_text() if price_el else "")
            attrs = root.query_selector("[data-testid='listing-details-attributes']")
            meta = ((attrs.inner_text() if attrs else "") + " " + cijena + " " + naslov).strip()
            img = root.query_selector("img")
            slika = img.get_attribute("src") if img else ""
            print("ITEM", naslov[:60], "|", cijena, "|", href[:80], "|", meta[:80])
            results.append(1)
        except Exception as e:
            print("err", e)
    print("ok", len(results))
    browser.close()
