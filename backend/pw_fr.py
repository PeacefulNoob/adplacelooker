from playwright.sync_api import sync_playwright
from urllib.parse import quote
from cars import VOZILA
v=next(x for x in VOZILA if x["id"]=="tiguan")
ms=quote(v["mobile_ms"])
url=f"https://www.mobile.de/fr/voiture/recherche.html?dam=false&fe=EXPORT&fr={quote('2017:')}&isSearchRequest=true&ms={ms}&p={quote('12000:19000')}&vc=Car"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser=p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    page=browser.new_page(locale="fr-FR", viewport={"width":1440,"height":960}, user_agent=UA)
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    for sel in ['button:has-text("Accepter")','button:has-text("Tout accepter")','button:has-text("J\'accepte")','button:has-text("Einverstanden")','button:has-text("OK")']:
        try:
            page.locator(sel).first.click(timeout=2000, force=True); print("consent", sel); break
        except: pass
    page.evaluate("() => { const el=document.getElementById('mde-consent-modal-container'); if(el) el.remove(); document.querySelectorAll('dialog').forEach(d=>d.remove()); }")
    page.wait_for_timeout(3000)
    # scroll to load
    for _ in range(6):
        page.mouse.wheel(0, 1800)
        page.wait_for_timeout(800)
    page.screenshot(path="/tmp/mobile_fr.png", full_page=False)
    open("/tmp/mobile_fr.html","w",encoding="utf-8").write(page.content())
    hrefs=page.eval_on_selector_all("a[href]", "els => [...new Set(els.map(e=>e.getAttribute('href')))].slice(0,80)")
    print("href sample")
    for h in hrefs:
        if h and any(k in h for k in ["detail","inserat","fahrzeug","voiture","id="]):
            print(h[:160])
    print("total hrefs", len(hrefs))
    # testids
    tids=page.eval_on_selector_all("[data-testid]", "els => { const c={}; for (const e of els){ const t=e.getAttribute('data-testid'); c[t]=(c[t]||0)+1;} return Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,40); }")
    print("testids", tids)
    print(page.inner_text("body")[:1200].replace("\n"," | "))
    browser.close()
