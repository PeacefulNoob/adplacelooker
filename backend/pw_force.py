from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA, _extract_mobile_from_dom
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context = browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent=UA)
    page = context.new_page()
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    # close consent aggressively
    for sel in ['button:has-text("Einverstanden")','button:has-text("Alle akzeptieren")','button:has-text("Akzeptieren")']:
        try:
            page.locator(sel).first.click(timeout=3000, force=True)
            print("consent", sel)
            page.wait_for_timeout(1000)
        except Exception as e:
            print("no", sel)
    page.evaluate("""() => {
      const ids=['mde-consent-modal-container','mde-consent-modal-dialog'];
      for (const id of ids) { const el=document.getElementById(id); if(el) el.remove(); }
      document.querySelectorAll('[class*="consent"], dialog').forEach(el => { try{el.remove()}catch(e){} });
    }""")
    page.wait_for_timeout(500)
    btn=page.locator('[data-testid="submit-button"]').first
    btn.click(timeout=10000, force=True)
    print("clicked submit")
    try:
        page.wait_for_load_state("networkidle", timeout=20000)
    except: pass
    page.wait_for_timeout(8000)
    print("url", page.url)
    print("title", page.title())
    page.screenshot(path="/tmp/mobile4.png")
    for sel in ["[data-testid='result-listing']","[data-testid='chat-srp-card']","a[href*='details.html']","a[href*='auto-inserat']","article"]:
        print(sel, page.locator(sel).count())
    # dump hrefs that look like ads
    hrefs=page.eval_on_selector_all("a[href]", "els => els.map(e=>e.href).filter(h=>/detail|inserat|fahrzeuge/i.test(h)).slice(0,30)")
    print("hrefs", hrefs)
    print(page.inner_text("body")[:600].replace("\n"," | "))
    results=_extract_mobile_from_dom(page, v, 12000, 19000, 2017, 150000, False, False, False)
    print("parsed", len(results))
    for r in results[:8]:
        print("-", r.get("naslov"), "|", r.get("cijena"), "|", r.get("link"))
    browser.close()
