from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA, _dismiss_mobile_consent
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
print("URL", url)
captured = []
def on_response(resp):
    try:
        ct = (resp.headers.get("content-type") or "").lower()
        if resp.status == 200 and ("json" in ct or "api" in resp.url.lower()):
            captured.append((resp.status, resp.url[:160], ct[:40], len(resp.body() or b"")))
    except Exception as e:
        pass
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context = browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
    page = context.new_page()
    page.on("response", on_response)
    page.goto(url, wait_until="networkidle", timeout=90000)
    _dismiss_mobile_consent(page)
    page.wait_for_timeout(5000)
    _dismiss_mobile_consent(page)
    page.screenshot(path="/tmp/mobile.png", full_page=False)
    html = page.content()
    open("/tmp/mobile_pw.html","w",encoding="utf-8").write(html)
    print("title", page.title())
    print("url now", page.url)
    print("len html", len(html))
    for sel in ["[data-testid='result-listing']","[data-testid='chat-srp-card']","a[href*='details.html']","a[href*='auto-inserat']","article","[class*='srp']","text=Tiguan"]:
        try:
            n = page.locator(sel).count()
        except Exception as e:
            n = str(e)
        print("sel", sel, n)
    print("Access Denied", "Access Denied" in html or "Zugriff verweigert" in html)
    print("Akamai", "Akamai" in html[:3000])
    print("consent", "consent" in html.lower())
    print("tiguan count", html.lower().count("tiguan"))
    print("captured responses", len(captured))
    for c in captured[:20]:
        print(c)
    # body text snippet
    txt = page.inner_text("body")
    print("body text sample:", txt[:800].replace("\n"," | "))
    browser.close()
print("done")
