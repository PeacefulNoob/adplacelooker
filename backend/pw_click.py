from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA, _dismiss_mobile_consent, _extract_mobile_from_dom
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context = browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent=UA)
    page = context.new_page()
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(1500)
    try: page.locator('button:has-text("Einverstanden")').first.click(timeout=3000)
    except: pass
    page.wait_for_timeout(1500)
    # find submit
    for sel in [
        '[data-testid="submit-button"]',
        'button:has-text("Angebote")',
        'a:has-text("Angebote")',
        'button:has-text("Ergebnisse")',
        'button:has-text("Suchen")',
        '[data-testid="desktop-search-submit-save"]',
    ]:
        loc=page.locator(sel)
        print(sel, "count", loc.count())
        if loc.count():
            try:
                print(" text0", loc.first.inner_text()[:80])
            except: pass
    # click Angebote button
    clicked=False
    for sel in ['button:has-text("Angebote")','[data-testid="submit-button"]','a:has-text("Angebote")']:
        try:
            loc=page.locator(sel).first
            if loc.count() and loc.is_visible():
                loc.click(timeout=5000)
                print("CLICKED", sel)
                clicked=True
                break
        except Exception as e:
            print("click fail", sel, e)
    page.wait_for_timeout(10000)
    print("url after", page.url)
    print("title", page.title())
    page.screenshot(path="/tmp/mobile3.png")
    for sel in ["[data-testid='result-listing']","[data-testid='chat-srp-card']","a[href*='details.html']","a[href*='auto-inserat']","article"]:
        print(sel, page.locator(sel).count())
    print(page.inner_text("body")[:700].replace("\n"," | "))
    results=_extract_mobile_from_dom(page, v, 12000, 19000, 2017, 150000, False, False, False)
    print("parsed", len(results))
    for r in results[:5]: print(r.get("naslov"), r.get("cijena"), r.get("link"))
    browser.close()
