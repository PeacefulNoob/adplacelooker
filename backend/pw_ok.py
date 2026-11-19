from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA, _dismiss_mobile_consent, _extract_mobile_from_dom
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
print("URL", url)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
captured=[]
def on_response(resp):
    try:
        if resp.status!=200: return
        ct=(resp.headers.get("content-type") or "").lower()
        if "json" in ct:
            captured.append((resp.url[:120], len(resp.body() or b"")))
    except Exception:
        pass
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context = browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent=UA)
    page = context.new_page()
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.on("response", on_response)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    _dismiss_mobile_consent(page)
    # try more consent buttons
    for sel in ['button:has-text("Einverstanden")','button:has-text("Zustimmen")','#mde-consent-accept-btn','[id*="consent"] button']:
        try:
            loc=page.locator(sel).first
            if loc.count():
                loc.click(timeout=2000)
                print("clicked", sel)
                page.wait_for_timeout(1000)
        except Exception as e:
            pass
    page.wait_for_timeout(8000)
    page.screenshot(path="/tmp/mobile2.png")
    html=page.content()
    open("/tmp/mobile_pw2.html","w",encoding="utf-8").write(html)
    print("title", page.title())
    print("url", page.url)
    for sel in ["[data-testid='result-listing']","[data-testid='chat-srp-card']","a[href*='details.html']","a[href*='auto-inserat']","article","[data-testid*='srp']","text=Ergebnisse"]:
        try: print(sel, page.locator(sel).count())
        except Exception as e: print(sel, e)
    print("json hits", captured[:15])
    print("body", page.inner_text("body")[:900].replace("\n"," | "))
    results=_extract_mobile_from_dom(page, v, 12000, 19000, 2017, 150000, False, False, False)
    print("parsed", len(results))
    for r in results[:5]:
        print(r)
    browser.close()
