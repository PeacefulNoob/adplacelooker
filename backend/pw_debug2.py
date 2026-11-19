from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA, HEADERS
from curl_cffi import requests as cf
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
s = cf.Session(impersonate="chrome131")
r0 = s.get("https://www.mobile.de/", headers=HEADERS, timeout=30)
print("home", r0.status_code)
r1 = s.get("https://www.mobile.de/s/auto", headers={**HEADERS, "Referer":"https://www.mobile.de/"}, timeout=30)
print("s/auto", r1.status_code, len(r1.text))
cookies = []
for c in s.cookies.jar:
    cookies.append({"name": c.name, "value": c.value, "domain": c.domain or ".mobile.de", "path": c.path or "/"})
print("cookies", len(cookies), [c["name"] for c in cookies])
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context = browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent=UA, extra_http_headers={"Accept-Language":"de-DE,de;q=0.9,en;q=0.8"})
    context.add_cookies(cookies)
    page = context.new_page()
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.goto("https://www.mobile.de/", wait_until="domcontentloaded", timeout=60000)
    print("home title", page.title())
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(8000)
    print("search title", page.title())
    print("denied", "Access Denied" in page.content() or "Zugriff" in page.title())
    print("tiguan", page.content().lower().count("tiguan"))
    for sel in ["[data-testid='result-listing']","[data-testid='chat-srp-card']","a[href*='details.html']","a[href*='auto-inserat']"]:
        print(sel, page.locator(sel).count())
    print(page.inner_text("body")[:500].replace("\n"," | "))
    browser.close()
