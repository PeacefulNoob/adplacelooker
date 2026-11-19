from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
    context = browser.new_context(locale="de-DE", viewport={"width":1440,"height":960}, user_agent=UA)
    page = context.new_page()
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(10000)
    print("title", page.title())
    print("denied", "Zugriff" in page.title())
    print("tiguan", page.content().lower().count("tiguan"))
    print(page.inner_text("body")[:300].replace("\n"," | "))
    browser.close()
