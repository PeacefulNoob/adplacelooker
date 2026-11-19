from playwright.sync_api import sync_playwright
from cars import VOZILA, _extract_mobile_from_dom
from urllib.parse import quote
v = next(x for x in VOZILA if x["id"]=="tiguan")
ms=quote(v["mobile_ms"])
q=f"dam=false&fe=EXPORT&fr={quote('2017:')}&isSearchRequest=true&ms={ms}&p={quote('12000:19000')}&vc=Car"
urls=[
 f"https://www.mobile.de/fr/voiture/recherche.html?{q}",
 f"https://www.mobile.de/fahrzeuge/search.html?{q}",
 f"https://m.mobile.de/fahrzeuge/search.html?{q}",
 f"https://m.mobile.de/?{q}",
]
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser=p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context=browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent=UA)
    page=context.new_page()
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    # warm up on www dsp first
    page.goto("https://www.mobile.de/s/auto", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(1500)
    try: page.locator('button:has-text("Einverstanden")').first.click(timeout=3000, force=True)
    except: pass
    page.evaluate("() => { const el=document.getElementById('mde-consent-modal-container'); if(el) el.remove(); }")
    for u in urls:
        print("====", u)
        try:
            page.goto(u, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(5000)
            print(" title", page.title())
            print(" final", page.url)
            print(" denied", "Zugriff" in page.title() or "Access Denied" in page.content()[:2000])
            print(" details", page.locator('a[href*="details.html"]').count(), "inserat", page.locator('a[href*="auto-inserat"]').count(), "result", page.locator("[data-testid='result-listing']").count())
            print(" body", page.inner_text("body")[:220].replace("\n"," | "))
        except Exception as e:
            print(" ERR", e)
    browser.close()
