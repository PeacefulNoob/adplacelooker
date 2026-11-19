from playwright.sync_api import sync_playwright
from cars import mobile_search_url, VOZILA
v = next(x for x in VOZILA if x["id"]=="tiguan")
url = mobile_search_url(v)
with sync_playwright() as p:
    browser = p.firefox.launch(headless=True)
    page = browser.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(8000)
    print("title", page.title())
    print("denied", "Zugriff" in page.title() or "Access Denied" in page.content())
    print("tiguan", page.content().lower().count("tiguan"))
    for sel in ["[data-testid='result-listing']","a[href*='details.html']","a[href*='auto-inserat']"]:
        print(sel, page.locator(sel).count())
    print(page.inner_text("body")[:400].replace("\n"," | "))
    browser.close()
