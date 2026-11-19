import re
from cars import _get
body = open("/tmp/mobile.html",encoding="utf-8").read() if False else None
# refetch page shell
from cars import mobile_search_url, VOZILA, _get, _html
# use plain s/auto which works
r=_get("https://www.mobile.de/s/auto", referer="https://www.mobile.de/")
body=_html(r)
open("/tmp/mobile.html","w",encoding="utf-8").write(body)
srcs=re.findall(r'src=\"(https://static\.classistatic\.de/consumer-webapp-next/_next/static/chunks/[^\"]+\.js)\"', body)
# download 1n5jqeptbm68d.js fully and find useResultCount / fetch implementation
target=None
for src in srcs:
    if "1n5jqeptbm68d" in src or True:
        pass
# search all for unique API path patterns around ResultCount
found=set()
for src in srcs:
    t=_get(src, referer="https://www.mobile.de/").text
    if "ResultCount" not in t and "resultCount" not in t and "searchCount" not in t:
        continue
    # extract fetch/axios urls near result
    for m in re.finditer(r".{0,80}(?:resultCount|ResultCount|searchCount|/count).{0,120}", t):
        s=m.group(0)
        if "http" in s or "/api" in s or "fetch" in s or "url" in s.lower():
            found.add(s.replace("\n"," ")[:200])
print("near count:")
for x in sorted(found)[:40]:
    print(x)
    print("---")
# also look for template strings with api
found2=set()
for src in srcs:
    t=_get(src, referer="https://www.mobile.de/").text
    for m in re.findall(r"`[^`]*(?:api|search|srp|count)[^`]*`", t):
        if len(m)<180: found2.add(m)
    for m in re.findall(r"[\"']https?://[^\"']+(?:api|search|srp)[^\"']+[\"']", t):
        found2.add(m)
print("urls:")
for x in sorted(found2)[:50]:
    print(x)
